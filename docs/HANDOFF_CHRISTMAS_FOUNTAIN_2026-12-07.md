# Handoff Log — Permanent Plaza Fountain & Toggleable Christmas Overlay (Option A + Mode 2)

- **วันที่อัปเดต**: 2026-12-07
- **Roblox Place**: `[BETA TEST] HAPPY PIG FARM`
  - **Place ID**: `117448148254928` | **Universe ID**: `10780225925`
  - **Saved Cloud Version**: **`v390`** ✅ *(Saved to Roblox Cloud via `save_place`, `location: TeamCreate`, `status: Saved`; ยังไม่ได้ Publish ขึ้น Production)*
  - **สถานะ Studio ปัจจุบัน**: โหมด `Edit` (`ActiveSeason = "Christmas"`, `DayNightCycleEnabled = true`, `ClockTime = 15.6`, `TimeOfDayOverride = -1`)
- **Git Repository**: `https://github.com/Aingkharat26/happy-pig-farm.git` (Branch `main`)

---

## 1. สรุปการเปลี่ยนแปลง (Option A: Grand Christmas Star & Holly Fountain + Mode 2: 2-Layer Permanent/Seasonal Architecture)

1. **อนุรักษ์โมเดลเดิมแบบไม่ลบทิ้ง**:
   - ย้าย `GoldenPigMonument` เดิมจาก `CommunityPlaza.PigFountain` ไปสำรองไว้อย่างปลอดภัยที่ **`ServerStorage.SeasonPresets.Default.LegacyGoldenPigMonument`**

2. **ชั้นฐานถาวร (`Permanent Base Fountain + Flowing Water VFX`) — แสดงทั้งฤดูปกติ (`Default`) และคริสต์มาส (`Christmas`)**:
   - ปั้นน้ำพุหิน 3 ชั้นสไตล์การ์ตูนคลาสสิก (`SM_PlazaFountain_Base`, Blender 5.3 OPTIX PBR) ที่จุดศูนย์กลางเดิม `(-10.356, 3.481, 13.035)` วางแนบพื้นเป๊ะ (`minY = 3.481`, error `0.0000`) และรีเซ็ตมุมหมุนเป็น `(0, 0, 0)`
   - ใช้คอลลิเดอร์ทรงกระบอกเรียบ 3 ชั้น (`FountainCollision`: รัศมีฐาน `7.75` studs) เพื่อให้ผู้เล่นเดินชิดขอบน้ำพุได้รอบทิศโดยไม่ติดมุมกล่องและไม่บัง `FarmerBen`
   - สร้างระบบน้ำไหล 60 FPS ประหยัดสเปกมือถือ (**`FountainWaterFX`**) ภายใน `CommunityPlaza.PigFountain`:
     - **3 ชั้นแอ่งน้ำเรืองแสง** (`LowerBasinWater`, `Tier2MidWater`, `Tier3UpperWater` รวม 6 แผ่นพร้อมชั้น `Neon` ใต้ผิวน้ำที่เรนเดอร์สวยเท่ากันทุกกราฟิกมือถือ) ติด Attribute `FountainWaterSurface = true` / `FountainWaterGlow = true`
     - **12 สายน้ำ `Beam` โค้งพาราโบลา** (4 สายจากหัวฉีดชั้น 3 → อ่างชั้น 2 และ 8 สายจากรางน้ำทองชั้น 2 → อ่างล่าง) ใช้เทกซ์เจอร์ `T_WaterStream_Beam` (`rbxassetid://81358746261101`) ติด Attribute `FountainWaterBeam = true`
     - **13 `ParticleEmitter`** ฟองกระเซ็นบริเวณจุดตกน้ำทั้ง 12 จุด + ละอองน้ำอ่างล่าง ใช้เทกซ์เจอร์ `T_WaterBubble_Soft` (`rbxassetid://91162228217476`) และไม่ใส่ Audio `SoundId` ที่ยังไม่ยืนยัน (รับประกัน `0` console errors)

