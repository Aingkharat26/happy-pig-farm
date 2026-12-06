# Handoff Log — Christmas Terrain, Roads, Frozen Cove, Day/Night Cycle & Season Switcher

- **วันที่อัปเดต**: 2026-12-06 (20:10 +07:00)
- **Roblox Place**: `[BETA TEST] HAPPY PIG FARM`
  - **Place ID**: `117448148254928` | **Universe ID**: `10780225925`
  - **Saved Cloud Version**: **`v336`** ✅ *(Saved to Roblox Cloud via `save_place`; ยังไม่ได้ Publish ขึ้น Production)*
  - **สถานะ Studio ปัจจุบัน**: โหมด `Edit` (เปิดธีม **`Christmas`** อยู่ พร้อมสลับกลับ **`Default`** ได้ทันที)
- **Git Repository**: `https://github.com/Aingkharat26/happy-pig-farm.git` (Branch `main`)

---

## 1. สถาปัตยกรรม 2 ชั้น (Base Environment ถาวร + Seasonal Overlay สลับได้)

เพื่อเก็บโมเดลเดิมทั้ง 29 ชิ้นจาก Phase 1–3 และต้นไม้เดิมทั้ง 112 ต้นไว้ครบ 100% โดยไม่ต้องปั้นใหม่ทุกรอบเทศกาล ได้จัดโครงสร้างเป็น 2 ชั้น:

1. **ชั้นฉากฐานถาวร (`Base Environment`)** — ใช้ได้ทั้งฤดูปกติ (`Default`) และทุกเทศกาลในอนาคต:
   - **`Workspace.Terrain`**: ปั้นภูเขาหุบเขาใหม่เป็น **ยอดเขา Alpine 12 ยอดโค้งธรรมชาติรอบทิศ 360°** (แทนกรอบสี่เหลี่ยมเดิม) + เนินกังหันลมทางเหนือ (`-71.3, 16.3, -169.6`) โดยแยกชั้นวัสดุ `Grass` (พื้นราบ/ยอดเขา) และ `Rock` (ลาดชัน) เพื่อให้สลับ `Grass ↔ Snow` ได้ในคำสั่งเดียว
   - **`Workspace.World.FarmWorld.HappyPigValley.Roads`**: ลบขอบ `SmoothPlastic` แข็งๆ เดิม, เพิ่ม **จุดตัดวงเวียนโค้งมน** (`RoadRound_WestCross`, `RoadRound_EastCross`), ปลายถนนโค้งตะวันตก (`RoadRound_WestCulDeSac`), ทางเชื่อมหน้าประตูฟาร์ม 6 แปลง (`FarmApron_1..6`), และวาง **ขอบหินถนนมน 3D (`BaseRoadCurbs` 46 ชิ้น)** จาก Blender (`SM_RoadCurb_Straight`)
   - **`Workspace.World.FarmWorld.HappyPigValley.TerrainAndLandscape.EastMeadowCove`**: แยกพื้นสนามตะวันออกเปิดช่องแอ่งจริง (`BasinStructure`), ปั้นตลิ่งดิน-หินจมลงพื้นจริง (~4 studs), เพิ่มบันไดไม้ลงท่าเรือ (`DockStep_1..3`), ปรับระดับ `ScenicWoodenDock` & `ScenicRowBoat` ให้รับกับผิวน้ำ/น้ำแข็ง, และติดไฟโคมอุ่นบนสะพาน 4 มุม (`BridgeLanternLights`)
