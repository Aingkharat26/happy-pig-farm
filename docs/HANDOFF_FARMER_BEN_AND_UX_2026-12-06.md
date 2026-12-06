# เอกสาร Handoff: Farmer Ben, Guided Tutorial, Logo Fix & Farm UX — Happy Pig Farm

- **วันที่**: 2026-12-06
- **Roblox Place**: `[BETA TEST] HAPPY PIG FARM`
  - **Place ID**: `117448148254928`
  - **Universe ID**: `10780225925`
  - **Creator UserId**: `1224025393`
- **Asset Workspace**: `D:\ModelPigHappyPigFarm`

---

## 1. Blender Skills Plugin (`/blenderskill`)
- **Plugin Path**: `C:\Users\DarkRecon\.gemini\config\plugins\blender-agent-skills\`
- **Installed Skills**: 29 skills (28 `blender-*` workflow skills + `blenderskill` entry-point router)

---

## 2. Stylized 3D Character: "Farmer Ben"
- **Source & Output Files**:
  - `C:\Users\DarkRecon\.gemini\antigravity\scratch\farmer_ben\Farmer_Ben.blend`
  - `C:\Users\DarkRecon\.gemini\antigravity\scratch\farmer_ben\Farmer_Ben_Render.png` (`1200×1400` Cycles render)
  - `D:\ModelPigHappyPigFarm\farmer_ben\Farmer_Ben_Roblox.glb` (28-bone skinned GLB, `4,782,528` bytes)
  - Textures & Render in repo: [`assets/characters/FarmerBen/`](../assets/characters/FarmerBen)
- **Specs & Asset QA (`profile="game"`)**:
  - **Proportions & Pose**: 1:4 head-to-body chubby cartoon ratio, A-pose facing forward, empty open hands, total height `1.323 m` in Blender (`5.75 studs` in Roblox after `4.27×` scale).
  - **Meshes (3 skinned `MeshPart`s, 0 n-gons)**:
    - `FarmerBen_Head`: `8,280` tris
    - `FarmerBen_Body`: `14,908` tris
    - `FarmerBen_Accessory` (woven straw hat, terracotta band, green leaf): `6,794` tris
  - **QA Result**: `pass: True`, `errors: []` (`15,043` verts, `29,982` tris total).
- **Roblox Uploaded Assets**:
  - **Model Asset ID**: `122045782964219` (`FarmerBen_Stylized`, `Approved`)
  - **SurfaceAppearance Maps**:
    - `FarmerBen_Head`: ColorMap `rbxassetid://72145286864880`, RoughnessMap `rbxassetid://80969001299836`
    - `FarmerBen_Body`: ColorMap `rbxassetid://123749941660720`, RoughnessMap `rbxassetid://131409296048299`
    - `FarmerBen_Accessory`: ColorMap `rbxassetid://91087357734973`, RoughnessMap `rbxassetid://89406700598851`, NormalMap `rbxassetid://132073109549887`
- **Placement & Animation in Studio**:
  - แทนที่ template ที่ `ServerStorage.MapAssetTemplates.VillageNPCs.FarmerBen` และ live NPC ที่ `Workspace.World.FarmWorld.HappyPigValley.CommunityPlaza.VillageNPCs.FarmerBen`
  - จัดวางกึ่งกลางหน้า `PigFountain` ที่ `(-5.1304, 1.3656, 4.22)` หันหน้าไปทาง `-Z` (`RootPart.Size = 0.2 × 0.2 × 0.2`, `boxBottomY = 1.2656`)
  - ผูก `ImportedClips` (`Idle`, `Greeting`, `Talking`, `LookAround`, `AdjustCap` ฯลฯ) เข้ากับ skeleton 28 bones (`ImportedRig = true`) ควบคุมด้วย `ImportedNPCMotion`

---

## 3. Farmer Ben Guided Tutorial & Beginner Q&A
- **`ReplicatedStorage.Shared.Config.NPCConfig`**:
  - อัปเดต `Id = "Ben"` พร้อมหัวข้อ Q&A สองภาษา (TH/EN) สำหรับผู้เล่นใหม่:
    1. การดูแลหมู (ให้อาหาร, เติมน้ำ, อาบน้ำ, รักษาหมูตัวเขียว/ป่วย)
    2. ร้านค้า, การขายหมู และการอัปเกรดฟาร์ม
    3. การผสมพันธุ์ (Breeding) และสมุดสะสม Pigdex
  - เพิ่ม `HasGuidedTutorial = true`
- **`StarterPlayer.StarterPlayerScripts.Controllers.NPCInteractionController`**:
  - ขยายการ์ดบทสนทนาให้รองรับ 4 ปุ่มตัวเลือก เพิ่ม **`★ เริ่มโหมดนำทางทีละขั้น (Guided Tutorial)`** / **`★ Start Guided Tutorial`**