3. **ชั้นคริสต์มาสสลับเปิด-ปิดได้ (`Toggleable Christmas Overlay + Night Lights`)**:
   - ปั้นชุดตกแต่งคริสต์มาสแยกชิ้น (`SM_PlazaFountain_XmasOverlay`) ที่สวมทับ `SM_PlazaFountain_Base` ที่พิกัดศูนย์กลางเดียวกันพอดี (`0` clipping / `0` z-fighting, เว้นช่องท่อน้ำทั้ง 8+4 หัวครบ):
     - กองหิมะนุ่มรอบฐาน, หิมะคลุมขอบอ่างล่าง, พวงมาลัยสนและฮอลลี่ 8 โค้งพร้อมเบอร์รี่แดง-ลูกบอลทอง, โบว์กำมะหยี่แดงขนาดใหญ่ 4 ทิศพร้อมกระดิ่งทอง, แท่งน้ำแข็งประดับใต้ขอบอ่างชั้น 2, และ **ดาวทองคริสต์มาส 5 แฉก 3D** ยอดน้ำพุ (`Y = 12.55..15.50` studs)
   - สร้าง **`ChristmasFountainLights`** รองรับ `DayNightService` อัตโนมัติ (ติดตั้งทั้งใน Active `HappyPigValley.SeasonOverlay_Christmas` และ Template `ServerStorage.SeasonPresets.Christmas.SeasonOverlay_Christmas`):
     - **17 `NightGlowOrb`**: หลอดไฟแฟรี่อุ่น 16 ดวงเรียงตามแนวพวงมาลัยฮอลลี่ (พิกัดแม่นยำจาก `build_xmas_overlay_report.json`) + แกนแสงดาวคริสต์มาส `ChristmasStarGlowOrb` (`Size = 0.50`, `Transparency = 0.55` เห็นดาวทองชัดตอนกลางวันและส่องแสงอุ่นตอนพลบค่ำ/กลางคืน) + ละอองประกายฤดูหนาว (`ChristmasWinterSparkles`)
     - **6 `NightLight` `PointLight`** (ครบ Attribute `NightBrightness`): ไฟอุ่นขอบพวงมาลัย 4 มุม, ไฟดาวทองยอดน้ำพุ 1 ดวง, และไฟใต้ผิวน้ำสีเทอร์ควอยซ์ 1 ดวง

4. **อัปเดต `SeasonSwitcher` (`Default ↔ Christmas`)**:
   - แพตช์ `ServerStorage.SeasonPresets.SeasonSwitcher` (พร้อมสำรองต้นฉบับไว้ที่ `ServerStorage.SeasonPresets.SeasonSwitcher_BackupPreFountain`) ให้ปรับโทนสีน้ำ `FountainWaterFX` อัตโนมัติเมื่อสลับฤดู:
     - **`Christmas`**: น้ำสีฟ้าเทอร์ควอยซ์น้ำแข็ง (`RGB(76, 226, 245)`) + เปิด `PlazaFountain_ChristmasOverlay` & `ChristmasFountainLights`
     - **`Default`**: น้ำสีฟ้าใสรับแดด (`RGB(89, 200, 240)`) + ถอด `SeasonOverlay_Christmas` ออกหมด คงน้ำพุหินคลาสสิกและสายน้ำไหลไว้สมบูรณ์

---

## 2. รายการโมเดล 3D และ Roblox Asset IDs (Blender 5.3 OPTIX PBR, QA 0 Errors)

| โมเดล | Roblox Asset ID | ขนาด (studs) | รัศมีนอกสุด | Tris | 1024px PBR Bake | Blender QA (`--profile roblox`) |
|---|---|---|---|---|---|---|
| `SM_PlazaFountain_Base` | **`132091381434123`** | `15.60 × 12.25 × 15.60` | `7.800` | `8,832` | OPTIX 32s (`BC/R/M/N`) | **PASS** (`0` errors, `0` warnings, `ground_z = 0.0`) |
| `SM_PlazaFountain_XmasOverlay` | **`79354062706314`** | `15.88 × 15.50 × 15.88` | `7.940` | `9,940` | OPTIX 32s (`BC/R/M/N`) | **PASS** (`0` errors, 1 benign dup-vert warning at star seam, `ground_z = 0.0`) |

*(เทกซ์เจอร์น้ำที่ใช้ร่วมจากระบบ PigShower: `T_WaterStream_Beam = rbxassetid://81358746261101`, `T_WaterBubble_Soft = rbxassetid://91162228217476`)*

---

## 3. ตำแหน่งไฟล์ใน Repo และ Studio Instance Paths

### Repository Files (`assets/christmas/04_ChristmasFountain/`)
- **Blender Generators & QA Reports**:
  - `assets/christmas/04_ChristmasFountain/build_fountain_base.py`
  - `assets/christmas/04_ChristmasFountain/build_fountain_xmas_overlay.py`
  - `assets/christmas/04_ChristmasFountain/report_base.json`
  - `assets/christmas/04_ChristmasFountain/build_xmas_overlay_report.json`
- **Baked PBR Textures (1024px)**:
  - `assets/christmas/04_ChristmasFountain/textures/T_PlazaFountain_Base_{BC,R,M,N}.png`
  - `assets/christmas/04_ChristmasFountain/textures/T_PlazaFountain_XmasOverlay_{BC,R,M,N}.png`