2. **ชั้นสำรองฤดูปกติ & ชั้นธีมคริสต์มาส (`ServerStorage.SeasonPresets`)**:
   - **`ServerStorage.SeasonPresets.Default`**: สำรอง `Trees` เดิมครบ **112 ต้น**, `Decorations` เดิมครบ **480 ชิ้น**, `LightingConfig`, `TerrainConfig`, `PondLayer_Default`, `PondShoreBushes` (6 พุ่ม), และ `RoadsLegacyBackup`
   - **`ServerStorage.SeasonPresets.Christmas`**: เก็บชุดต้นไม้หิมะหลายแบบ (`Trees` รวม 135 ต้น), `PondLayer_Christmas` (แผ่นน้ำแข็งเทอร์ควอยซ์+แพหิมะ), และ `SeasonOverlay_Christmas` (`FairyStringLights` 8 ช่วงเชื่อม `PlazaBannerLamp_1..8` ครบวง, `ChristmasWreaths` 8 พวงบนเสาไฟ Plaza, `CandyCanePosts` 20 ต้น, `Snowmen` 7 ตัว, `GiftBoxes` 8 กอง, `SnowDrifts` 20 กองนอกเขตฟาร์ม, `CoveWinterFoliage` กอกกหิมะ 10 + พุ่มเบอร์รี่ 9, และ **`BuildingChristmasOverlays`** คลุมอาคารทั้ง 6 ฟาร์ม + 4 ร้านค้า Plaza)
   - *หมายเหตุจาก Visual QA*: ถอดก้อนหิน/หน้าผาแยกชิ้น (`BaseAlpineRocks`) ออกจากฉากหลังได้รับฟีดแบ็กว่ากลมกลืนกว่าเมื่อใช้ภูเขาหิมะเรียบสลับต้นสนหิมะ แต่ยังเก็บ Template ครบไว้ใน `ServerStorage.AssetTemplates.BaseTerrainKit`

---

## 2. สคริปต์ระบบใหม่ (Day/Night Cycle, Snowfall & One-Click Season Switcher)

| Studio Path | ประเภท | หน้าที่หลัก |
|---|---|---|
| `ServerStorage.SeasonPresets.SeasonSwitcher` | `ModuleScript` | สลับธีม **`Default` ↔ `Christmas`** ใน 1 คำสั่ง (สลับ `Terrain` `Grass↔Snow`, สีพื้น/ขอบ Plaza, `Trees` 112↔135, `Decorations`, ผิวน้ำ/น้ำแข็งบ่อ, `SeasonOverlay_Christmas`, และ `Lighting`) |
| `ServerScriptService.World.DayNightService` | `Script` | ระบบเวลาในเกม (รอบ 8 นาที = `480s`) เปลี่ยนบรรยากาศลื่นไหลตั้งแต่เช้า → แดดบ่ายอุ่น (`15.6`) → ยามเย็น Twilight → กลางคืนคริสต์มาส พร้อมเร่งความสว่างโคมไฟ/สายไฟระย้า/ดาวต้นคริสต์มาส (`NightLight=true`, `NightGlowOrb=true`) อัตโนมัติ |
| `StarterPlayer.StarterPlayerScripts.Controllers.SeasonAtmosphereController` | `LocalScript` | ระบบหิมะตกฝั่ง Client (1 `ParticleEmitter` ติดตามเหนือกล้องผู้เล่น ประหยัดสเปกมือถือสูงสุด) เปิดอัตโนมัติเฉพาะเมื่อ `ActiveSeason == "Christmas"` |

### วิธีควบคุมและสลับธีมใน Studio Command Bar
```lua
-- สลับกลับฤดูปกติ (Default) พร้อมภูเขา ถนนโค้ง และแอ่งบ่อน้ำที่อัปเกรดแล้ว:
require(game.ServerStorage.SeasonPresets.SeasonSwitcher).Apply("Default")

-- สลับเป็นธีมคริสต์มาส (Christmas):
require(game.ServerStorage.SeasonPresets.SeasonSwitcher).Apply("Christmas")
```
- **Attributes บน `Workspace` (ปรับได้สดๆ)**:
  - `ActiveSeason`: `"Christmas"` หรือ `"Default"`
  - `DayNightCycleEnabled`: `true` / `false`
  - `DayLengthSeconds`: `480` (วินาทีต่อ 1 วันในเกม)
  - `TimeOfDayOverride`: `-1` (วิ่งเวลาอัตโนมัติ) หรือใส่ `0`–`24` เพื่อล็อกเวลาทดสอบ (เช่น `15.6` แดดบ่ายอุ่น, `18.4` ยามเย็น Twilight)

---

## 3. รายการโมเดล 3D ชุดใหม่ทั้งหมด (16 โมเดล — Blender 5.3 OPTIX PBR, QA 0 Errors)