- **`StarterPlayer.StarterPlayerScripts.Controllers.TutorialController` & `StarterPlayerScripts.Main`**:
  - เพิ่มทัวร์แนะนำผู้เล่นใหม่ 5 ขั้นตอน (`FarmerBenTutorial` ScreenGui + ลูกศรนำทาง 3D `Beam` & `BillboardGui`):
    1. ทักทาย Farmer Ben (`talk_ben`)
    2. เดินไปที่ประตูฟาร์มของคุณ (`go_farm`)
    3. เติมอาหารและน้ำ (`feed_water`)
    4. อาบน้ำและรักษาหมู (`shower_heal`)
    5. ร้าน Lily, ผสมพันธุ์ และ Pigdex (`shop_breed`)
  - รองรับปุ่ม `Next` / `Finish` / `Skip` และสลับภาษา TH/EN แบบทันทีผ่าน `PigUILanguage`

---

## 4. Loading Screen Logo Fix, Christmas Update & UI Bugfixes
- **Christmas Loading Screen Update (`logo_christmas_xmas.png` & `bg_christmas_xmas.png` → `assets/ui/loading/`)**:
  - **Christmas Logo (`logo_christmas_xmas.png`)**: ลบพื้นหลังตารางหมากรุกออกด้วย border flood-fill ที่ความละเอียดต้นฉบับเต็ม **`1024×682`** (ไม่ลดขนาด) คงหิมะ/ตัวอักษร/ใบฮอลลี่ครบถ้วน อัปโหลดขึ้น Roblox เป็น `rbxassetid://93480074731173` (deprecated — replaced by RGB edge-bled `111535163532871` + 60fps pure-UI falling snow frames/crystals) และอัปเดต `LOGO_ART_ID` ใน `ReplicatedFirst.LoadingScreen`
  - **Christmas Background (`bg_christmas_xmas.png`)**: แปลงเป็น PNG ความละเอียดต้นฉบับเต็ม **`1024×576`** (ไม่ลดขนาด) อัปโหลดขึ้น Roblox เป็น `rbxassetid://109620822878187` และอัปเดต `HERO_ART_ID` ใน `ReplicatedFirst.LoadingScreen`
  - **Christmas Snow Effect (`ReplicatedFirst.LoadingScreen`)**: ปรับ `LogoHalo` เป็นสีฟ้าน้ำแข็งฤดูหนาว (`210, 240, 255`) พร้อมเพิ่ม `ChristmasSnowLayer` (เกล็ดหิมะ 24 ชิ้นลอยทั่วหน้าจอ) และ `LogoSnowLayer` (เกล็ดหิมะ 8 ชิ้นลอยรอบโลโก้)
- **Previous Logo Image Fix (`HappyPigFarm_Logo_Fixed.png` → `assets/ui/HappyPigFarm_Logo_Fixed.png`)**:
  - ลบพื้นหลังสีขาวด้านนอกด้วย color decontamination และ 4px edge bleed (`372×253` transparent PNG; เก็บหูขวา มือขวา และหางม้วนของหมูครบถ้วน) อัปโหลดเป็น `rbxassetid://96651003478868` (`Approved`)
- **`ReplicatedFirst.LoadingScreen` (Line 431)**:
  - Forward-declare `local closeLoading: () -> ()` ก่อน `logoHit.Activated` เพื่อแก้ error `attempt to call a nil value` เมื่อคลิกโลโก้หลังโหลดเสร็จ
- **`StarterPlayer.StarterPlayerScripts.UI.GameHUD` (Line 3435)**:
  - แก้ `invalid argument #2 to 'format' (string expected, got nil)` โดย fallback ไปที่ `firstQ.TitleEN or firstQ.Title or "Quest"` ให้ตรงกับ `DailyQuestConfig.Title`

---

## 5. Pig Shower Valve, Crafting Table & Factory UI Relocation (`Farm 1`–`Farm 6`)
- **Pig Shower (`PigShower` + `ReplicatedStorage.Shared.Config.PigShowerConfig` + `GameHUD`)**:
  - จัดตำแหน่ง `ShowerFittings` (`ShowerButton`, `ButtonStand`, `ButtonStoneBase`, `ActivationPoint`) ให้ตรงกับวาล์วสีแดง (`SM_PigShower_Mesh.CFrame * CFrame.new(5.15, -5.15, -0.35)`), ตั้ง `MaxActivationDistance = 16`, `RequiresLineOfSight = false`, `ActionText = "กดอาบน้ำหมู"`
  - เพิ่ม `PigShowerConfig.PromptDistance` จาก `12` เป็น `22` เพื่อให้กด `E` ได้เสมอเมื่อเห็น Prompt
  - เพิ่มแอนิเมชันมือหมุนวาล์วฝั่ง client (`0.72s` procedural `RightShoulder`/`RightElbow`/`RightWrist`) ใน `GameHUD` เมื่อเรียก `ActivatePigShower`