- **Roblox Studio Luau Scripts**:
  - `assets/christmas/04_ChristmasFountain/studio/install_fountain.lua` *(Idempotent installer + WaterFX + ChristmasLights)*
  - `assets/christmas/04_ChristmasFountain/studio/patch_season_switcher.lua` *(Backup-safe `SeasonSwitcher.Apply` tint hook)*
  - `assets/christmas/04_ChristmasFountain/studio/verify_fountain_qa.lua` *(38-check automated Studio & round-trip QA)*

### Roblox Studio Instance Paths
- `Workspace.World.FarmWorld.HappyPigValley.CommunityPlaza.PigFountain.PlazaFountain_Base`
- `Workspace.World.FarmWorld.HappyPigValley.CommunityPlaza.PigFountain.FountainWaterFX`
- `Workspace.World.FarmWorld.HappyPigValley.SeasonOverlay_Christmas.PlazaFountain_ChristmasOverlay`
- `Workspace.World.FarmWorld.HappyPigValley.SeasonOverlay_Christmas.ChristmasFountainLights`
- `ServerStorage.SeasonPresets.Christmas.SeasonOverlay_Christmas.{PlazaFountain_ChristmasOverlay, ChristmasFountainLights}`
- `ServerStorage.SeasonPresets.Default.LegacyGoldenPigMonument`
- `ServerStorage.SeasonPresets.SeasonSwitcher` *(Backup: `ServerStorage.SeasonPresets.SeasonSwitcher_BackupPreFountain`)*
- `ServerStorage.AssetTemplates.PlazaKit.SM_PlazaFountain_Base`
- `ServerStorage.AssetTemplates.ChristmasOverlayKit.SM_PlazaFountain_XmasOverlay`

---

## 4. ผลการตรวจสอบ QA & Playtest

- **Blender Asset QA (`qa_check.py --profile roblox`)**: ผ่านทั้ง 2 โมเดล (`0` errors, `ground_z = 0.0`, outward normals, 0% UV OOB, ซ้อนตรวจ `review_combined.png` ไร้รอยแยกและไม่บังหัวฉีด) ✅
- **Studio Automated Audit (`verify_fountain_qa.lua`)**: **`38/38 PASSED`** (`0` failures) ✅
  - `Base`: `minY = 3.481 (err = 0.0000)`, `MeshRot = (0,0,0)`, `PackageLinks = 0`, `Unanchored = 0`, `MissingTex = 0`
  - `XmasOverlay` (Active & Preset): `minY = 3.481 (err = 0.0000)`, `MeshRot = (0,0,0)`, `PackageLinks = 0`, `Unanchored = 0`, `MissingTex = 0`
  - **ระยะห่างจาก `FarmerBen`** (`(-12.885, 3.496, 4.620)`): **`0.987` studs** (Base) / **`0.847` studs** (XmasOverlay) — ผ่านเกณฑ์ `>= 0.60` studs และตรวจภาพระยะใกล้ไม่ชน/ไม่ซ้อนทับ ✅
  - `FountainWaterFX`: `6` แผ่นผิวน้ำ, `12/12` `Beam` โค้งพาราโบลาเชื่อมหัวฉีดลงอ่างสะอาด, `13` `ParticleEmitter` ✅
  - `ChristmasFountainLights`: `17` `NightGlowOrb`, `6` `NightLight` (`missingNightBrightness = 0`) ✅
- **Season Switcher Round-Trip (`Christmas → Default → Christmas`)**:
  - `Default`: ถอด `SeasonOverlay_Christmas` หมดจด เหลือน้ำพุหินถาวร + สายน้ำไหลสีฟ้าใส `RGB(89, 200, 240)` ✅
  - `Christmas`: คืนค่าหิมะ พวงมาลัย โบว์ ดาวทอง ไฟแฟรี่ และน้ำสีเทอร์ควอยซ์ `RGB(76, 226, 245)` ครบ 100% ✅
- **Visual Multi-Time Verification**: ตรวจภาพจับหน้าจอครบ 5 มุม — Christmas Day (`15.6`) Hero + Close-up FarmerBen/Beams/Holly, Twilight (`18.4`), Night (`20.5`), และ Default Season (`15.6`) ✅
- **Live Playtest (`start_stop_play`)**: `get_console_output` **`0` Errors / `0` Warnings**, ยืนยัน Server runtime ครบทุกคอมโพเนนต์, ปิด Playtest กลับโหมด `Edit` เรียบร้อย ✅
- **Roblox Cloud Save**: บันทึกสำเร็จที่ **`version 390`** ✅
- **Symmetric Road & Curb Alignment (`v390`)**:
  - จัดแนว **`CandyCanePosts` ทั้ง 20 ต้น** ใหม่ให้สมมาตรตามศูนย์กลางถนนจริง (`MainVillageRoad Z = 13.0 ± 10.0`, `FarmPath2/5 X = -10.4 ± 9.4`, วงเวียน West/East `±12.0` รอบนอกขอบวงเวียน, Cul-de-Sac นอกรัศมี `9.8`, และหัวสะพานฝั่งตะวันออกนอกถนน) + ขยับ `RoadFenceDrift_30/32/34` ฝั่งเหนือไป `Z = -0.5` สมมาตรกับฝั่งใต้ (`Z = 26.5`) — ผลตรวจ Raycast **`Road/Curb Overlaps = 0`** ครบทั้ง Active และ `ServerStorage.SeasonPresets.Christmas` ✅