### `ServerStorage.AssetTemplates.BaseTerrainKit` (`assets/christmas/01_BaseTerrainKit/`)
| โมเดล | Roblox Asset ID | ขนาด (studs) | Tris | สถานะการใช้งาน |
|---|---|---|---|---|
| `SM_CliffWall_A` | `80342061204802` | `26.00 × 12.00 × 22.00` | `986` | เก็บเป็น Template ใน `BaseTerrainKit` |
| `SM_CliffWall_B` | `132787289408881` | `20.00 × 14.00 × 32.00` | `876` | เก็บเป็น Template ใน `BaseTerrainKit` |
| `SM_BoulderCluster_A` | `93731633564815` | `10.00 × 8.00 × 5.20` | `1,164` | เก็บเป็น Template ใน `BaseTerrainKit` |
| `SM_BoulderCluster_B` | `98734217511965` | `7.50 × 6.50 × 7.50` | `864` | เก็บเป็น Template ใน `BaseTerrainKit` |
| `SM_RoadCurb_Straight` | `137654249285965` | `12.00 × 1.80 × 1.00` | `972` | วางเรียงขอบถนนถาวร `Roads.BaseRoadCurbs` (46 ชิ้น) |
| `SM_RoadCurb_Corner` | `104707026133510` | `6.00 × 6.00 × 1.00` | `1,048` | เก็บเป็น Template ใน `BaseTerrainKit` |

### `ServerStorage.AssetTemplates.SnowFoliageKit` (`assets/christmas/02_SnowFoliageKit/`)
| โมเดล | Roblox Asset ID | ขนาด (studs) | Tris | การติดตั้งใน `SeasonPresets.Christmas` |
|---|---|---|---|---|
| `SM_SnowPineTree_Tall` | `132923988266757` | `10.76 × 10.26 × 19.00` | `5,522` | ต้นสนสูงหิมะ (28 ต้นในหุบเขา + ต้นสนบนเนินเขา) |
| `SM_SnowPineTree_Round` | `93263569175587` | `11.82 × 12.19 × 14.00` | `7,528` | ต้นสนพุ่มกลมหิมะ (26 ต้นในหุบเขา + ต้นสนบนเนินเขา) |
| `SM_ChristmasTree_Ornament` | `117064500749841` | `13.18 × 12.82 × 17.50` | `10,480` | ต้นคริสต์มาสประดับดาวทอง & ไฟอุ่นรอบ Plaza (28 ต้น) |
| `SM_WinterBerryBush` | `101084060283640` | `4.80 × 4.40 × 3.00` | `3,722` | พุ่มเบอร์รี่แดงคลุมหิมะ (30 พุ่มหุบเขา + 9 พุ่มริมบ่อน้ำ) |
| `SM_WinterReeds` | `98268337027284` | `4.20 × 3.80 × 4.50` | `1,940` | กอกกคลุมหิมะริมบ่อน้ำแข็ง `EastMeadowCove` (10 กอ) |

### `ServerStorage.AssetTemplates.ChristmasOverlayKit` (`assets/christmas/03_ChristmasOverlayKit/`)
| โมเดล | Roblox Asset ID | ขนาด (studs) | Tris | การติดตั้งใน `SeasonOverlay_Christmas` |
|---|---|---|---|---|
| `SM_SnowDriftMound` | `130528791672686` | `16.00 × 9.00 × 3.20` | `836` | กองหิมะนุ่มปิดรอยต่อขอบเขา/รั้ว/ถนน/บ่อน้ำ (40 กอง) |
| `SM_ChristmasWreath` | `85048894946847` | `2.60 × 0.85 × 2.80` | `2,596` | พวงมาลัยคริสต์มาสติดบนเสาไฟ Plaza เดิม 8 ต้น |
| `SM_CandyCanePost` | `106966489175980` | `1.94 × 1.81 × 5.20` | `1,588` | เสาลูกกวาดแดง-ขาวประดับทางเข้า Plaza/แยก/สะพาน (20 ต้น) |
| `SM_CuteSnowman` | `87428484189710` | `5.06 × 4.26 × 7.20` | `4,188` | ตุ๊กตาหิมะสวมผ้าพันคอแดงประดับจุดชมวิว (7 ตัว) |
| `SM_GiftBoxCluster` | `131688164987992` | `5.51 × 4.64 × 3.54` | `3,192` | กองกล่องของขวัญประดับรอบ Plaza และมุมถนน (8 กอง) |

---

