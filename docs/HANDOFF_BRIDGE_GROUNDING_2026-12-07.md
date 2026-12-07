# Handoff Log — Scenic Wooden Bridge Grounding & Cove Overlook Island Fix

- **วันที่อัปเดต**: 2026-12-07 (12:13 +07:00)
- **Roblox Place**: `[BETA TEST] HAPPY PIG FARM`
  - **Place ID**: `117448148254928` | **Universe ID**: `10780225925`
  - **Saved Cloud Version**: **`v379`** ✅ *(Saved to Roblox Cloud via `save_place`; ยังไม่ได้ Publish ขึ้น Production)*
  - **สถานะ Studio ปัจจุบัน**: โหมด `Edit` (ธีม `Christmas`, กล้องจัดเฟรมไว้ที่สะพาน `ScenicWoodenBridge` และเกาะฝั่งตะวันออก `BridgeEastIsland` แล้ว)
- **Git Repository**: `https://github.com/Aingkharat26/happy-pig-farm.git` (Branch `main`)

---

## 1. สาเหตุของปัญหาเดิม ("สะพานพื้นลอยและดูแปลกๆ")

จากการตรวจพิกัดและ Raycast โมเดล `SM_WoodenBridge` (`X = [100.30..116.24]`, `Z = [7.05..19.02]`, ฐานเสาหินขาวอยู่ที่ `Y = 3.40`):
1. **ฝั่งตะวันออก (`BridgeEastLanding` เดิม)**: เป็นทรงกระบอก `Cobblestone` เล็กแคบ (`เส้นผ่านศูนย์กลาง 9.80`, `Z = [8.18..17.98]`, `Y = [1.44..3.44]`) วางลอยตื้นๆ บนแผ่นน้ำแข็งกลางบ่อ ไม่มีฐานรากจมถึงพื้นบ่อ ไม่มีขอบตลิ่งธรรมชาติ และแคบกว่าความกว้างเสาสะพาน (`11.97`) ทำให้เสาหินขาวฝั่งตะวันออกทั้ง 2 ต้นยื่นลอยกลางอากาศเหนือแผ่นน้ำแข็ง
2. **ฝั่งตะวันตก (`MainVillageRoad`)**: ถนนสิ้นสุดที่ `X = 101.57` ในขณะที่ฐานเสาสะพานฝั่งตะวันตกยื่นเข้าไปถึง `X = 103.30` ทำให้ครึ่งในของเสาหินขาวฝั่งตะวันตก (`1.73 studs`) ยื่นลอยเหนือผิวน้ำแข็ง และใต้ขอบถนนไม่มีกำแพงฐานรากลงถึงก้นบ่อ
3. **ลูกไฟโคมสะพาน (`BridgeLight_1..4`)**: เคยวางลอยอยู่นอกโคมไฟ (`Y = 7.10`, เยื้องเข้ามาด้านในสะพาน ~2 studs) แทนที่จะอยู่ด้านในโคมแก้ว (`Y = 8.45`)
4. **Preset ระดับผิวน้ำ/น้ำแข็ง (`PondLayer_Christmas` & `PondLayer_Default` ใน `ServerStorage.SeasonPresets`)**: พบว่ารุ่นสำรองใน `ServerStorage` ยังค้างพิกัดเก่า (`Y = -0.65`, เยื้องแกน X/Z) ซึ่งจะทำให้แผ่นน้ำแข็งยุบลงหากกดสลับฤดูด้วย `SeasonSwitcher`

---

## 2. สรุปการแก้ไขใน Roblox Studio (`v379`)

### Studio Instance Paths ที่ปรับปรุง
- **ลบของเดิม**: `Workspace.World.FarmWorld.HappyPigValley.TerrainAndLandscape.EastMeadowCove.BasinStructure.BridgeEastLanding`
- **สร้างใหม่ — ตอม่อสะพานฝั่งตะวันตก**:
  - `...EastMeadowCove.BasinStructure.BridgeWestAbutment` (`Model`, 6 ชิ้น):
    - `WestAbutmentDeck` (`Cobblestone`, `X = [101.57..103.55]`, `Z = [6.03..20.03]`, `Top Y = 3.41`) ต่อจาก `MainVillageRoad` แบบไร้รอยต่อรองรับเสาสะพานฝั่งตะวันตกเต็มฐาน
    - `WestStoneFoundation` & `WestStoneFooting` (`Slate`) ฐานรากหินจมลึกถึง **`Y = -1.80`** (ลึกกว่าก้นบ่อ `PondDeepFloor` ที่ `-0.80`) ปิดช่องว่างลอยทุกมุมมอง
    - `WestStoneCap_North / South / Front` ขอบหินสีครีมอบอุ่นรับกับฐานเสาหินขาวของสะพาน
