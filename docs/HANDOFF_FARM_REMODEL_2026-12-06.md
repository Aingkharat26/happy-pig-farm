# Handoff & Next-Phase Plan — Happy Pig Farm 3D Remodel (Blender Skills + Roblox Studio)

- **วันที่อัปเดตล่าสุด**: 2026-12-06 (19:05 +07:00)
- **Roblox Place**: `[BETA TEST] HAPPY PIG FARM`
  - **Place ID**: `117448148254928` | **Universe ID**: `10780225925`
  - **Saved Cloud Version**: **`v325`** ✅ *(Saved to Roblox Cloud via `save_place`; ยังไม่ได้ Publish ขึ้น Production)*
  - **Creator**: `Enum.CreatorType.User` (`CreatorId: 1224025393`, Studio `UserId: 124810140`)
  - **Open Cloud Permissions**: `asset:read` ✅, `asset:write` ✅, Approved Upload Directory: `C:\Users\mketc\OneDrive\Documents\HappinessPig` ✅
- **Git Repository**: `https://github.com/Aingkharat26/happy-pig-farm.git` (Branch `main`)
- **Blender Environment**:
  - **Blender**: `5.3.0` (`C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`) + **RTX 5060 Ti** (`OPTIX` GPU Cycles baking)
  - **Blender Skills Repo**: `C:\Users\mketc\OneDrive\Documents\HappinessPig\tools\blender-skills\skills`
- **สถานะปัจจุบัน**:
  - ✅ **Phase 1 (`Farm 1`–`Farm 6`)** — เสร็จสมบูรณ์ **100%** (9 ชุด / 15 โมเดล, ป้าย `FARM 01`–`FARM 06`, `FarmId` 1–6, `PigShower` `ObjectValue` 36/36 ชี้ในแปลงตัวเอง, แก้บั๊ก `FoodAndWaterStation.CradledBase` ครบ 6 ฟาร์ม)
  - ✅ **Phase 2 (`CommunityPlaza`)** — เสร็จสมบูรณ์ **100%** (4 ชุด / 6 โมเดล `PlazaKit`, หมูทองฐานดอกไม้ล้วนตามภาพอ้างอิง, 4 ร้านค้าป้ายแนบชิด, 4 ม้านั่งพร้อม `Seat`, 8 เสาไฟธง, 4 แปลงดอกไม้โค้ง, ซุ้มหินรูนครอบ `PortalVortex` — NPC 4 ตัวและ Prompts ครบ)
  - ✅ **Phase 3 (`HappyPigValley` ต้นไม้, แลนด์มาร์ก & ถนน)** — เสร็จสมบูรณ์ **100%** (2 ชุด / 8 โมเดล `IslandKit`, แทนที่ต้นไม้และพุ่มไม้ทั้ง 112 จุด, กังหันลม Stylized บนเนินเหนือฟาร์ม 1, โซนสระน้ำ `EastMeadowCove` พร้อมสะพานไม้โค้ง+ท่าเรือ+เรือพาย, ปรับสีถนนทั้ง 24 ชิ้นกลมกลืน Plaza)
  - ✅ **Playtest (Client/Server)**: ผ่านด้วย **`0` Console Errors / Warnings**
  - ⬜ **Phase 4 (Final QA, Mobile Performance & Publish)**: รอทำในรอบถัดไป

---

## 1. โครงสร้างโฟลเดอร์โปรเจกต์ปัจจุบัน (จัดระเบียบแล้ว)

```text
C:\Users\mketc\OneDrive\Documents\HappinessPig\
├── README.md
├── .gitignore
├── docs/
│   ├── HANDOFF_FARM_REMODEL_2026-12-06.md   # ไฟล์นี้
│   ├── HANDOFF_LOG_2026-12-04.md
│   └── HANDOFF_LOG_2026-12-06.md
├── assets/
│   ├── farm/                                # Phase 1: 01_FenceKit .. 09_FoodWaterStation
│   ├── plaza/                               # Phase 2: 01_GoldenPigMonument .. 04_AdventurePortalFrame
│   ├── island/                              # Phase 3: 01_StylizedTreesKit, 02_IslandLandmarks
│   └── pigs/                                # AngelPig, GoldenWingedPig, references
└── tools/
    └── blender-skills/                      # Headless UV, OPTIX Bake, QA & Export pipeline
```

---

## 2. สรุปผลงานและ Roblox Asset IDs ทั้งหมด (รวม 29 โมเดล)