## 4. ผลการตรวจสอบ QA & Playtest
- **3D Blender Pipeline QA**: ผ่าน **16/16 โมเดล** (`0 errors`, `ground_z = 0.0`, outward normals, 1024px OPTIX PBR baked textures, `PackageLink` ถอดแล้ว, สเกล `3.5714×` ครบ)
- **Season Switcher Round-Trip (`Christmas → Default → Christmas`)**: ทดสอบสลับไป `Default` ยืนยันคืนค่า `Trees = 112`, `Decorations = 480`, `PondLayer_Default = true`, `Overlay = false` ครบ 100% แล้วสลับกลับ `Christmas` เรียบร้อย
- **Playtest (Client + Server)**:
  - Console Output: **`0` Errors / Warnings** ✅
  - `DayNightService`: `ClockTime` เดินอัตโนมัติลื่นไหล + ทดสอบโหมด Twilight (`18.4`) ไฟโคม/สายไฟระย้า/ดาวต้นคริสต์มาสสว่างอบอุ่น (ปรับลดความจ้า Bloom `0.26` และ `NightBrightness` ไม่ให้หิมะสว่างจ้าเกินไป) ✅
  - `SeasonAtmosphereController`: หิมะตกฝั่ง Client ทำงาน (`enabled=true`, `rate=48`) ✅
- **Terrain Seating Audit (135 ต้น)**: ตรวจ Raycast ยกต้นไม้ริมขอบหุบเขา 21 ต้น + SnowDrifts 2 กองที่จมในเนินเขาขึ้นมาวางบนผิวภูเขาพอดีทั้งใน Active `Trees`, `SeasonPresets.Christmas.Trees`, และ `SeasonPresets.Default.Trees` (`stillBuried = 0`, `floating = 0`) ✅
- **Farm Clearance & Dock Texture Fix (`v334`)**:
  - ลบ `SnowDrifts` ที่ยื่นทับขอบ/ใต้บ้านใน `Farm 1–6` ออกครบทั้ง **20 กอง** (เหลือ `0` กองในเขตฟาร์มทั้งใน Active และ `SeasonPresets.Christmas`) ✅
  - แก้ `ScenicWoodenDock` (และ Template `IslandKit.02_IslandLandmarks.SM_WoodenDock`) ที่ขึ้นสีเทาจาก `SurfaceAppearance` fallback โดยกำหนด `TextureID = rbxassetid://121558313279546` ตรงๆ — สีไม้ ถังไม้ ลังแอปเปิล และโคมไฟกลับมาครบสมบูรณ์ ✅
- **Christmas Building & Farm Overlay (`v336`)**:
  - **ฟาร์มทั้ง 6 แปลง (`Farm 1–6`)**: ใส่แผ่นหิมะคลุมหลังคาโรงนาแดง (`BarnSnowRoof`), หลังคาโรงงานแปรรูปชมพู (`FactorySnowRoof`), พวงมาลัยหน้าจั่ว & เสาซุ้มประตู, ไฟสายสีอุ่นตามชายคา/กันสาด/ซุ้มประตู (`NightGlowOrb=true` + `NightLight=true` เปิดสว่างอัตโนมัติตอนกลางคืน), สลับขอบหญ้าด้านในรั้ว `GrassBorder*` ทั้ง 30 ชิ้นเป็นหิมะ + ซ่อน `SM_GrassFlowerBorder_Mesh` และวางพุ่มเบอร์รี่หิมะ `SM_WinterBerryBush` 30 พุ่มแทน (คง `WalkableGround` สีอุ่นให้เห็นตัวหมูชัด) ✅
  - **4 ร้านค้าใน `CommunityPlaza`**: ใส่แผ่นหิมะคลุมหลังคากันสาด + ปุยหิมะขอบชายคา + ไฟสายอุ่นใต้ชายคาครบทั้ง 4 บูธ ✅
  - **SeasonSwitcher Round-Trip ผ่าน 100%**: `Default` คืนค่า `Border=Grass, FlowerTrans=0, Overlay=false` ↔ `Christmas` เปิด `Border=Snow, FlowerTrans=1, Overlay=true, BuildingOverlays=true` โดยไม่แก้โมเดล Phase 1–2 เดิมเลย ✅
- **Cloud Save**: บันทึกขึ้น Roblox Cloud สำเร็จที่ **`version 336`** ✅

## 5. งานถัดไปที่แนะนำ (Optional)
- ปรับเวลา `DayLengthSeconds` บน `Workspace` Attribute ได้ตามจังหวะเกมที่ต้องการ (ปัจจุบัน `480` วินาที)
- เมื่อพร้อมปล่อยจริงให้ทดสอบ Playtest บน Mobile Device Simulator แล้วค่อยกด **Publish to Roblox**