- **สร้างใหม่ — เกาะชมวิวฝั่งตะวันออกพร้อมตอม่อและบันไดลงบ่อ**:
  - `...EastMeadowCove.BasinStructure.BridgeEastIsland` (`Model`, 31 ชิ้น):
    - **ตอม่อฝั่งตะวันออก**: `EastAbutmentDeck` (`X = [112.98..116.58]`, `Z = [6.03..20.03]`, `Top Y = 3.41`), `EastStoneFoundation`, `EastStoneFooting` (จมถึง `Y = -1.80`), และ `EastStoneCap_North / South / Front` รองรับเสาสะพานฝั่งตะวันออกทั้ง 2 ต้นเต็ม 100%
    - **เกาะธรรมชาติ 3 ลอน (`Main`, `NorthLobe`, `SouthLobe`)**: ฐานหิน `IslandFooting_*` จมถึง `Y = -1.80` → ตลิ่งหิน `IslandBank_*` → พื้นผิวเกาะ `IslandGround_*` (`SeasonGround = true` สลับ `Snow ↔ Grass` อัตโนมัติตามฤดู) + ก้อนหินริมตลิ่ง `IslandShoreRock_1..6`
    - **ลานชมวิวปูหิน**: `IslandTerraceRim` (ขอบหินสีครีม) + `IslandTerraceDeck` (`Cobblestone`, `Top Y = 3.405` ไร้ Z-fighting)
    - **บันไดไม้ลงสู่บ่อน้ำแข็ง**: `IslandStepTop` + `IslandStep_1..4` (`WoodPlanks`, ลดระดับเรียบ `3.40 → 3.04 → 2.66 → 2.28 → 1.92 → 1.70`) พร้อมฐานรอง `IslandStepBase` และแก้มหิน `IslandStepCheek_North/South` จมถึง `Y = -1.80`
- **จัดตำแหน่งไฟโคมสะพาน**:
  - `...EastMeadowCove.ScenicWoodenBridge.BridgeLanternLights.BridgeLight_1..4` ย้ายเข้ากลางโคมแก้วจริงที่ `(101.20 / 115.40, 8.45, 7.80 / 18.20)` ขนาด `(0.42, 0.50, 0.42)`, `Transparency = 0.40`
- **ตกแต่งพุ่มไม้ & กอกกริมเกาะคริสต์มาส (ซิงก์ทั้ง Active และ Preset)**:
  - `SeasonOverlay_Christmas.CoveWinterFoliage` (ทั้งใน `Workspace` และ `ServerStorage.SeasonPresets.Christmas`): เพิ่ม `IslandBridgeBush_North/South` และ `IslandBridgeReeds_North/South`
- **ซิงก์พิกัดผิวน้ำแข็ง/ผิวน้ำใน `SeasonPresets`**:
  - อัปเดต `ServerStorage.SeasonPresets.Christmas.PondLayer_Christmas` และ `ServerStorage.SeasonPresets.Default.PondLayer_Default` ให้ตรงศูนย์กลางแอ่ง `(132.27, 13.08)` / `(108.27, 13.08)` และระดับความสูงจริง (`IceTopY = 1.70`, `WaterTopY = 1.62`)

---

## 3. ผลการตรวจสอบ QA

- **Pillar Grounding Audit (Raycast 12 จุดรอบฐานเสาทั้ง 4 มุม)**: ผ่าน **12/12 `SOLID`** ที่ `Y = 3.406–3.410` (`floating = 0`) ✅
- **Foundation Depth Audit (9 ฐานราก & ตลิ่ง)**: จมลึกถึง `Y = -1.75 .. -1.80` (ลึกกว่าพื้นบ่อ `-0.80`) ครบทุกชิ้น (`shallow = 0`) ✅
- **Walkway Profile Audit (ทุก 1 stud จาก `X = 100 → 134`)**: ทางเดินต่อเนื่องสมบูรณ์จาก `MainVillageRoad (3.41)` → `BridgeWalkDeck (3.60..4.78..3.50)` → `IslandTerraceDeck (3.41)` → `IslandStepTop (3.40)` → `IslandStep_1..4 (3.04..1.92)` → `IceMain (1.70)` ✅
- **SeasonSwitcher Round-Trip (`Christmas → Default → Christmas`)**:
  - `Default`: `WaterTopY = 1.62`, `IslandGround = Grass`, `ChristmasOverlay = false` ✅
  - `Christmas`: `IceTopY = 1.70`, `IslandGround = Snow`, `IslandBushes & IslandReeds = true` ✅
- **Cloud Save**: บันทึกขึ้น Roblox Cloud สำเร็จที่ **`version 379`** ✅

---

## 4. หมายเหตุ / ขั้นตอนถัดไป
- เปิดหน้าต่าง Roblox Studio ดูมุมมองสะพานและเกาะชมวิวใหม่ได้เลย (กล้องตั้งเฟรมไว้ที่สะพานแล้ว) — หากต้องการเพิ่มเฟอร์นิเจอร์เล็กๆ บนเกาะชมวิว (เช่น ม้านั่ง/โคมไฟ/ป้าย) หรือปรับขนาดเกาะ สามารถแจ้งปรับต่อได้ทันที