### Phase 1: `ServerStorage.AssetTemplates.FarmKit` (15 โมเดล) — ✅ เสร็จครบ `Farm 1`–`Farm 6`
| # | ชุด / โมเดล | Roblox Asset ID | Folder (`assets/farm/...`) | ขนาด (studs) | Tris (QA) | หมายเหตุ |
|---|---|---|---|---|---|---|
| 1a | `SM_FencePanel_A` | `122307329757432` | `01_FenceKit` | `7.65 × 4.66 × 0.93` | `2,376` | รั้วไม้สีขาว Modular |
| 1b | `SM_FencePanel_B` | `119037020837898` | `01_FenceKit` | `7.65 × 4.87 × 2.64` | `4,420` | รั้วไม้สีขาว + พุ่มดอกซากุระ |
| 1c | `SM_CornerLanternPillar` | `77293399185329` | `01_FenceKit` | `3.64 × 7.66 × 3.63` | `4,864` | เสาหินมุมฟาร์ม + โคมไฟทอง |
| 2 | `SM_FarmEntranceGate` | `134236494292807` | `02_EntranceGate` | `18.70 × 14.34 × 4.35` | `13,364` | ซุ้มประตูโค้ง + หัวหมูชมพูสวมมงกุฎทอง 3D |
| 3 | `SM_FarmOwnerSign` | `122103242333883` | `03_OwnerSign` | `10.87 × 8.18 × 3.50` | `3,380` | ป้ายเจ้าของฟาร์ม `FARM 01`–`FARM 06` (`FarmSignController`) |
| 4a | `SM_CobblePathTile` | `100035600730051` | `04_YardGroundKit` | `5.72 × 0.32 × 5.00` | `2,700` | แผ่นหินทางเดินมน 3D (`CanCollide=false`) |
| 4b | `SM_GrassFlowerBorder` | `90123327836077` | `04_YardGroundKit` | `11.04 × 1.43 × 3.21` | `2,268` | ขอบพุ่มหญ้าดอกไม้โค้ง 3D |
| 4c | `SM_MudPuddle` | `103429491697345` | `04_YardGroundKit` | `7.77 × 0.77 × 6.07` | `1,956` | แอ่งโคลนขอบนูน 3D |
| 5a | `SM_HayBaleStack` | `138279556632639` | `05_FarmPropsKit` | `10.49 × 3.96 × 3.83` | `1,028` | กองฟางสีเหลืองทองมัดเชือก |
| 5b | `SM_FarmBarrelCrate` | `73170726892408` | `05_FarmPropsKit` | `6.25 × 3.85 × 3.31` | `2,656` | ถังไม้ข้าวโพด + ลังแอปเปิลแดง |
| 6 | `SM_Farmhouse` | `132688792706268` | `06_Farmhouse` | `22.29 × 19.42 × 22.35` | `14,432` | โรงนาแดงหลังคา Texture ใหม่ (`rbxassetid://104635102366751`) |
| 7a | `SM_ProcessingFactory` | `102353430929768` | `07_ProcessingFactory` | `22.01 × 20.81 × 20.47` | `15,296` | โรงงานแปรรูปกันสาดชมพู-ขาว |
| 7b | `SM_CraftingTable` | `133084432962750` | `07_ProcessingFactory` | `6.43 × 3.74 × 3.58` | `3,652` | โต๊ะคราฟหน้าโรงงาน |
| 8 | `SM_PigShower` | `106951404848948` | `08_PigShower` | `12.98 × 15.65 × 15.28` | `11,018` | ฝักบัวดอกทานตะวัน + สระ + เป็ดยาง |
| 9 | `SM_FoodWaterStation` | `123840469877057` | `09_FoodWaterStation` | `19.42 × 4.82 × 5.14` | `8,580` | รางอาหาร & น้ำ + คืน Anchor `CradledBase` ครบ 6 ฟาร์ม |

**พิกัด & การตรวจระบบ Phase 1 (ครบ 6 ฟาร์ม):**
- `Farm 1`–`Farm 3` (`Z = -76.449`, Yaw `-180°`), `Farm 4`–`Farm 6` (`Z = 105.551`, Yaw `0°`)
- `FarmId = 1..6`, `FarmStatus = "Available"`, ป้าย `FARM 01`–`FARM 06` ครบ ✅
- `PigShower` `ObjectValue` (`Floor`, `Control`, `Slot1`–`Slot4`) ทั้ง 36/36 ชี้ภายในแปลงของตัวเอง ✅
- กู้คืน `FoodAndWaterStation.CradledBase` (Anchor ล่องหน `Anchored=true, CanCollide=false`, ผิวพื้น `Y=2.41`) แก้บั๊ก `PigCareService:256` ทำให้ `OpenTroughUI` & `ActivatePigShower` ทำงานครบทุกฟาร์ม ✅

---