- **Full Christmas Prop Grounding Audit & Fix (`v389`)** *(ซิงก์ครบทั้ง Active `HappyPigValley` และ `ServerStorage.SeasonPresets.Christmas` รวม 112 ชิ้น/ชุด)*:
  - **`CandyCanePosts` (`20/20`)**: ยกขึ้นแนบพื้นพอดี (`+2.20..+2.33` studs) และย้าย `CandyCane_17`/`CandyCane_18` จากร่องน้ำข้างสะพานขึ้นมาวางบน `CoveDeck` (`X = 99.6`, `Z = 8.2 / 20.6`) รับหัวสะพานอย่างเรียบร้อย ✅
  - **`Snowmen` (`6/7`, `CuteSnowman_1..6`)**: ยกตุ๊กตาหิมะที่จมถึงช่วงอกขึ้นมาวางแนบพื้นหิมะเต็มตัว (`+2.20..+2.33` studs; `CuteSnowman_7` บนเนินกังหันลมวางตรงอยู่แล้ว) ✅
  - **`SnowDrifts` (`7/7`)**: ยกกองหิมะริมถนนและรอบนอก (`PerimeterDrift_17`, `RoadFenceDrift_30..35`) ขึ้นมาจากที่จมอยู่ `2.30` studs ให้เนียนรับพื้น (`minY = groundY - 0.14`) ✅
  - **`CoveWinterFoliage` (`19/23`)**: ยกพุ่มเบอร์รี่ริมบ่อ (`CoveBerryBush_1..9`) และกอกกหิมะ (`WinterReeds_1..10`) ขึ้นมาแนบตลิ่ง `EastMeadowCove` เต็มพุ่ม (คง `IslandBridge*` ที่วางบนเกาะสะพานไว้เดิม) ✅
  - **`FarmBerryBushes` (`30/30`) & Valley `SM_WinterBerryBush` (`30/30`)**: ยกพุ่มเบอร์รี่หิมะในฟาร์มทั้ง 6 แปลง (`BuildingChristmasOverlays`) และรอบหุบเขา (`Trees`) ขึ้นแนบพื้น (`+2.16..+2.20` studs) ✅
- **Plaza Benches & GiftBoxes Polish (`v388`)**:
  - หมุนม้านั่งรอบน้ำพุทั้ง 4 ตัว (`CommunityPlaza.Decorations.StylizedBenches.PlazaBench_1..4`) หันหน้าออกข้างนอก 180° (`pivotDot = +1.00`, `seatDot = +1.00`, `minY = 3.481`) ทั้งตัวโมเดลและ `BenchSeat` ✅
  - ยกกล่องของขวัญคริสต์มาสที่จมดินครบทั้ง 8 กอง (`GiftCluster_1..8`) ขึ้นมาวางแนบพื้นพอดี (`CircularStonePlaza = 3.456`, `VillageGreen_Main = 3.330`, ยกขึ้น `+2.20` studs) พร้อมขยับ `GiftCluster_1` `(5.40, 3.456, 35.00)` และ `GiftCluster_3` `(4.20, 3.456, -7.20)` ออกมาข้างบูธ `FestivalBooth`/`VillageMarket` ให้ไม่ซ้อนทับแผงร้านหรือ NPC — ซิงก์ครบทั้งใน Active `SeasonOverlay_Christmas` และ `ServerStorage.SeasonPresets.Christmas.SeasonOverlay_Christmas` ✅

---

## 5. งานถัดไปที่แนะนำ (Optional)

- ทดสอบ Playtest ผ่าน Mobile Device Simulator ใน Roblox Studio เพื่อดูความลื่นไหลของ `FountainWaterFX` + `SeasonAtmosphereController` บนหน้าจอมือถือ
- กด **Publish to Roblox** เมื่อพร้อมปล่อยอัปเดตธีมคริสต์มาสและน้ำพุ Plaza ขึ้นเซิร์ฟเวอร์จริง