- **Crafting Table (`ProcessingFactory.CraftingTable`) & Crafting UI (`GameHUD`)**:
  - ย้าย `CraftingTable` ทั้ง 6 ฟาร์มไปชิดผนังอิฐแดงด้านยาวของ `StylizedFactoryBuilding` (`CFrame.new(-12.7, 0, -4.2) * CFrame.Angles(0, math.rad(90), 0)`) หันหน้าออกสู่ลานฟาร์ม
  - เพิ่ม `CraftingPrompt` (`ActionText = "เปิดโต๊ะคราฟ"`, `ObjectText = "โต๊ะคราฟวัตถุดิบ"`, `MaxActivationDistance = 12`, `RequiresLineOfSight = false`)
  - แยก UI คราฟวัตถุดิบออกมาเป็น `openCraftingModal()` ใน `GameHUD` เรียกผ่าน `CraftingPrompt` และนำออกจาก `openUpgradeModal("Factory")`

---

## 6. VIP Overhead Badge Redesign
- **Generated Asset (`icon_vip_overhead.png` → `assets/ui/icons/icon_vip_overhead.png`)**:
  - เจนภาพป้าย VIP แบบใหม่สไตล์หรูหราพร้อมน้องหมูสวมมงกุฎน่ารักๆ (remaster ป้ายหกเหลี่ยมกรอบทอง 3 มิติ + มงกุฎประดับอัญมณี + พื้นงาช้าง + น้องหมูชมพู) ลบพื้นหลังสีขาวเป็น PNG โปร่งใสขนาด `512×266`
  - อัปโหลดขึ้น Roblox เป็น `rbxassetid://118836294020809`
- **`ServerScriptService.Services.PlayerService` (`updateVipOverheadTag`)**:
  - เปลี่ยนจากกรอบ UI หลายชั้น + `GlowBack` ที่ดูรก มาใช้ `ImageLabel` (`ScaleType = Enum.ScaleType.Fit`) แสดง `rbxassetid://118836294020809`
  - ใช้ขนาดแบบไฮบริด `UDim2.new(1.5, 36, 0.72, 18)` (`MaxDistance = 75`, `StudsOffsetWorldSpace = Vector3.new(0, 2.35, 0)`) เพื่อไม่ฟิกขนาดตายตัวจนใหญ่เกินเวลาซูมเข้าหรือรกหน้าจอ
  - เพิ่มเอฟเฟกต์เล็กน้อยแบบพอดี: `PulseScale` (`UIScale`), ดาววิบวับ `Sparkle1`/`Sparkle2` (`✦` สีทอง) และ `VIPTagAura` `ParticleEmitter` แบบบางเบา (`Rate = 2`, `Size = 0.09`)
- **`StarterPlayer.StarterPlayerScripts.UI.GameHUD` (`RunService.RenderStepped`)**:
  - ขับแอนิเมชันลอยขึ้น-ลงนุ่มนวล (`math.sin(t * 2.4) * 0.04`), หายใจขยายเบาๆ (`1 ± 0.018`) และกระพริบหมุนดาว `Sparkle1`/`Sparkle2`

---

## 7. Purge Retired Pig Breeds (`P021` Ninja Pig & `P022` Mecha Titan Pig) from All Players
- **Root Cause**: ใน `ServerScriptService.Data.PigDataStore` (`migrate()`), บรรทัด `records[id] = record` อยู่นอกเงื่อนไข `if breed then ... end` ทำให้หมูสายพันธุ์ที่ถอดออกจาก `PigBreedRegistry` (`P021`, `P022`) ยังถูกโหลดเข้าคลัง/หน้าต่าง `MyPigs` ของผู้เล่นเก่าและถูกเซฟกลับเข้า DataStore ต่อเนื่อง
- **Fix (`ServerScriptService.Data.PigDataStore`)**:
  - ย้าย `records[id] = record` เข้าไปอยู่เฉพาะเมื่อ `breed` มีอยู่ใน `PigBreedRegistry` เท่านั้น (หมูที่ไม่มีใน `PigBreedRegistry` เช่น `P021`, `P022` จะถูกลบออกจาก `session.Pigs` และ DataStore ของทุกคนอัตโนมัติเมื่อเข้าเกม)
  - กรอง `session.Discoveries` ใน `Store.Open()` ให้เก็บเฉพาะ `BreedId` ที่ยังอยู่ใน `BreedRegistry.ById` เท่านั้น

---

## 8. Pending / Recommended Next Steps
- กด **Play** ใน Roblox Studio เพื่อทดสอบ:
  1. กด `E` ที่วาล์วอาบน้ำหมูสีแดง (ตรวจตำแหน่ง Prompt, แอนิเมชันหมุนวาล์ว และหมูอาบน้ำ)
  2. กด `E` ที่โต๊ะคราฟข้างโรงงาน (ตรวจว่า `openCraftingModal()` เปิดขึ้นมาถูกต้อง)
  3. คุยกับ Farmer Ben ที่ Plaza และลองเล่น Guided Tutorial ครบทั้ง 5 ขั้นตอน
- กด **`Ctrl + S`** ใน Roblox Studio เพื่อบันทึกการแก้ไขทั้งหมดขึ้น Roblox Cloud