### Phase 2: `ServerStorage.AssetTemplates.PlazaKit` (6 โมเดล) — ✅ เสร็จครบ `CommunityPlaza`
| # | ชุด / โมเดล | Roblox Asset ID | Folder (`assets/plaza/...`) | ขนาด (studs) | Tris (QA) | การติดตั้งใน `CommunityPlaza` |
|---|---|---|---|---|---|---|
| 1 | `SM_GoldenPigMonument` | `121491729660842` | `01_GoldenPigMonument` | `15.89 × 15.75 × 13.08` | `16,532` | กลางลาน (`PigFountain`) แท่นหิน+วงดอกไม้ล้วนตามภาพอ้างอิง หันหน้าเข้าหา `PlazaSpawn` |
| 2 | `SM_PlazaMarketStall` | `88995990795366` | `02_PlazaMarketStall` | `9.07 × 4.17 × 9.19` | `13,382` | แทน 4 บูธ (`MARKET`, `SNACKS`, `COMING SOON`, `SUPPLIES`) + ป้าย `SurfaceGui` แนบชิด + แสงโคมไฟ |
| 3a | `SM_PlazaBench` | `136494037763644` | `03_PlazaDecorKit` | `6.20 × 2.41 × 3.25` | `8,392` | 4 ตัววงใน (`R=15.5`, มุม 45°/135°/-135°/-45°) พร้อม `Seat` ล่องหน |
| 3b | `SM_PlazaBannerLamp` | `104227180779471` | `03_PlazaDecorKit` | `2.88 × 2.11 × 11.00` | `8,084` | 8 ต้นรอบขอบลาน (`R=34.4`) ขนาบทางเดิน 4 ทิศ พร้อม `PointLight` |
| 3c | `SM_PlazaPlanterArc` | `133295097634091` | `03_PlazaDecorKit` | `14.55 × 3.89 × 2.59` | `12,252` | 4 แปลงดอกไม้โค้งขอบนอก (`R=37.2`) หลัง 4 บูธ เว้นทางเดินเข้า 6 ฟาร์มโล่ง |
| 4 | `SM_AdventurePortalFrame` | `96539882949297` | `04_AdventurePortalFrame` | `11.83 × 4.32 × 12.22` | `9,840` | ซุ้มหินรูน+เถาวัลย์ครอบ `PortalVortex` (`CanCollide=false` + แยก Collider 2 เสาข้าง) |

**ระบบเกมเดิมใน `CommunityPlaza` ที่ตรวจผ่านครบ:**
- NPC ทั้ง 4 ตัว (`Farmer Ben`, `Lily`, `Mayor Hogwood`, `Mr. Celebration`) พร้อม `VillageDialogue` ProximityPrompt ✅
- `AdventurePortal.PortalVortex` พร้อม `AdventurePortalPrompt` ✅
- `PlazaSpawn` และทางเดินหลัก 4 ทิศไม่ถูกบัง ✅

---

### Phase 3: `ServerStorage.AssetTemplates.IslandKit` (8 โมเดล) — ✅ เสร็จครบ `HappyPigValley`
| # | ชุด / โมเดล | Roblox Asset ID | Folder (`assets/island/...`) | ขนาด (studs) | Tris (QA) | การติดตั้งใน `HappyPigValley` |
|---|---|---|---|---|---|---|
| 1a | `SM_StylizedPineTree` | `81369879158459` | `01_StylizedTreesKit/PineAndRound` | `10.15 × 9.68 × 18.00` | `6,108` | แทน `Pine` (12) + `TallMaple` (12) |
| 1b | `SM_StylizedAppleTree` | `90394563073100` | `01_StylizedTreesKit/PineAndRound` | `12.97 × 12.79 × 16.98` | `11,170` | แทน `Apple` (14) + `Oak` (12) + `Maple` (10) |
| 1c | `SM_StylizedSakuraTree` | `103996590196217` | `01_StylizedTreesKit/SakuraAndBush` | `13.50 × 13.50 × 14.50` | `9,588` | แทน `Cherry` ทั้ง 22 ต้น (ขยับพ้นขอบ Plaza) |
| 1d | `SM_StylizedFlowerBush` | `87734419640061` | `01_StylizedTreesKit/SakuraAndBush` | `4.50 × 4.00 × 2.79` | `5,640` | แทน `Bush` ทั้ง 30 พุ่ม (`CanCollide=false`) + 6 พุ่มรอบสระน้ำ |
| 2a | `SM_ValleyWindmill` | `109595301001517` | `02_IslandLandmarks/Windmill` | `24.01 × 17.97 × 30.16` | `15,618` | แทน `ValleyWindmill` บนเนินเหนือฟาร์ม 1 (สเกล `1.12×`, หันใบพัดเข้าหา Plaza) |
| 2b | `SM_WoodenBridge` | `75483281605632` | `02_IslandLandmarks/BridgeAndDock` | `11.97 × 15.94 × 6.51` | `11,708` | สะพานไม้โค้งโซน `EastMeadowCove` + ทางลาดเดินล่องหน 3 ช่วง + โคมไฟ |
| 2c | `SM_WoodenDock` | `124005568784217` | `02_IslandLandmarks/BridgeAndDock` | `8.45 × 13.96 × 4.21` | `8,666` | ท่าเรือไม้ฝั่งเหนือของ `EastMeadowCove` |
| 2d | `SM_RowBoat` | `112469514166871` | `02_IslandLandmarks/BridgeAndDock` | `4.32 × 9.02 × 2.42` | `5,664` | เรือพายลอยข้างท่าเรือใน `EastMeadowCove` |

- **Roads & Environment**: ปรับสีถนนทั้ง 24 ชิ้น (`Roads`) เป็นหินครีมอุ่น `(236, 216, 176)` กลมกลืนกับ `CommunityPlaza` และตัดขอบถนนตะวันออกให้ชนเชิงสะพาน `ScenicWoodenBridge` พอดี ✅

---

## 3. แผนงานที่เหลือ (Phase 4: Final QA & Publish)
- [ ] **4.1 Package Link Decision**: ตัดสินใจว่าจะ **ปลดลิงก์ `PackageLink`** ออกจาก Template ใน `FarmKit` / `PlazaKit` / `IslandKit` หรือไม่ (กันการกด Update Package แล้วสเกล `3.5714×` ย้อนกลับ)
- [ ] **4.2 Full Player Walkthrough**: เดินทดสอบจริงจาก `PlazaSpawn` → คุย NPC 4 ตัว → เดินข้ามสะพาน `EastMeadowCove` → เข้าทุกฟาร์ม (`FARM 01`–`06`) ทดสอบ `ActivatePigShower`, `OpenTroughUI`, โรงงาน, อัปเกรดบ้าน, และ `AdventurePortalPrompt`
- [ ] **4.3 Performance Check**: เช็ก FPS / Draw Calls / Triangle budget บน Mobile Device Simulator (โดยเฉพาะจำนวน Instance ของต้นไม้และรั้ว)
- [ ] **4.4 (Optional) Windmill Blade Animation**: ถ้าต้องการให้ใบพัด `ValleyWindmill` หมุนได้จริง สามารถแยก `SM_WindmillBlades` ออกจากหอคอยในรอบถัดไป
- [ ] **4.5 Final Save & Publish**: กด Save (`save_place`) และ Publish ขึ้น Production

---

## 4. กฎเทคนิคสำคัญที่พิสูจน์แล้ว (ห้ามลืม!)
1. **สายพาน Blender Headless**:
   - `"C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python-exit-code 1 -P <script.py>`
   - ใช้สคริปต์ใน `tools/blender-skills/skills`: `uv_pack.py` (1024px, margin 8px) → `bake_maps.py` (OPTIX GPU, `["basecolor","roughness","metallic","normal"]`, 32 samples) → `qa_check.py --profile roblox` (`0 errors`, `ground_z = 0.0`, outward normals) → `export_asset.py --preset roblox_gltf`
2. **การนำเข้า Roblox (`rbx-import-asset`)**:
   - GLB เข้ามาที่ `1 m = 1 stud` → คูณสเกล **`1 / 0.28` (`3.5714286`)** ด้วย `clone:ScaleTo(clone:GetScale() * factor)` เสมอ (ห้ามใช้ `ScaleTo(factor)` ตรงๆ)
   - ทุก `MeshPart` ตั้ง `Anchored = true`, `PivotOffset = CFrame.new(0, -part.Size.Y * 0.5, 0)`
   - ซุ้มประตู/สะพานที่เป็นช่องโค้ง ตั้ง `MeshPart.CanCollide = false` แล้ววาง Invisible Collider แยก (2 เสาข้าง หรือทางลาด 3 ช่วง) เพื่อไม่ให้ Convex Hull บล็อกผู้เล่น
3. **การวางป้าย `SurfaceGui` ให้แนบสนิท**:
   - คำนวณ `(face_center - mesh_bbox_center) / 0.28` จากสคริปต์ `.blend` แล้ววาง `plaque.CFrame = mesh.CFrame * CFrame.new(dx, dy, dz - 0.03)`
4. **Roblox Studio MCP ใน Swarm**:
   - เฉพาะ **Coordinator** เท่านั้นที่เรียก `Roblox_Studio` MCP ได้ (Worker context ไม่มีสิทธิ์) — แยก Blender Worker ปั้นขนาน + Verifier ตรวจ QA/ภาพ แล้วให้ Coordinator นำเข้าและจัดวางทีเดียว
