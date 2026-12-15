# แผนแม่บทปรับโฉม UI ทั้งเกม (Happy Pig Farm — Master UI Redesign Plan)

> **สถานะเอกสาร:** รอการยืนยันจากผู้ใช้ (Pending User Confirmation — ยังไม่มีการแก้ไข `GEMINI.md` หรือโค้ด Lua ในเกม)  
> **วันที่จัดทำ:** 2026-12-15  
> **สาขา Git:** `DrNeet-DEV`  
> **สถานะ Roblox Studio ล่าสุด (Live Verified):** `[BETA TEST] Raise a Piggy!` (Place ID: `117448148254928` | Universe ID: `10780225925` | Edit Mode | Studio v703)

---

## 1. บทสรุปผู้บริหาร & เป้าหมาย (Executive Summary & Redesign Goals)

### 1.1 ปัญหาที่พบใน UI ปัจจุบัน (Audit Summary)
จากการตรวจสอบโค้ดทั้งหมดใน Repository ควบคู่กับการตรวจเช็ก **Live Roblox Studio** พบว่าปัจจุบัน Happy Pig Farm มี Interface ทั้งหมด **49 รายการ** (แบ่งเป็น 8 หมวดหมู่) ซึ่งพัฒนาสะสมต่อเนื่องจนเกิดปัญหาหลัก 5 ประการ:
1. **มีสไตล์ภาพแข่งกันถึง 5 รูปแบบ (5 Competing Visual Styles):**
   - *Programmatic Cozy Valley* (`Frame` + `UICorner` + `UIStroke` ล้วน): `GameHUD.Modal`, `PiggyCollectionUI`, `PigMarketUI`, `PigCareHUD`, `NewSystemsUI`, `CoopBoothUI`, `FarmLevelUI`
   - *Baked Full-Frame PNG ตายตัว*: `GiftShopUI` (`97821083359670`), `CandyCaneShopUI` (`89469549139499` สีเขียวเข้ม)
   - *Dark Carved Wood + Gold Ribbon*: `AdminConsoleUI`, `AdminAnnouncementUI`
   - *Legacy Pre-built StarterGui / Card*: `StarterGui.PigInformation` (ยังมีร่องรอยสไตล์สมุดเก่า/สีเข้มบางจุด), `VillageDialogue`, `RewardsAndAdminUI`
   - *Seasonal Christmas Red / Ice-Blue*: `ChristmasEventUI`, `HappyPigLoadingScreen`
2. **หน้าต่างส่วนใหญ่ยังใช้กล่องสี่เหลี่ยม Programmatic ของ Roblox:** ทำให้ขาดมิติความประณีตแบบเกมฮิต (เช่น ขอบไม้แกะสลัก, ริบบิ้นพาดหัวหน้าต่าง, ปุ่ม `X` แบบนูน 2.5D, แท็บและปุ่มที่มีความหนา/แสงเงา)
3. **ยังมี Emoji หลงเหลือใน 12 ระบบ (ขัดกับกฎ `GEMINI.md` Rule 3.3):** พบใน `AdminConsoleUI`, `NewSystemsUI`, `CandyCaneShopUI`, `ChristmasEventClient`, `EventBoardDisplay`, `AdminAnnouncementUI`, `GiftShopUI`, `GameHUD`, `OfflineProgressToast`, `RewardsAndAdminUI`, `FarmSignController` และ `PigInspectController`
4. **ระบบ Toast และ Modal แตกกระจาย:** มี Toast แยกกันถึง **6 ระบบ** (`GameHUD`, `PigMarketUI`, `NewSystemsUI`, `GiftToastUI`, `CoopBoothToast`, `MailToast`) ที่ซ้อนทับกันและชน `TimerCard` ได้ รวมถึง `FarmStatsPill` (`Lv.N • X/Y`) กับ `FarmLevelUI` (`Lv.1–50`) ทำให้ผู้เล่นสับสนเรื่องเลเวล
5. **ความเสี่ยงด้าน Mobile UX:** มือถือจอเล็ก (`667×375`) ยังต้องพึ่งการย่อสเกลแบบ `FitScale` / `ReadableScale` เฉพาะจุด ทำให้ตัวอักษรภาษาไทยและปุ่มหลายหน้าเล็กเกินนิ้วกด หรือใกล้พื้นที่ `DynamicThumbstick` / `JumpButton`

### 1.2 เป้าหมายของการปรับโฉม (Redesign Goals)
1. **เปลี่ยนมาใช้ชุด "รูป Interface เปล่า" จากภายนอก (External Blank UI Frame PNG Kit — 9-Slice & Template):**
   - วาด/Export กรอบหน้าต่าง, ริบบิ้นหัวข้อ, ปุ่มปิด `X`, แท็บ, การ์ดความหายาก, ปุ่มกด 2.5D, ถาดพื้นหลัง (Inset Tray), แถบเงิน และแถบโหลด เป็นไฟล์ PNG โปร่งใส **ไร้ตัวอักษร 100%** (`<= 1024×1024 px`)
   - ควบคุมผ่านศูนย์กลาง `ReplicatedStorage.Shared.UITheme` + `UIFactory` เพื่อให้ทุกหน้าจอในเกมใช้กรอบและปุ่มชุดเดียวกัน แก้ Asset ID ที่เดียวเปลี่ยนได้ทั้งเกม
2. **ยุบ 5 สไตล์ให้เหลือ 1 ธีมกลางที่ชัดเจน:** ยึดโครงสร้างและการจัดวางระดับเกมฮิตจากต้นแบบ **Anime Pixel** (ริบบิ้นหัวข้อพาดขอบบน + ปุ่มแดง `X` มุมขวาบน + แท็บทอง/ฟ้า + Split-View 65/35) ผสานเข้ากับธีม **Cozy Valley Crafted Farm RPG** (หรือทางเลือก Dark Midnight หากผู้ใช้เลือก Option B)
3. **Zero Emoji 100% ทุกจุดในเกม:** แทนที่ Emoji ที่เหลือทั้งหมดด้วย Cozy Valley Sticker PNG Icons โดยต่อยอดจากชุดไอคอนที่อัปโหลดไว้แล้วใน `assets/ui/` เพื่อลดงานซ้ำซ้อน
4. **Mobile-First Responsive Engineering:** บังคับใช้ `CoreUISafeInsets`, กันเขตห้ามวาง (`No-Go Zones`) ของ `TouchGui`, ใช้ `ModalSafeBox` กันริบบิ้นและปุ่ม `X` ถูกตัดขอบ, ปรับ `SliceScale` อัตโนมัติตามขนาดจอ และผ่านด่าน QA Emulator **4 อุปกรณ์บังคับ** ทุกหน้าจอ

### 1.3 ผลการตรวจ Live Roblox Studio & ข้อควรระวังเรื่อง Sync
การตรวจ Live Roblox Studio (`[BETA TEST] Raise a Piggy!`, Place `117448148254928`, Universe `10780225925`, Edit Mode) ยืนยันโครงสร้างจริงดังนี้:
- **`StarterGui`** มี ScreenGui สำเร็จรูปเพียง **1 ตัวเท่านั้น** คือ `StarterGui.PigInformation` (`Journal.Pages` -> `Header`, `Body`, `RenameDialog`, `SaleDialog`, `BreedDialog`) — หมายความว่า `VillageDialogue` ไม่ใช่ static `StarterGui` แต่ถูกสร้างแบบ Runtime โดย `Controllers.NPCInteractionController`
- **`ReplicatedFirst`** มี `LoadingScreen`
- **`StarterPlayer.StarterPlayerScripts.UI`** มี LocalScripts ครบ **13 ตัว**: `PigCareHUD`, `PigMarketUI`, `GameHUD`, `RewardsAndAdminUI`, `NewSystemsUI`, `CandyCaneShopUI`, `AdminConsoleUI`, `AdminAnnouncementUI`, `GiftShopUI`, `HudLayoutGuard`, `OfflineProgressToast`, `FarmLevelUI`, `CoopBoothUI`
- **`StarterPlayer.StarterPlayerScripts.Controllers`** มี `PigInspectController`, `NPCInteractionController`, `TutorialController`, `CareAnimationController`, `SleighCoinController` และที่ Root ของ `StarterPlayerScripts` มี `ChristmasEventClient`, `EventBoardDisplay`, `ChristmasFactoryClient`, `ChristmasFarmhouseClient`, `PlazaTransformClient`, `Main`
- **`Workspace` และ `ReplicatedStorage`** ไม่มี static ScreenGui/LayerCollector (BillboardGui/SurfaceGui ในโลกเกมถูกสร้างจากสคริปต์ทั้งหมด)
- **คำเตือนเรื่อง Sync (`Studio-Only`):** มีสคริปต์ UI **6 ตัว** ที่มีอยู่เฉพาะใน Studio (ยังไม่มีใน `src/`): `ReplicatedFirst.LoadingScreen`, `StarterGui.PigInformation` + `PigInspectController`, `NPCInteractionController` (`VillageDialogue`), `TutorialController` (`FarmerBenTutorial`), `UI.RewardsAndAdminUI` และ `PigBreedingAnimationUI` รวมถึง `src/Client/UI/GameHUD.client.lua` (~351 KB) ตามหลัง Studio v703 (~410 KB) — **ต้องดึงโค้ดล่าสุดจาก Studio มา Sync ลง `src/` ก่อนเริ่มลงมือแก้จริงใน Phase 1**

---

## 2. ผลการศึกษาต้นแบบ (Reference & Hit-Game Benchmark)

### 2.1 เจาะลึกต้นแบบ **Anime Pixel** ของผู้ใช้ (`media_1797353629470_cadfacc3.jpg`)

#### โครงสร้างความลึก 3 ชั้น (3-Layer Elevation)
1. **Layer 0 (Modal Dimmer):** พื้นมืดโปร่งแสงทับโลก 3D เต็มจอ ให้ความรู้สึกโฟกัสที่หน้าต่าง แต่ยังพอมองเห็นแถบเงินด้านบนเป็นบริบท
2. **Layer 1 (Outer Bezel + Overhanging Anchors):**
   - กรอบนอกเส้นตัดสีเข้มหนา + ขอบในสีทองมีหมุดมุม
   - **ริบบิ้นหัวข้อพาดเลยขอบบน ("ฮีโร่"):** ยื่นพ้นกรอบบนอย่างสมมาตร มีปีกริบบิ้นพับ 2 ข้าง ช่วยประกาศชื่อหน้าต่างชัดเจนโดยไม่กินพื้นที่แนวตั้งด้านใน
   - **ปุ่มปิดสีแดงทรงหนา (`X`):** วางคร่อมมุมขวาบนเลยขอบกรอบเล็กน้อย เห็นชัดทันทีและกดง่าย
3. **Layer 2 (Navigation Strip + Inset Trays):**
   - **แถบ 4 แท็บด้านบน:** กว้างเท่ากัน แท็บที่เลือกเป็น **สีทองสว่าง (Active)** แท็บอื่นเป็น **สีฟ้า (Inactive)** มีขอบล่าง 3D และจุดแจ้งเตือนสีแดง (`Notification Pip`) มุมขวาบน
   - **ถาดพื้นยุบ (Inset Sub-Trays):** พื้นที่ทีมที่สวมใส่, ช่องค้นหา, และแถวค่าพลัง จะมีสีเข้มกว่าพื้นหลังหลักเล็กน้อย แบ่งโซนได้สะอาดโดยไม่ต้องขีดเส้นรกตา
4. **Layer 3 (Interactive Cards & Tactile CTAs):** การ์ดตัวละครกรอบสีตามความหายาก, ปุ่มนูน 3D สีสด (ฟ้า = ปุ่มรอง, ทอง = อัปเกรด/ปุ่มหลัก, เทา = ปิดใช้งาน), ป้ายเลเวล/ดาว/เครื่องหมายติ๊กถูกเขียวเมื่อใช้งานอยู่

#### กฎการจัดวาง 65% Master / 35% Detail Split-View
- **ฝั่งซ้าย Master Column (~65%):** ด้านบนเป็นถาดทีม 4 ช่อง + ปุ่ม Preset `1 2 3 4` + พลังรวม -> ตรงกลางเป็นแถบ Search + 3 ปุ่มกรองสีฟ้า (`ธาตุ`, `ประเภท`, `เรียง`) -> ด้านล่างเป็นตารางการ์ดเลื่อนได้พร้อมกรอบความหายาก + ป้ายสถานะ
- **ฝั่งขวา Detail Inspector (~35%):** กรอบย่อยเฉพาะตัว แสดงชื่อ+ธาตุ -> ภาพ Portrait สี่เหลี่ยม (ซ้าย) คู่กับ `Lv. X/Y` + แถวค่าพลัง 3 บรรทัดมีไอคอนนำหน้า (ขวา) -> แถวดาว -> ปุ่มคู่ 50/50 (`สวมใส่` สีฟ้า + `อัปเกรด` สีทอง) -> บล็อกสกิลติดตัว -> โซนพัฒนา/ตื่นรู้พร้อมหลอดความคืบหน้า 2 หลอดและปุ่มคู่ด้านล่าง

#### สิ่งที่จะนำมาใช้ 100% เทียบกับสิ่งที่ต้องปรับให้เข้ากับ Happy Pig Farm & มือถือ

| องค์ประกอบ | นำมาใช้ 100% (Adopt As-Is) | ปรับให้เข้ากับ Happy Pig Farm & มือถือ (Adapt) |
|---|---|---|
| **โครงสร้างกรอบ & Silhouette** | ริบบิ้นพาดขอบบน, ปุ่มแดง `X` มุมขวาบน, แท็บทอง/ฟ้ามีจุดแดง, Split-View 65/35 | คง Silhouette นี้ 100% เป็นโครงสร้างหลักของเกมเพื่อจบปัญหา 5 สไตล์ที่ขัดกัน |
| **โทนสีและอารมณ์ภาพ** | การแยก 3 ชั้นด้วยความต่างคอนทราสต์ (กรอบนอก -> พื้นหลัก -> ถาดยุบ -> การ์ด/ปุ่มสด) | ปรับจากสีกรมท่าเข้มของเกมต่อสู้ (`#2B245A`) เป็น **Cozy Valley ไม้โอ๊ค-ครีม-น้ำผึ้ง** ให้กลมกลืนกับฟาร์มหมู 3D แสงแดดอบอุ่น *(และเตรียม Option B โหมดเข้มแบบ Anime Pixel ไว้ให้เลือกด้วย)* |
| **ความหนาแน่นของการ์ด** | กรอบสีความหายาก, กรอบเขียวติ๊กถูกเมื่ออยู่ในฟาร์ม, จุดแดงแจ้งเตือนอัปเกรด | ลดจาก 8 คอลัมน์ที่เล็กเกินไป เหลือ **4–5 คอลัมน์บน PC / 3–4 คอลัมน์บนมือถือ** (`>= 76×92px`) เพื่อให้ภาพหมู 3D อ่านชัดและนิ้วกดไม่พลาด |
| **วิธีการควบคุม (Interaction)** | แตะการ์ดแล้วแสดงรายละเอียดขวา + ปุ่มสวมใส่/อัปเกรดทันที | ยึด **Tap-First (แตะเลือก -> แตะปุ่ม/ช่อง)** เป็นหลักเพื่อความลื่นบนมือถือ ส่วนลากวาง (Drag-and-Drop) เป็นตัวเสริมบน PC เท่านั้น |
| **ความคมชัดภาษาไทย** | ป้ายข้อมูลคอนทราสต์สูง มีไอคอนนำหน้าและตัวเลขชิดขวา | ตั้งพื้นขนาดฟอนต์ไทยบนมือถือ `>= 12–14px`, ไม่ใช้ฟอนต์พิกเซลแตก, เผื่อ Padding บน-ล่าง `>= 20%` กันวรรณยุกต์/สระซ้อน (`ซื้อ`, `น้ำ`, `ฟื้นฟู`, `อัพเกรด`) โดนตัด |

### 2.2 ตารางเปรียบเทียบเกมฮิตระดับโลก (Hit-Game Benchmark Matrix)

| เกมต้นแบบ | รูปแบบ UI ที่ดึงมาประยุกต์ใช้ | หน้าจอของ Happy Pig Farm ที่นำไปใช้ |
|---|---|---|
| **Anime Pixel / MapleStory** | ริบบิ้นพาดบน + ปุ่มแดง `X` + แท็บทอง/ฟ้า + Split-View 65/35 (ถาดหมูใช้งาน + ตารางกรองความหายาก + Inspector ขวาพร้อมปุ่มคู่และแถบความคืบหน้า) | `CORE-01` (My Pigs), `CORE-02` (Pig Inspector), `CORE-04` (Bag/Inventory), `PROG-01` (Piggy Collection) |
| **Hay Day** | กรอบไม้แกะสลักอบอุ่นกับกระดาษพาร์ชเมนต์, แถบเงินมุมบนไม่เกะกะ, แถบความจุคอกหมู (`45/50` + ปุ่ม `+`), อารมณ์แผงตลาดฟาร์มจริง | `HUD-01` (Main HUD), `CORE-05` (Feeding Trough), `CORE-06` (Farm Upgrade & Factory), `SOC-01` (Co-op Booth) |
| **Pet Simulator 99** | แถบไอคอนด้านข้างพับเก็บได้พร้อมจุดแดงแจ้งเตือนเด้งดึ๋ง, แสงเรืองความหายากแบบเงา, ป๊อปอัปเปิดกล่อง/สุ่มหมูที่สะใจ | `HUD-01` / `HUD-03` / `HUD-04` (HUD Docks), `SHOP-05` (Mystery Pig Gacha), `PROG-05` (Daily Login), `PROG-06` (Mail/Codes) |
| **Brawl Stars** | แบนเนอร์สินค้าประจำวันพร้อมตัวนับถอยหลัง, ปุ่มราคาแยกสีสกุลเงินชัดเจน (เขียว = เหรียญ, ทอง = Robux/พิเศษ, ป้ายฟรี), ริบบิ้น `Best Value / Hot`, แอนิเมชันกดปุ่มเด้งหนึบ | `SHOP-01` (Pig & Supply Market), `SHOP-02` (Robux Shop), `SHOP-03` (Gift Shop), `SHOP-04` (Candy Cane Shop) |
| **Stardew Valley** | เลย์เอาต์ผสม/คราฟต์ `พ่อหมู A + แม่หมู B -> โอกาสลูกหมู %`, รายการวัตถุดิบพร้อมติ๊กเขียว (ครบ) / ตัวแดง (ขาด), แถบเวลารอคราฟต์/แปรรูป | `CORE-02` (`BreedDialog`), `CORE-06` (Factory), `CORE-07` (Crafting Table), `SOC-01` (Co-op Guest Breed) |
| **Animal Crossing (Critterpedia)** | สมุดสะสมแบบมีรูปตัวที่ค้นพบเทียบเงาดำ `?` สำหรับตัวที่ยังไม่เจอ, แถบ % ความคืบหน้าแต่ละระดับ, ตราประทับสะสมครบ, การ์ดรายละเอียดด้านขวา | `PROG-01` (Piggy Collection Book), `PROG-04` (Farm Level & Milestones) |
| **Adopt Me!** | ฟองสถานะ/ความต้องการหมูแบบกะทัดรัดไม่บังกลางจอ 3D, หน้าต่างยืนยันส่งของขวัญ/แลกเปลี่ยนแบบ 2 คอลัมน์อ่านง่าย | `HUD-05` (Visit Bar), `WLD-01` (Overhead Needs), `SHOP-03` (Gift Modal), `SOC-02` (Social/Visits), Confirm Dialogs |

---

## 3. ธีมกลางที่เสนอ & ภาพตัวอย่าง Concept (Proposed Unified Theme & Concept Previews)

### 3.1 ภาพตัวอย่าง Concept ทั้ง 3 ชิ้น (Generated Visual Previews)

> **ข้อค้นพบสำคัญด้าน Pipeline (SVG-to-PNG Asset Bonus):**  
> ภาพ Concept ทั้ง 3 ชิ้นด้านล่างไม่ได้ถูกสร้างแบบสุ่มที่นำกรอบไปตัดใช้งานไม่ได้ แต่ถูกสร้างจาก **Cozy Valley Vector SVG Component Library** ที่ `concept-artist` ออกแบบให้ทุกชิ้นมีพิกัดและเส้นขอบตรงกัน 100% (สอดคล้องกับ `GEMINI.md` Rule 3 และสไตล์ไม้แกะสลักจมูกหมูของ `T_UI_FarmShop_Pigs.png`) คอมโพสิตร่วมกับเรนเดอร์หมู 3D จริง (`assets/pigs/*/renders/*_Hero_34.png`) และไอคอนสติกเกอร์จริง **ดังนั้นทันทีที่ผู้ใช้ยืนยันธีม เราสามารถ Export ชิ้นส่วน Vector เหล่านี้เป็นไฟล์ 9-Slice PNG โปร่งใส (`<= 1024px`) สำหรับอัปโหลดขึ้น Roblox ได้ทันทีโดยรูปทรงตรงปก 100%!**

#### 1) ชุดชิ้นส่วนกรอบ Interface เปล่า ไร้ตัวอักษร (Blank UI Frame Kit Sheet)
![Blank Cozy Valley UI Frame Kit](../assets/ui/redesign_concepts/01_blank_ui_frame_kit.png)
- แสดงชุดกรอบเปล่าที่จะ Export จริง (ไม่มีตัวอักษร/ตัวเลขฝังอยู่ มีเพียงสัญลักษณ์ `X` สีขาวบนปุ่มปิดสีแดง): กรอบหน้าต่างใหญ่ (`modal_frame_main`), กรอบกลาง/ไดอะล็อก (`modal_frame_narrow` / `dialog`), แท็บสีทอง (Active) / ฟ้ามีจุดแดง / ครีม (Inactive), การ์ด 4 ระดับความหายาก (Common Wood, Rare Sky-Blue, Epic Violet, Legendary Gold), ปุ่มนูน 2.5D 4 สี (Green, Gold, Blue, Red), แถบเงิน HUD, กรอบปุ่ม Dock วงกลม, หลอด Progress Bar และถาด Parchment แบบยุบ

#### 2) ตัวอย่างหน้าจอ Pig Roster Split-View (โครงสร้าง Anime Pixel × ธีม Cozy Valley)
![Pig Roster Split-View Concept](../assets/ui/redesign_concepts/02_concept_pig_roster_splitview.png)
- พิสูจน์การยกโครงสร้าง Anime Pixel มาใส่ธีม Cozy Valley: ริบบิ้น `PIG ROSTER` พาดขอบบน + ปุ่มแดง `X` มุมขวาบน + 4 แท็บด้านบนพร้อมจุดแดง + ซ้าย 65% (ถาดคอกใช้งาน 4 ช่อง + Preset `1–4` + ช่องค้นหา/ตัวกรอง + ตารางหมู 3D 18 สายพันธุ์จริง) + ขวา 35% (Inspector `GOLDEN SUN PIG` พร้อมแถวค่าพลังไอคอนสติกเกอร์, ดาว 5 ดวง, ปุ่มคู่ `Equip`/`Upgrade`, สกิล Passive และหลอด Evolution) **ไม่มี Emoji แม้แต่ตัวเดียว**

#### 3) ตัวอย่างหน้าจอ HUD ในเกม + หน้าต่างร้านค้า Pig Market (พิสูจน์ความเป็นหนึ่งเดียวข้ามหน้าจอ)
![Unified HUD and Pig Market Concept](../assets/ui/redesign_concepts/03_concept_hud_and_shop_modal.png)
- พิสูจน์ว่าทั้ง **In-Game HUD** (แถบเลเวลฟาร์มบนซ้าย, แถบเหรียญ/เพชรบนกลาง, Dock ซ้ายพร้อมจุดแจ้งเตือน, Daily Quests ขวา) และ **Shop Modal (`PIG MARKET`)** (การ์ดหมู 4 ระดับความหายาก + แถบ Daily Deal ด้านล่าง) ใช้ชิ้นส่วนจาก Blank UI Frame Kit ชุดเดียวกัน ทำให้เกมทั้งระบบดูเป็นเกมเดียวกันทันที
- **หมายเหตุสำคัญด้าน Mobile Responsive:** ปุ่ม Dock ล่างซ้าย (`Farm / Bag`) ที่เห็นในภาพตัวอย่างแบบ **Desktop** นี้ **จะถูกย้ายขึ้นด้านบน/พับเข้า Drawer โดยอัตโนมัติบนอุปกรณ์มือถือ (`TouchEnabled == true`)** เพื่อเปิดพื้นที่ล่างซ้าย 100% ให้ `DynamicThumbstick` ของ Roblox (รายละเอียดใน Section 5)

---

### 3.2 ตัวเลือกธีมสำหรับผู้ใช้ยืนยัน (Option A vs Option B)

#### Option A (แนะนำ — Primary Recommendation): **"Cozy Valley Crafted Farm RPG"**
ต่อยอดจากธีม Cozy Valley ใน `GEMINI.md` Rule 3 ให้คมชัด มีมิติ และกลมกลืนกับโลกฟาร์มหมู 3D แสงแดดสดใส + เข้ากับชุดไอคอนสติกเกอร์ขอบครีมที่มีอยู่แล้วกว่า 170+ ชิ้น

| Token | การใช้งาน | Hex | Roblox `Color3.fromRGB(...)` |
|---|---|---|---|
| **Ink Outline** | เส้นขอบกรอบไม้, ปุ่ม, ไอคอนสติกเกอร์ | `#3A1E0C` | `RGB(58, 30, 12)` |
| **Outer Wood Bezel** | ขอบไม้โอ๊คแกะสลัก (Gradient บน -> ล่าง) | `#9C5626` -> `#7A3E18` | `RGB(156, 86, 38)` -> `RGB(122, 62, 24)` |
| **Inner Gold Trim** | เส้นคิ้วทองในกรอบหลัก & หมุดมุม | `#F4C144` | `RGB(244, 193, 68)` |
| **Modal Canvas (Layer 1)** | พื้นหลังหลักภายในหน้าต่าง | `#FFF6E0` -> `#F6E6C6` | `RGB(255, 246, 224)` -> `RGB(246, 230, 198)` |
| **Inset Tray (Layer 2)** | ถาดยุบ (ช่องสวมใส่, Inspector, แถวค่าพลัง) | `#E8D1A7` (Stroke `#B8844E`) | `RGB(232, 209, 167)` / `RGB(184, 132, 78)` |
| **Card Interior (Layer 3)** | พื้นภายในการ์ดหมู/ไอเทม | `#FFFDF7` | `RGB(255, 253, 247)` |
| **Header Ribbon & Active Tab** | ริบบิ้นหัวข้อ & แท็บที่เลือก | `#F8BA3A` -> `#E28520` | `RGB(248, 186, 58)` -> `RGB(226, 133, 32)` |
| **Inactive Tab & Secondary CTA** | แท็บไม่ได้เลือก / ปุ่มสวมใส่ / ตัวกรอง | `#52AEE8` -> `#2E83C9` | `RGB(82, 174, 232)` -> `RGB(46, 131, 201)` |
| **Confirm / Buy / Equipped CTA** | ปุ่มซื้อ / ยืนยัน / รับรางวัล / ติ๊กสวมใส่ | `#5AC447` -> `#369629` | `RGB(90, 196, 71)` -> `RGB(54, 150, 41)` |
| **Close / Cancel / Notif Pip** | ปุ่มปิด `X` / ขาย / ยกเลิก / จุดแดงแจ้งเตือน | `#EB4D55` -> `#C42B35` | `RGB(235, 77, 85)` -> `RGB(196, 43, 53)` |
| **Disabled CTA** | ปุ่มล็อก / ยังกดไม่ได้ (ห้ามใช้สีดำด้าน) | `#B6A693` -> `#91816E` | `RGB(182, 166, 147)` -> `RGB(145, 129, 110)` |
| **Typography Primary / Secondary** | ตัวอักษรหลัก / รอง บนพื้นครีม | `#482610` / `#845630` | `RGB(72, 38, 16)` / `RGB(132, 86, 48)` |
| **Typography on Colored CTA** | ตัวอักษรบนริบบิ้น & ปุ่มสี (Stroke `#3A1E0C` 2px) | `#FFFDF5` | `RGB(255, 253, 245)` |

**Rarity Border Tokens (ใช้เหมือนกันทั้ง Option A และ Option B):**
- **Common:** Warm Oak `#B8844E` | **Uncommon:** Leaf Green `#4BB843` | **Rare:** Sky Sapphire `#3B9EE8`
- **Epic:** Royal Berry Violet `#9B51E0` | **Legendary:** Radiant Honey Gold `#F6B92B` | **Mythic / Limited / Secret:** Prismatic Rose-Gold `#F25CA2` -> `#FFB84D`

#### Option B (ทางเลือก — Alternative): **"Cozy Midnight / Pixel Fantasy"**
สำหรับกรณีที่ผู้ใช้ต้องการโทนเข้มใกล้เคียงภาพ **Anime Pixel** ต้นฉบับมากที่สุด (ต้องแก้ไขกฎห้ามพื้นเข้มใน `GEMINI.md` Rule 3.2 หากเลือกตัวเลือกนี้):
- **Outer Ink & Trim:** Deep Navy Ink `#141028` (`RGB(20, 16, 40)`) + Pixel Gold `#EAB83A` (`RGB(234, 184, 58)`)
- **Modal Canvas (Layer 1):** Twilight Indigo `#2C245B` (`RGB(44, 36, 91)`)
- **Inset Trays (Layer 2):** Deep Midnight `#1E1842` (`RGB(30, 24, 66)`)
- **Typography:** Crisp Cream `#FFFDF5` (หลัก) / Soft Lavender `#C4BCE8` (รอง)
- **Tabs & CTAs:** ใช้สีทอง (Active), ฟ้า (Inactive/Secondary), เขียว (Confirm), แดง (`X`) แบบเดียวกับ Option A เพื่อคงความสดใสและทำให้โมเดลหมู 3D สีพาสเทลเด่นเด้งขึ้นมาจากพื้นหลัง
- **ข้อสังเกต:** แนะนำ **Option A** เป็นหลัก เพราะเข้ากับโลกฟาร์มสว่างสดใสและชุดไอคอนสติกเกอร์ขอบครีมเดิมที่สร้างไว้แล้วกว่า 170+ ชิ้นได้ทันทีโดยไม่ต้องวาดไอคอนใหม่

---

## 4. ชุดรูป Interface เปล่าที่จะ Gen ออกมาใช้จริง (External Blank UI Asset Kit Inventory)

### 4.1 กฎเทคนิคการสร้าง Blank PNG สำหรับ Roblox (Mandatory Technical Spec)
1. **เพดานขนาด `<= 1024×1024 px` เท่านั้น:** Roblox จะย่อภาพที่เกิน `1024px` โดยอัตโนมัติซึ่งทำให้พิกัด `SliceCenter` เพี้ยนและขอบเบลอ ทุกชิ้นต้อง Export ที่ `1024`, `512`, `256`, `128`, `64` เท่านั้น
2. **แยก `ScaleType.Slice` (9-Slice) กับ `ScaleType.Fit`:**
   - ชิ้นส่วนยืดขนาดได้ (กรอบหน้าต่าง, ถาด, แท็บ, ปุ่ม, แถบค้นหา, หลอดโหลด, แถบเงิน) ใช้ `ScaleType = Enum.ScaleType.Slice` โดย**ห้ามมีลวดลาย/ไอคอน/Gradient แนวทแยงในช่องตรงกลาง `SliceCenter`**
   - ชิ้นส่วนสัดส่วนคงที่ (ปุ่มปิด `X`, กรอบ Dock วงกลม, จุดแจ้งเตือน, ไอคอนสติกเกอร์) ใช้ `ScaleType = Enum.ScaleType.Fit` + `UIAspectRatioConstraint (1:1)`
3. **เผื่อขอบโปร่งใส `8–16px` รอบเงาตกกระทบ:** เพื่อไม่ให้ Drop Shadow ขาดแหว่ง และวางพิกัด `SliceCenter` ลึกเข้ามาจากขอบโค้งอย่างน้อย `2px` กันสีซึมจาก Mipmap
4. **Pre-Colored vs White-Base Tinting:**
   - กรอบไม้หลัก, ริบบิ้นทอง, ปุ่มแดง `X`, ปุ่ม CTA หลัก 5 สี -> Export แบบ **Pre-Colored** เพื่อให้ลายไม้และแสงเงา 2.5D สวยคมที่สุด
   - แถบสีหลอดโหลด (`progress_bar_fill_white.png`) และปุ่มสีพิเศษเฉพาะเทศกาล (`btn_action_white.png`) -> Export แบบ **White-Base** เพื่อย้อมสีด้วย `ImageColor3` ได้ไม่จำกัดโดยไม่เปลือง Asset
5. **Thai FontFace Strategy:**
   - ห้ามใช้ `Gotham` (ถูกปลดแล้ว) และเลี่ยง `FredokaOne` สำหรับข้อความไทย (ไม่มี Glyph ไทยแท้ ทำให้ Fallback เพี้ยน)
   - ใช้ **`FontFace` ที่รองรับภาษาไทยครบ** (Creator Store **Noto Sans Thai** หรือ **Prompt / Sarabun** หรือ `BuilderSans` ที่ทดสอบแล้วว่าวรรณยุกต์ไม่ขาด) + เผื่อ Padding บน-ล่าง `>= 20%` ในทุกป้ายข้อความไทย และห้ามใส่ `UIStroke` บนข้อความขนาดเล็ก (`< 16px`)

### 4.2 ตาราง Inventory ชิ้นส่วน Blank UI PNG ทั้งหมด (27 Core Assets + 3 Optional Variants)
> ทุกชิ้นบันทึกไว้ที่ `assets/ui/kit/` พร้อมสคริปต์ตัวสร้าง/Export ใน `tools/export_ui_kit.py` และ **ไม่มีตัวอักษร/ตัวเลขฝังอยู่เลย**

| # | Asset Key (`assets/ui/kit/...`) | ขนาด (px) | `ScaleType` | `SliceCenter` (`X0, Y0, X1, Y1`) | `SliceScale` (PC / Tab / Phone) | หน้าที่การใช้งาน |
|---|---|---|---|---|---|---|
| 1 | `modal_frame_main.png` | `512×512` | `Slice` | `Rect.new(72, 72, 440, 440)` | `0.95 / 0.75 / 0.58` | กรอบหน้าต่างหลัก (Split-View / Shop / Collection / Admin) ไม้แกะสลัก+คิ้วทอง+ครีม |
| 2 | `modal_frame_narrow.png` | `512×512` | `Slice` | `Rect.new(64, 64, 448, 448)` | `0.90 / 0.75 / 0.58` | กรอบหน้าต่างขนาดกลาง (Farm Level, Settings, Login, Orders, Gacha) ขอบบางกว่าเล็กน้อย |
| 3 | `modal_frame_dialog.png` | `256×256` | `Slice` | `Rect.new(48, 48, 208, 208)` | `0.90 / 0.75 / 0.60` | กรอบป๊อปอัป/ยืนยันขนาดเล็ก (`RenameDialog`, `SaleDialog`, `BreedDialog`, `RerollDialog`, Reboot Confirm) |
| 4 | `header_ribbon_gold.png` | `512×128` | `Slice` | `Rect.new(96, 32, 416, 96)` | `0.95 / 0.80 / 0.62` | ริบบิ้นหัวข้อสีทองพาดเลยขอบบนพร้อมปีกพับ 2 ข้าง (3-Slice ยืดแนวนอน) |
| 5 | `header_ribbon_banner_sm.png` | `256×96` | `Slice` | `Rect.new(56, 24, 200, 72)` | `0.90 / 0.75 / 0.60` | ป้ายหัวข้อย่อยภายในหน้าต่าง (เช่น Featured Deal, ชื่อหมูใน Inspector, ป้ายโซน) |
| 6 | `btn_close_red.png` | `128×128` | `Fit` | N/A (`1:1`) | N/A | ปุ่มปิดสีแดงนูนมุมขวาบนพร้อม `X` สีครีมขอบน้ำตาลเข้ม |
| 7 | `tab_active_gold.png` | `256×96` | `Slice` | `Rect.new(32, 24, 224, 72)` | `0.90 / 0.75 / 0.60` | แท็บที่กำลังเลือก (สีทองน้ำผึ้งเงา + ขอบล่างนูน 3D) |
| 8 | `tab_inactive_blue.png` | `256×96` | `Slice` | `Rect.new(32, 24, 224, 72)` | `0.90 / 0.75 / 0.60` | แท็บที่ไม่ได้เลือก (สีฟ้าสดสไตล์ Anime Pixel หรือสลับเป็นโทนครีมได้สำหรับแท็บย่อย) |
| 9 | `tray_inset_parchment.png` | `256×256` | `Slice` | `Rect.new(36, 36, 220, 220)` | `0.90 / 0.75 / 0.60` | ถาดพื้นยุบสีพาร์ชเมนต์มีเงาด้านบน ใช้ครอบทีม 4 ช่อง, Inspector ขวา, ตารางการ์ด, แถวค่าพลัง |
| 10 | `slot_empty_dashed.png` | `256×256` | `Slice` | `Rect.new(36, 36, 220, 220)` | `0.90 / 0.75 / 0.60` | ช่องว่างแบบเส้นประ/มุมยึด สำหรับช่องคอกว่าง, ช่องพ่อแม่พันธุ์, ช่องคราฟต์ |
| 11 | `card_frame_common.png` | `256×320` | `Slice` | `Rect.new(36, 36, 220, 284)` | `0.85 / 0.75 / 0.60` | กรอบการ์ดระดับ Common (ไม้โอ๊ค/ครีม) |
| 12 | `card_frame_rare.png` | `256×320` | `Slice` | `Rect.new(36, 36, 220, 284)` | `0.85 / 0.75 / 0.60` | กรอบการ์ดระดับ Rare (ฟ้าแซฟไฟร์เงาพร้อมหมุดมุม) |
| 13 | `card_frame_epic.png` | `256×320` | `Slice` | `Rect.new(36, 36, 220, 284)` | `0.85 / 0.75 / 0.60` | กรอบการ์ดระดับ Epic (ม่วงเบอร์รีนูนพร้อมประดับดาวมุม) |
| 14 | `card_frame_legendary.png` | `256×320` | `Slice` | `Rect.new(36, 36, 220, 284)` | `0.85 / 0.75 / 0.60` | กรอบการ์ดระดับ Legendary / Mythic (ทองอร่ามลายประดับมุม + ใส่ `UIGradient` แสงวิบวับได้) |
| 15 | `card_frame_equipped_overlay.png` | `256×320` | `Slice` | `Rect.new(36, 36, 220, 284)` | `0.85 / 0.75 / 0.60` | กรอบเรืองแสงสีเขียวโปร่งตรงกลาง สำหรับวางซ้อนบนการ์ดหมูที่เลือก/อยู่ในฟาร์ม |
| 16 | `btn_action_green.png` | `256×96` | `Slice` | `Rect.new(36, 24, 220, 72)` | `0.90 / 0.75 / 0.60` | ปุ่ม CTA หลักสีเขียว (ซื้อ, ยืนยัน, รับรางวัล, เก็บเกี่ยว, ให้อาหาร) |
| 17 | `btn_action_gold.png` | `256×96` | `Slice` | `Rect.new(36, 24, 220, 72)` | `0.90 / 0.75 / 0.60` | ปุ่ม CTA พิเศษสีทอง (อัปเกรด, ผสมพันธุ์, Robux/Premium, สุ่มกาชา) |
| 18 | `btn_action_blue.png` | `256×96` | `Slice` | `Rect.new(36, 24, 220, 72)` | `0.90 / 0.75 / 0.60` | ปุ่ม CTA รองสีฟ้า (สวมใส่, ดูข้อมูล, ตัวกรอง/เรียงลำดับ, ไปหา, เพื่อน) |
| 19 | `btn_action_red.png` | `256×96` | `Slice` | `Rect.new(36, 24, 220, 72)` | `0.90 / 0.75 / 0.60` | ปุ่มอันตราย/ยกเลิกสีแดง (ขายหมู, ลบจดหมาย, ยกเลิก, ปิดซุ้ม, รีบูต) |
| 20 | `btn_action_disabled.png` | `256×96` | `Slice` | `Rect.new(36, 24, 220, 72)` | `0.90 / 0.75 / 0.60` | ปุ่มสถานะปิดใช้งานสีหินอุ่น (Warm Stone) |
| 21 | `hud_currency_pill.png` | `256×96` | `Slice` | `Rect.new(48, 24, 208, 72)` | `0.85 / 0.75 / 0.60` | แคปซูล HUD ขอบไม้พื้นครีม สำหรับ Coins, Candy Cane, ความจุคอก, Farm Level |
| 22 | `hud_dock_btn_frame.png` | `160×160` | `Fit` | N/A (`1:1`) | N/A | กรอบปุ่ม HUD ทรงเหรียญ/สี่เหลี่ยมมนขอบไม้ วางไอคอนสติกเกอร์ไว้ตรงกลาง |
| 23 | `input_search_bar.png` | `256×64` | `Slice` | `Rect.new(24, 16, 232, 48)` | `0.90 / 0.75 / 0.60` | ช่องพิมพ์ข้อความแบบยุบ (ค้นหาหมู, ตั้งชื่อหมู, ใส่โค้ด, ค้นหาชื่อเพื่อน, กรอกค่าธรรมเนียม) |
| 24 | `progress_bar_track.png` | `256×48` | `Slice` | `Rect.new(24, 14, 232, 34)` | `0.90 / 0.75 / 0.60` | รางหลอดความคืบหน้าแบบยุบขอบไม้ (EXP, อาหาร/น้ำ, การเติบโต, บอส, เควส, โหลดเกม) |
| 25 | `progress_bar_fill_white.png` | `256×48` | `Slice` | `Rect.new(24, 14, 232, 34)` | `0.90 / 0.75 / 0.60` | แถบเติมหลอดฐานสีขาว (ย้อมสีด้วย `ImageColor3`: เขียว EXP, ฟ้า น้ำ, ทอง เควส, ชมพู ความสุข, แดง บอส) |
| 26 | `toast_banner.png` | `512×96` | `Slice` | `Rect.new(48, 24, 464, 72)` | `0.90 / 0.75 / 0.60` | แบนเนอร์แจ้งเตือนมาตรฐานสำหรับ `ToastSystem`, `OfflineProgressToast`, `AdminAnnouncementUI`, `TutorialBanner` |
| 27 | `badge_notif_pip.png` | `64×64` | `Fit` | N/A (`1:1`) | N/A | จุดแจ้งเตือนสีแดงขอบครีม ติดมุมขวาบนของแท็บและปุ่ม HUD |
| *Opt 1–3* | `card_frame_uncommon.png`, `card_frame_mythic.png`, `btn_action_white.png` | `256×320` / `256×96` | `Slice` | เดียวกับข้อ 11 / 16 | เดียวกับข้อ 11 / 16 | กรอบ Uncommon (เขียว), Mythic/Secret (Rose-Gold รุ้ง) และปุ่มฐานขาวสำหรับย้อมสีพิเศษตามเทศกาล (เช่น ปุ่มคริสต์มาส/ซัมเมอร์) |

### 4.3 ศูนย์กลางโค้ด `UITheme`, `UIFactory` และ `ResponsiveLayout`
ทุกหน้าจอทั้ง 49 รายการจะเรียกใช้ ModuleScript กลางชุดเดียวใน `ReplicatedStorage.Shared.UI/`:
- **`UITheme.lua`:** เก็บตาราง `Assets` (Asset ID ของทั้ง 27+ Blank PNGs + สติกเกอร์ไอคอนกลาง), `Colors` (Option A หรือ B), `Fonts` (Thai `FontFace`), `RarityStyles`, และค่า `SliceCenter` / `SliceScale` ต่อ Device Tier
- **`UIFactory.lua`:** ฟังก์ชันสร้างคอมโพเนนต์สำเร็จรูปที่ตั้งค่า 9-Slice, `UIPadding`, Hover/Press Tween (`Scale 1.04` / `0.95` + ยุบลง `2px` + เสียงคลิกไม้), และ `Zero-Clip ModalSafeBox` อัตโนมัติ เช่น `CreateModal()`, `CreateTabStrip()`, `CreateButton()`, `CreatePigCard()`, `CreateInsetTray()`, `CreateProgressBar()`, `CreateSearchInput()`, `CreateHudPill()`
- **`ResponsiveLayout.lua`:** ตรวจจับ `ViewportSize` + `TouchEnabled`, คำนวณ Tier (`PhoneCompact`, `PhoneWide`, `Tablet`, `Desktop`, `PortraitFallback`), อัปเดต `UIScale` และ `SliceScale` แบบ Real-time และคืนค่าพารามิเตอร์จัดวาง (เช่น จำนวนคอลัมน์, โหมด Split-View vs Drawer)

### 4.4 ทรัพย์สินเดิมใน `assets/ui/` ที่นำกลับมาใช้ได้ทันที (ไม่สร้างซ้ำ) & รายการไอคอนแทน Emoji
- **ชุดสติกเกอร์ไอคอน Cozy Valley ที่อัปโหลดแล้ว & ใช้ต่อได้ทันที (~172+ ชิ้น):**
  - `assets/ui/icons/` (93 ชิ้น — `GameIcons` module: ไอคอนนำทาง HUD, ยา, เหรียญ, `icon_vip_overhead` `118836294020809`, `PigMascot` `72375409549900`, หีบ Milestone 4 ใบ, แม่กุญแจ `114885705637208`)
  - `assets/ui/rarity_badges/` (16 ชิ้น: 8 Rarity Badges + 8 Medallion Tab Icons)
  - `assets/ui/coop_booth/` (20 ชิ้น + `asset_ids.json`: ใช้ซ้ำได้ทันทีสำหรับ `Male`, `Female`, `Check`, `Lock`, `Warning`, `Coin`, `Heart`, `Star`, `Refresh`)
  - `assets/ui/farm_level/` (14 ชิ้น), `assets/ui/admin_console/icons/` (19 ชิ้น), `assets/ui/food_icons/` (10 ชิ้น `I016`–`I025`), `assets/ui/shop/` (`T_BreedToUnlock_Diagram` `103736501608348` และภาพการ์ด Robux), `assets/ui/biomes/` (4 แบนเนอร์ผจญภัย), `farm_levels/` & `factory_levels/` (Lv.1–5), `loading/` (ภาพพื้นหลังโหลดเกม), `gift_icon_*` (7 ชิ้น), `showcase_glass_front_overlay.png` (`120413881543015`)
- **ชุดทดลองเก่าที่จะถูกแทนที่อย่างเป็นระบบ:** `assets/ui/bases/` (20 ปุ่มเก่า), `assets/ui/capsules/` (4 แคปซูลเก่า), `assets/ui/modals/modal_frame_cream.png`, `gift_friend_bg.png` (`97821083359670`), `candy_cane_exchange_bg.png` (`89469549139499`) -> แทนที่ด้วย Blank UI Kit 27 ชิ้นใหม่ที่คมและ 9-Slice ได้ทุกรูปทรง
- **รายการ Emoji ที่ต้องกำจัด 100% (12 สคริปต์):**
  - *ใช้ไอคอนเดิมใน `coop_booth/` & `icons/` & `admin_console/icons/` ได้ทันที:* `♂ ♀` (ใช้ `Male`/`Female`), `✓` (ใช้ `Check`), `🔒` (ใช้ `Lock`), `⚠` (ใช้ `Warning`), `❤️` (ใช้ `Heart`), `★` (ใช้ `Star`), `🎁` (ใช้ `gift_icon_*`), `🐷` (ใช้ `PigMascot`), `💊 ⚡ 📋` (ใช้ไอคอนยา/สายฟ้า/สมุดใน `icons/` & `farm_level/`), `✕` (ใช้ `btn_close_red.png`)
  - *ต้องสร้าง Sticker PNG ใหม่เพิ่มเติม (~9 ไอคอน ใน `assets/ui/kit_icons/`):* `icon_flame_streak` (แทน `🔥` Daily Login), `icon_candycane` (แทน `🍬`), `icon_christmas_tree` (แทน `🎄`), `icon_santa_hat` (แทน `🎅`), `icon_bell_alert` (แทน `🔔`), `icon_sparkle_fx` (แทน `✨`), `icon_megaphone` (แทน `📢` Admin Broadcast), `icon_hourglass_cd` (แทน `⏳`), `icon_ban_stop` (แทน `⛔`) + Checkbox สติกเกอร์ (`checkbox_checked.png`, `checkbox_unchecked.png` แทน `☑ ☐`)

---

## 5. สถาปัตยกรรม Mobile Responsive & Safe-Zone (Mobile-First Engineering Spec)

### 5.1 ตาราง Breakpoints & Device Matrix (Landscape-First + Portrait Fallback)
ตรวจจับแบบไดนามิกผ่าน `Workspace.CurrentCamera:GetPropertyChangedSignal("ViewportSize")` ร่วมกับ `UserInputService.TouchEnabled`:

| Tier | อุปกรณ์ตัวแทน | Viewport (`vx × vy`) | สัดส่วน | พื้นที่ปลอดภัย (`CoreUISafeInsets`) | Base `UIScale` | `SliceScale` | Grid Cols / โหมด Split-View |
|---|---|---|---|---|---|---|---|
| **`PhoneCompact`** | iPhone SE / Android จอเล็ก | `667 × 375` | `16:9` | `~667 × 315` | `0.62` | `0.55` | `3` คอลัมน์ + **Slide-Over Drawer Inspector** |
| **`PhoneWide`** | iPhone 14/15, Pixel, Galaxy | `844 × 390` / `932 × 430` | `20:9`–`21.6:9` | `~740 × 325`–`365` | `0.68–0.74` | `0.60` | `3–4` คอลัมน์ + **Compact 58/42 Split** |
| **`Tablet`** | iPad / Android Tablet | `1024 × 768` / `1180 × 820` | `4:3`–`3:2` | `~1024 × 710` | `0.88` | `0.80` | `4` คอลัมน์ + **62/38 Split** |
| **`Desktop`** | Laptop / PC 1080p–4K | `1280×720` – `1920×1080+` | `16:9` | เต็มจอลบ `58px` Topbar | `1.00` (สูงสุด `1.15`) | `0.90–1.00` | `5` คอลัมน์ + **65/35 Split** |
| **`PortraitFallback`** | มือถือแนวตั้ง (`vy > vx`) | `390 × 844` | `9:20` | `~390 × 730` | `0.65` | `0.60` | `3` คอลัมน์ + **Stacked / Slide-Over Drawer** |

### 5.2 การแยก `ScreenGui.ScreenInsets` (Mandatory Split)
ห้ามรวมฉากมืดกับปุ่มกดไว้ใน `ScreenInsets` เดียวกันเด็ดขาด:
1. **HUD, Modals และ Toasts ทั้งหมด (`GameHUD`, `ModalRoot`, `ToastGui`):**
   - `ScreenInsets = Enum.ScreenInsets.CoreUISafeInsets` และ `ClipToDeviceSafeArea = true`
   - ป้องกันการชน **Dynamic Island / รูกล้องหน้า Android**, **แถบ Home Indicator ด้านล่าง**, และ **Roblox Core Topbar** โดยอัตโนมัติ
2. **ฉากมืดหลัง Modal / Blur Scrim / Loading Screen เท่านั้น:**
   - `ScreenInsets = Enum.ScreenInsets.None`
   - ปูเต็มทุกพิกเซลจรดขอบจริงหลังรอยบาก ไม่มีขอบสว่างแลบ

### 5.3 แผนที่เขตห้ามวางบนมือถือ (Mobile HUD No-Go Zones) & การย้ายตำแหน่ง HUD
เมื่อ `UserInputService.TouchEnabled == true`:
- **โซนบน (Top Safe Margin):** `58px` (จัดการโดย `CoreUISafeInsets`) — ไม่วางปุ่มสูงติดมุมบนซ้ายใต้ปุ่มเมนู Roblox
- **โซนล่างซ้าย (`TouchGui.DynamicThumbstick`):** กว้าง `0%–28%` × สูง `0%–42%` จากมุมล่างซ้าย -> **ห้ามวางปุ่ม HUD ใดๆ เด็ดขาด**
- **โซนล่างขวา (`TouchGui.JumpButton`):** กว้าง `0%–26%` × สูง `0%–38%` จากมุมล่างขวา -> **ห้ามวางปุ่มทับเด็ดขาด** (ปุ่มโต้ตอบฟาร์มต้องวางเหนือหรือทางซ้ายของ `JumpButton` เท่านั้น)

| องค์ประกอบ HUD | Desktop (`KeyboardEnabled`) | Mobile (`TouchEnabled`) |
|---|---|---|
| **แถบเงิน & ความจุ (`Coins`, `CandyCane`, `BarnCap`)** | แถวแนวนอนมุมบนขวา หรือ บนกลาง | **บนกลาง (Top-Center)** แถวเดียวเพรียวบาง (`สูง <= 36px`) พ้นรอยบากและ Topbar |
| **แถบเลเวลฟาร์ม (`HUD-02`)** | บนซ้าย หรือ ใต้แถบเงินบนขวา | **บนซ้ายชิดใต้ Safe Inset** แบบกะทัดรัด (แตะเปิด `PROG-04`) |
| **Dock นำทางหลัก** (`MyPigs`, `Shop`, `Pigdex`, `Upgrade`, `Adventure`, `Social`, `Bag`, `Codes/Mail/Login`) | คอลัมน์ซ้าย + ล่างขวา *(รวมถึงล่างซ้าย `Farm/Bag` ในภาพ Concept `03`)* | **แถบกะทัดรัดบนซ้าย/กลางซ้าย (แสดงสูงสุด 3 ปุ่มหลัก: น้องหมู, ร้านค้า, กระเป๋า) + 1 ปุ่มพับ "เมนูเพิ่มเติม" (Drawer)** — **ย้ายปุ่มล่างซ้าย (`Farm/Bag`, `Settings`, `Codes/Mail/Login`) และล่างขวาทั้งหมดออกจากโซน Thumbstick/JumpButton 100%!** |
| **Daily Quests / Santa Timer (`HUD-06`)** | การ์ดขยายมุมบนขวา/กลางขวา | **พับเป็นแคปซูลจิ๋ว (Compact Pill Toggle)** กลางขวาเหนือเขต `JumpButton` กดเพื่อกางดู ไม่บังพื้นที่ฟาร์มเกิน `15%` |
| **ปุ่มโต้ตอบฟาร์ม (`[E]`)** | Billboard / ข้อความ `[E]` ล่างกลาง | ซ่อนข้อความ `[E]` แสดงเป็น **ปุ่มสัมผัสขนาดใหญ่ (`>= 56×56px`)** ทางซ้าย/เหนือ `JumpButton` |
| **Toasts / Tutorial Banner** | บนกลางใต้แถบเงิน | **บนกลางแบบกะทัดรัด** (`กว้าง <= 70%`, `Active = false` ไม่ขโมยการแตะ) |
| **เมื่อเปิด Modal ใดๆ** | HUD ถูกดรอปแสง/ซ่อนโดย `HudLayoutGuard` | ซ่อน HUD ของเกมทั้งหมดชั่วคราวเพื่อให้ Modal กว้างสุด *(ห้ามปิด `TouchGui` ของ Roblox แบบ Global)* |

### 5.4 สูตร Adaptive `UIScale`, `SliceScale` และ `ModalSafeBox` กันตัดขอบ
1. **สูตร `UIScale` อิงผืนผ้าใบ `1280 × 720` (อ่านจาก `ScreenGui.AbsoluteSize` หลังหัก `CoreUISafeInsets`):**
```lua
local scale = math.min(safeW / 1280, safeH / 720)
if isPhone then
    uiScale.Scale = math.clamp(scale * 1.12, 0.56, 0.78)
elseif isTablet then
    uiScale.Scale = math.clamp(scale * 1.05, 0.78, 0.95)
else
    uiScale.Scale = math.clamp(scale, 0.85, 1.15)
end
```
2. **ปรับ `SliceScale` และ `UIPadding` ตาม Tier:** บนมือถือลด `SliceScale` จาก `0.95` เหลือ `0.55–0.60` และลด Modal `UIPadding` จาก `20px` เหลือ `10–12px` ช่วยคืนพื้นที่เนื้อหาด้านในได้ถึง `24–32px` โดยกรอบไม้ยังคงคมชัด
3. **โครงสร้าง `ModalSafeBox` กันริบบิ้นและปุ่ม `X` หลุดจอ (Zero-Clip Overhang):**
   - ห้ามวาง `header_ribbon_gold` หรือ `btn_close_red` ให้ยื่นเกินกรอบนอกสุดของ ScreenGui
   - ครอบทุก Modal ด้วย `ModalSafeBox` โปร่งใส (`Size = {0.96,0},{0.94,0}` บนมือถือ / `{0.88,0},{0.86,0}` บน PC) โดยเว้นช่องว่างด้านใน `24px` ด้านบน และ `16px` ด้านขวา ให้ `ModalWoodFrame`
   - วาง `header_ribbon_gold` ที่ `Position = (0.5, 0, 0, -20)` และ `btn_close_red` ที่ `(1, 10, 0, -10)` เทียบกับ `ModalWoodFrame` (ขนาดกดจริงหลัง `UIScale` ต้อง **`>= 48×48px`**) -> ได้ภาพยื่นขอบแบบ Anime Pixel เป๊ะ แต่ไม่เคยชนขอบจอหรือ Notch!
4. **ไม่ล็อก `UIAspectRatioConstraint` ที่ตัว Modal ใหญ่:** บน PC/Tablet ใช้ `UISizeConstraint (MaxSize = 1120×680)` ส่วนมือถือให้ Modal ขยายรับพื้นที่ `96% × 92%` เต็มสัดส่วนจอแทน ใช้ `UIAspectRatioConstraint` เฉพาะกับการ์ด (`0.80`), รูปหมู (`1:1`), ปุ่มกลม และไอคอนเท่านั้น

### 5.5 ตารางการปรับเลย์เอาต์ตามประเภทหน้าจอ (Adaptive Archetype Matrix)

| ประเภทหน้าจอ (Archetype) | Desktop / Tablet | Mobile กว้าง (`PhoneWide` 844×390) | Mobile เล็ก (`PhoneCompact` 667×375 / Portrait) |
|---|---|---|---|
| **Split-View Master/Detail** *(My Pigs, Bag, Piggy Collection, Gift Shop, Admin)* | **ซ้าย 65% / ขวา 35%**: ถาดสวมใส่ใหญ่ + แถบกรอง 3 ปุ่ม + ตาราง 5 คอลัมน์; Inspector ขวาคงที่ | **ซ้าย 58% / ขวา 42%**: ถาดสวมใส่แถวเดียวสูง `48px` + ปุ่มกรองแบบพับ + ตาราง `3–4` คอลัมน์ (`76×92px`); Inspector ขวาเลื่อนขึ้นลงได้ | **ตารางเต็มจอ 3 คอลัมน์ + Slide-Over Inspector Drawer**: แตะการ์ด -> แผงขวาเลื่อนทับ `85%` พร้อมปุ่มย้อนกลับและแถบปุ่ม CTA ติดขอบล่าง |
| **Shop / Market / Showcase Grid** *(Pig Market, Robux Shop, Candy Cane, Gacha)* | แบนเนอร์เด่นด้านบน + ตารางสินค้า 4 คอลัมน์ | **Carousel เลื่อนแนวนอน** หรือ **ตารางการ์ดใหญ่ 2–3 คอลัมน์** (แบนเนอร์สูงไม่เกิน `35%`) | ตาราง **2 คอลัมน์** เลื่อนแนวตั้ง ปุ่มราคาสูง `>= 44px` |
| **Breeding / Factory / Crafting** *(BreedDialog, CoopBooth, Factory, Crafting)* | แนวนอน `วัตถุดิบ/พ่อ A + แม่ B -> ผลลัพธ์` + แถบเลือกด้านล่าง | คงแนวนอนกะทัดรัดด้านบน (`52%`) + รายการเลือกเลื่อนได้ด้านล่าง (`48%`) | เรียงแนวตั้งใน `ScrollingFrame` เดียว + **ปุ่ม CTA หลักติดขอบล่าง (Sticky Footer)** |
| **Compact Dialog / Alert / Confirm** *(Rename, Sale, Reboot, VillageDialogue)* | กลางจอ `460 × 320px` | กึ่งกลางจอจำกัด `min(86% W, 420px) × min(82% H, 300px)` ปุ่มล่างสูง `>= 48px` | เหมือนกัน พร้อมตรวจข้อความไทยไม่ตัดคำผิด |

**กฎสัมผัสและภาษาไทยบนมือถือ:**
- เป้าแตะทุกปุ่ม/แท็บ/การ์ดต้อง **`>= 44×44` พิกเซลจริงบนจอ** (ถ้าไอคอน `32px` ให้หุ้มด้วย Hitbox โปร่งใส `48×48px`)
- `ScrollBarThickness = 6` บนมือถือ (`8–10` บน PC) + `UIPadding.PaddingRight = 14–16px` เสมอ
- **พื้นขนาดฟอนต์ไทยบนมือถือ:** หัวข้อ `>= 16–18px`, ปุ่ม/แท็บ `>= 13–15px`, เนื้อหา/ค่าพลัง `>= 12–14px` — ใช้ `TextScaled = true` คู่กับ **`UITextSizeConstraint (MinTextSize = 11, MaxTextSize = 24)`** เสมอ และย่อชื่อตัวกรองบนมือถือเป็นคำสั้น 1 คำ+ไอคอน (เช่น `ธาตุ`, `ระดับ`, `เรียง`)

### 5.6 ด่านตรวจ QA บังคับบน Roblox Studio Device Emulator (4 Viewports)
ทุกหน้าจอที่สร้างหรือปรับโฉมใหม่ **ต้องจับภาพตรวจสอบผ่านทั้ง 4 โปรไฟล์** ก่อนปิดงาน:
1. **`iPhone SE (667×375)` Landscape (Small Mobile Stress Test):** ริบบิ้น/ปุ่ม `X` ไม่โดนตัด, ไม่ทับ `Thumbstick`/`JumpButton`, ปุ่มทุกตัว `>= 44px`, วรรณยุกต์ไทยครบ, Split-View สลับเป็น Drawer ได้สมบูรณ์
2. **`iPhone 14 Pro / 15 (844×390` หรือ `932×430)` Landscape (Modern Notch):** `CoreUISafeInsets` หลบ Dynamic Island และ Home Bar, ขอบ 9-Slice คม (`SliceScale 0.60`), HUD เปิดพื้นที่ฟาร์ม 3D อย่างน้อย `65%`
3. **`iPad (1024×768)` Landscape (Tablet 4:3):** ไม่ยืดแบนผิดสัดส่วน, ตาราง 4 คอลัมน์และ Split-View 62/38 สมดุล
4. **`Desktop (1920×1080` และ `1280×720)`:** ตาราง 5 คอลัมน์ + Split-View 65/35 คมที่ `1.0`, ไม่บวมเกิน `MaxSize` บนจอใหญ่, `ScrollingFrame` ไม่มีเส้นขอบถูกตัด

> **เงื่อนไขตกทันที (Auto-Fail):** ปุ่มใดทับ `TouchGui` | ปุ่ม `X` หรือริบบิ้นถูกตัดขอบ | เส้นขอบการ์ดโดนตัดใน `ScrollingFrame` | มุม 9-Slice ยืดเบลอ | สระ/วรรณยุกต์ไทยถูกตัด | พบ Unicode Emoji หลงเหลือในข้อความ UI

---

## 6. รายชื่อ Interface ทุกเมนูในเกม & แผนปรับโฉมรายหน้าจอ (Complete Inventory & Screen-by-Screen Blueprint — ครบทั้งหมด 49 รายการ)

### สรุปแผนการควบรวมและจัดระเบียบ (Consolidation Map)
- **รวม 49 รายการครบทุก ID** (8 + 7 + 5 + 3 + 6 + 8 + 10 + 2 = **49**) โดยไม่ตกหล่นแม้แต่หน้าจอเดียว
- **การควบรวมที่เสนอ:**
  1. **HUD Consolidation (`HUD-01` + `HUD-02` + `HUD-03` + `HUD-04`):** ย้าย `Codes`, `Mail`, `Daily Login` และ `Farm Level` มาจัดลำดับพิกัดผ่านระบบ Dock เดียวกันใน `GameHUD` + `HudLayoutGuard` (`HUD-08`) และ**แก้ชื่อ `FarmStatsPill`** จาก `Lv.N • X/Y` เป็น `คอกหมู X/Y • ระดับคอก N` (เพื่อไม่ให้ชนกับ `FarmLevelUI` เลเวล EXP 1–50)
  2. **Pig Management Merge (`CORE-01` + `CORE-02`):** รวม `MyPigs` กับ `StarterGui.PigInformation` เข้าเป็น **Split-View Pig Roster & Inspector** (แบบภาพ Concept `02`) เมื่อเปิดจาก HUD เห็นทั้งตารางซ้ายและ Inspector ขวาในจอเดียว และเมื่อกด `E` / คลิกหมูในฟาร์ม จะเปิดตรงไปยังหน้า Inspector ของหมูตัวนั้นทันที (พร้อม 4 Sub-Dialog ใหม่)
  3. **Unified Toast Manager (`SYS-03` 6 ระบบ + `SYS-04` + `SYS-05`):** ยุบ Toast ทั้ง 6 ระบบเหลือ `ToastSystem` ศูนย์กลาง 1 ตัวที่มีคิวเรียงลำดับ ไม่ซ้อนทับกันและไม่ชน `HUD-06`/`HUD-07` โดยยังคงการ์ดแบบพิเศษ (Rich Banner) สำหรับ `OfflineProgressToast` (`SYS-04`) และ `PigBirthNotice` (`SYS-05`) ผ่านคิวเดียวกัน
  4. **ปลดระวางโค้ดเก่า:** ลบ `ADM-02` (`RewardsAndAdminUI.AdminModal`) ที่ปิดใช้งานไว้แล้ว (`USE_LEGACY_ADMIN_PANEL = false`)

---

### หมวดที่ 1: HUD & Persistent Overlays (8 รายการ: `HUD-01` – `HUD-08`)

| ID & ชื่อเมนู (EN / TH) + แหล่งที่มา | Layout Archetype ใหม่ | Blank Frame Pieces ที่ใช้ | รายละเอียดโครงสร้างหน้าจอ & การกำจัด Emoji | พฤติกรรมบนมือถือ (Mobile Responsive) |
|---|---|---|---|---|
| **`HUD-01`** Main Game HUD (`HappyPigGameHUD`)<br>*Source:* `StarterPlayerScripts.UI.GameHUD` (`src/Client/UI/GameHUD.client.lua` — *Studio v703 ใหม่กว่า repo*) | **HUD Chrome (Unified Cozy Dock & Resource Pills)** | `hud_currency_pill`, `hud_dock_btn_frame`, `badge_notif_pip`, `btn_action_blue` (Collapse toggle) | • **บนกลาง/บนขวา:** แถบแคปซูล `CoinsPill`, `BarnCapacityPill` (แก้ชื่อจาก `FarmStatsPill` เลิกแสดง `Lv.N` ที่ชนกับ EXP), `CandyCanePill` พร้อมปุ่ม `+` ซื้อ/อัปเกรด<br>• **ซ้าย (Desktop):** Dock ปุ่มวงกลม/เหรียญ 6 ปุ่ม (`ฟาร์มฉัน`, `ลานกลาง`, `ขยายฟาร์ม`, `สมุดหมู`, `ผจญภัย`, `ร้าน Robux`) + ปุ่มพับ<br>• **ล่างขวา (Desktop):** 4 ปุ่ม (`อันดับ`, `กระเป๋า`, `น้องหมู`, `เพื่อน`) + ปุ่มตั้งค่า<br>• **Emoji:** แทนที่ `🎁` บนปุ่มของขวัญด้วย `gift_icon_*`, แทนที่ `✓ ★ ✕ ♂ ♀` ด้วยสติกเกอร์ใน `coop_booth/` | ย้ายปุ่มล่างซ้าย/ล่างขวาออกทั้งหมดเพื่อกัน `Thumbstick` & `JumpButton`; แสดงแถบเงินเพรียวบาง **บนกลาง**, Dock **บนซ้าย/กลางซ้ายสูงสุด 3 ปุ่มหลัก (`น้องหมู`, `ร้านค้า`, `กระเป๋า`) + 1 ปุ่ม "เมนูเพิ่มเติม" (Drawer)** เปิดเมนูที่เหลือทั้งหมด (`Settings` อยู่ใน Drawer/บนขวา) |
| **`HUD-02`** Farm Level Widget (`FarmLevelUI.HudWidget`)<br>*Source:* `StarterPlayerScripts.UI.FarmLevelUI` (`src/Client/UI/FarmLevelUI.client.lua`) | **HUD Chrome (Compact Level Pill)** | `hud_currency_pill`, `progress_bar_track`, `progress_bar_fill_white` (ย้อมเขียว) | แคปซูลแสดงเหรียญตราสติกเกอร์เลเวล (`Lv.1–50`), ชื่อฉายาฟาร์ม (TH/EN), หลอด EXP สีเขียว กดแล้วเปิด `PROG-04` — *ปลอด Emoji 100% อยู่แล้ว (14 ไอคอน)* | วาง **มุมบนซ้ายใต้ Safe Inset** แบบกะทัดรัด (ซ่อนชื่อฉายายาวบน `PhoneCompact` เหลือ `Lv.X` + หลอด EXP กดดูเต็มใน `PROG-04`) |
| **`HUD-03`** Codes & Mail HUD Row (`RewardsAndAdminUI.CodesAndMailRow`)<br>*Source:* `StarterPlayerScripts.UI.RewardsAndAdminUI` (**Studio-only**) | **HUD Chrome (Consolidated into `HUD-01` Dock)** | `hud_dock_btn_frame`, `badge_notif_pip` | ยุบ ScreenGui แยก เข้ามาเป็นปุ่ม `โค้ด` และ `จดหมาย` ในชุด Dock เดียวกับ `HUD-01` พร้อมจุดแดง `badge_notif_pip` แจ้งจดหมายยังไม่อ่าน — *ใช้ไอคอนสติกเกอร์จดหมาย/คูปอง* | รวมอยู่ใน **"เมนูเพิ่มเติม" Drawer** บนมือถือ โดยส่งต่อจุดแดง `badge_notif_pip` ไปขึ้นที่ปุ่มเมนูหลักทันทีเมื่อมีจดหมายเข้า |
| **`HUD-04`** Daily Login HUD Tile (`NewSystemsUI.LoginOrdersRow`)<br>*Source:* `StarterPlayerScripts.UI.NewSystemsUI` (`src/Client/UI/NewSystemsUI.client.lua`) | **HUD Chrome (Consolidated into `HUD-01` Dock)** | `hud_dock_btn_frame`, `badge_notif_pip` | ยุบ ScreenGui แยก มาเป็นปุ่ม `ล็อกอินรายวัน` ในชุด Dock เดียวกับ `HUD-01` พร้อมจุดแดงเมื่อมีของกดรับได้ (เปิด `PROG-05a`) | แสดงใน **"เมนูเพิ่มเติม" Drawer** (หรือปุ่มแจ้งเตือนด่วนกลางซ้ายเหนือ Thumbstick เฉพาะตอนที่ยังไม่ได้กดรับของวันนี้) |
| **`HUD-05`** Visiting Friend Action Bar (`HappyPigGameHUD.VisitBar`)<br>*Source:* `StarterPlayerScripts.UI.GameHUD` (`src/Client/UI/GameHUD.client.lua`) | **HUD Chrome (Floating Context Bar)** | `modal_frame_dialog` (แบบแบน), `header_ribbon_banner_sm`, `btn_action_green`, `btn_action_blue`, `btn_action_gold`, `btn_action_red` | แถบลอยแสดงชื่อฟาร์มเพื่อนที่กำลังเยี่ยมชม + ปุ่ม 4 ปุ่มมีไอคอนสติกเกอร์ (`ช่วยให้อาหาร`, `ช่วยรักษา`, `ส่งกำลังใจ`, `กลับฟาร์มฉัน`) ใช้กรอบไม้และปุ่มนูนจาก Kit แทนกล่อง Programmatic | ย้ายจากล่างกลางไปวาง **บนกลางใต้แถบเงิน** (หรือแถบลอยกะทัดรัดสูง `48px` ไม่ชน `Thumbstick`/`JumpButton`) ปรับปุ่มเป็นไอคอน+คำสั้น 1 คำ |
| **`HUD-06`** Santa Sleigh Timer & Warning (`ChristmasEventUI.TimerCard`, `WarningBanner`)<br>*Source:* `StarterPlayerScripts.ChristmasEventClient` (`src/Client/Events/ChristmasEventClient.client.luau`) | **HUD Chrome (Event Widget + Alert Banner)** | `hud_currency_pill`, `toast_banner`, `header_ribbon_banner_sm` *(Option: แซมแถบแดง/เขียวเทศกาลบนขอบไม้ Cozy Valley)* | การ์ดตัวนับถอยหลัง Santa Sleigh + โควต้า `เก็บแล้ว X/Y` + `WarningBanner` เมื่อรถเลื่อนกำลังมา ใช้ไอคอน `t_ui_santa_event_icon` (`77446970502865`)<br>• **Emoji ที่ต้องลบ:** แทน `🍬 🔔 🎅 ✨` ด้วยสติกเกอร์ `icon_candycane`, `icon_bell_alert`, `icon_santa_hat`, `icon_sparkle_fx` | **พับเป็นแคปซูลจิ๋ว (`148×42px`)** มุมกลางขวาเหนือ `JumpButton` แตะเพื่อกางรายละเอียด; `WarningBanner` ส่งผ่านคิว `ToastSystem` บนกลางไม่ทับ `TutorialBanner` |
| **`HUD-07`** Guided Tutorial Banner (`FarmerBenTutorial.TutorialBanner`)<br>*Source:* `Controllers.TutorialController` (**Studio-only**) | **HUD Chrome (Guided Banner)** | `toast_banner`, `btn_action_green` (`ถัดไป`/`เสร็จสิ้น`), `btn_action_blue` (`ข้าม`) | แบนเนอร์สอนเล่น 5 ขั้นตอนจาก Farmer Ben พร้อมรูปไอคอน Farmer Ben สติกเกอร์, ข้อความแนะนำ 2 บรรทัด, ปุ่ม `ถัดไป`/`ข้าม` + 3D `Beam` และ `BillboardGui` ชี้เป้า — *ลบ `★` ออกใช้ `icon_star`* | วาง **บนกลางใต้แถบเงิน** กว้าง `<= 82%` สูงกะทัดรัด ใช้ `UITextSizeConstraint` ปุ่ม `ถัดไป`/`ข้าม` สูง `>= 44px` ไม่ซ้อนกับ `HUD-06` |
| **`HUD-08`** HUD Layout Guard (`HudLayoutGuard`)<br>*Source:* `StarterPlayerScripts.UI.HudLayoutGuard` (`src/Client/UI/HudLayoutGuard.client.lua`) | **Controller (Responsive & Modal Orchestrator)** | *(ไม่มีภาพ — อัปเกรดร่วมกับ `ResponsiveLayout.lua`)* | อัปเกรดจากตัวซ่อน 12 กลุ่ม/15 Modal แบบ Hardcode เป็น **Central Modal & HUD Registry**: ลงทะเบียนทุก Modal อัตโนมัติผ่าน `UIFactory`, ซ่อน HUD Chrome เมื่อเปิด Modal, จัดการ `CoreUISafeInsets` และ `SliceScale` ทั้งเกม | ตรวจสอบ `ViewportSize` + `TouchEnabled` แบบ Real-time, บังคับ Mobile No-Go Zones และสลับโหมด `Desktop` / `Tablet` / `PhoneWide` / `PhoneCompact` กลางคันได้ทันที |

---

### หมวดที่ 2: Core Gameplay — Pig & Farm Management (7 รายการ: `CORE-01` – `CORE-07`)

| ID & ชื่อเมนู (EN / TH) + แหล่งที่มา | Layout Archetype ใหม่ | Blank Frame Pieces ที่ใช้ | รายละเอียดโครงสร้างหน้าจอ & การกำจัด Emoji | พฤติกรรมบนมือถือ (Mobile Responsive) |
|---|---|---|---|---|
| **`CORE-01`** My Pigs & Pig Storage (`น้องหมูของฉัน` / `คลังเก็บหมู`)<br>*Source:* `GameHUD.Modal` -> `openMyPigs()` | **Split-View 65/35 (Anime Pixel Master/Detail — ภาพ Concept `02`)** | `modal_frame_main`, `header_ribbon_gold`, `btn_close_red`, `tab_active_gold`, `tab_inactive_blue`, `tray_inset_parchment`, `slot_empty_dashed`, `card_frame_*`, `card_frame_equipped_overlay`, `input_search_bar`, `btn_action_blue/gold/green/red` | • **แท็บด้านบน (3–4 แท็บ):** `ในฟาร์ม (X/Y)`, `คลังเก็บหมู`, `ตั้งครรภ์/ดูแล` (มีจุดแดงเมื่อหมูหิว/ป่วย/พร้อมคลอด)<br>• **ซ้าย (65%):** ถาดหมูตัวโปรด/ทีมเด่น 4 ช่อง (หรือแถบสรุปคอก) + ช่องค้นหา + 3 ปุ่มกรอง (`ระดับ`, `เพศ`, `เรียง`) + ตารางการ์ดหมู 3D `PigPortrait3D` กรอบสีตามความหายาก<br>• **ขวา (35%):** ควบรวม **`CORE-02` Inspector** มาแสดงสดทันที (รูป 3D, ค่าพลัง, ดาว, ปุ่มดูแล/ย้ายเข้าคลัง/ไปหา/ผสมพันธุ์/ขาย)<br>• **Emoji ที่ต้องลบ:** แทน `♂ ♀ ✓ ★ ✕` ด้วยไอคอนสติกเกอร์ `coop_booth/` | `PhoneWide`: ปรับเป็น **58/42 Split** (ตาราง 3 คอลัมน์, Inspector ขวาเลื่อนได้, ตัวกรองรวมเป็น 1 ปุ่ม); `PhoneCompact`: ตารางเต็มจอ **3 คอลัมน์ + Slide-Over Inspector Drawer** พร้อมปุ่มย้อนกลับและ CTA ติดขอบล่าง |
| **`CORE-02`** Pig Inspector Journal + 4 Sub-Dialogs (`StarterGui.PigInformation`: `RenameDialog`, `SaleDialog`, `BreedDialog`, `RerollDialog`)<br>*Source:* `StarterGui.PigInformation` + `Controllers.PigInspectController` (**Studio-only**, Live Verified) | **Split-View Detail Panel (Direct Inspect Mode) + Compact Dialogs (`4 Sub-Dialogs`)** | `modal_frame_main` (Inspector เต็ม), `modal_frame_dialog` (4 Sub-Dialogs), `header_ribbon_gold`, `btn_close_red`, `tab_active_gold`, `tab_inactive_blue`, `tray_inset_parchment`, `input_search_bar`, `progress_bar_*`, `btn_action_green/gold/blue/red` | • **ปลดระวางกรอบสมุดเก่าและสีเข้มที่หลงเหลือ** เปลี่ยนเป็นหน้าต่าง Cozy Valley Kit ที่เชื่อมกับ `CORE-01` เมื่อกด `E`/คลิกหมูในโลก จะเปิดหน้า Inspector หมูตัวนั้นตรงทันที: 4 แท็บย่อย (`ทั่วไป`, `สถานะ`, `ค่าพลัง`, `พันธุกรรม`), 8 ปุ่มดูแลแบบไอคอนสติกเกอร์ (`ให้อาหาร`, `ให้น้ำ`, `อาบน้ำ`, `ลูบ`, `รักษา`, `ผสมพันธุ์`, `ขาย`, `ยาโตไว`)<br>• **4 Sub-Dialogs** (`RenameDialog`, `SaleDialog`, `BreedDialog`, `RerollDialog`) ใช้ `modal_frame_dialog` + `input_search_bar` + ปุ่มคู่ยืนยัน/ยกเลิก (`BreedDialog` ใช้เลย์เอาต์ `พ่อ A + แม่ B -> % ลูกหมู`)<br>• **Emoji ที่ต้องลบ:** แทน `💊 ⚡ 📋` ด้วยไอคอนสติกเกอร์ยา/สายฟ้า/สมุด | แสดงเป็น **Full-Height Compact Inspector** บนมือถือ (ภาพ 3D ด้านบน + แท็บไอคอน 4 แท็บ + แถบปุ่มดูแล 2×4 ขนาด `>= 48×48px`); 4 Sub-Dialogs จำกัดขนาด `86% W × 82% H`, ปุ่มยืนยัน/ยกเลิกสูง `>= 48px` |
| **`CORE-03`** Pig Breeding Animation UI (`PigBreedingAnimationUI`)<br>*Source:* **Studio-only** (อ้างอิง `HANDOFF_LOG_2026-12-06`) | **Celebratory Reveal Overlay (Pet Sim 99 Style)** | `modal_frame_dialog`, `header_ribbon_gold`, `card_frame_*` (ตามความหายากลูกหมู), `btn_action_green` | ฉากหลังมืดโปร่ง (`ScreenInsets.None`) + แสงรัศมีตามระดับความหายาก + การ์ดลูกหมู 3D แรกเกิดพร้อมชื่อสายพันธุ์, น้ำหนัก, เพศ (ไอคอน `Male`/`Female`), ปุ่ม `รับน้องหมู` (เขียว) และ `ดูข้อมูล` (ฟ้า) — *ตรวจสอบโค้ดจริงใน Studio ช่วง Phase 1* | จัดกึ่งกลาง `ModalSafeBox` การ์ดเปิดเผยสัดส่วน `1:1` ไม่ล้นจอแนวตั้ง/แนวนอน ปุ่มรับสูง `>= 48px` |
| **`CORE-04`** Backpack / Inventory (`กระเป๋า`)<br>*Source:* `GameHUD.Modal` -> `openInventory()` | **Split-View 65/35 (Anime Pixel Master/Detail)** | `modal_frame_main`, `header_ribbon_gold`, `btn_close_red`, `tab_active_gold`, `tab_inactive_blue`, `tray_inset_parchment`, `card_frame_*`, `input_search_bar`, `btn_action_green/blue/gold` | • **5 แท็บ:** `ทั้งหมด`, `อาหาร`, `ยา/ดูแล`, `บูสต์`, `วัตถุดิบ` (ลบอ้างอิง `I001` เก่า)<br>• **ซ้าย (65%):** แถบสรุป + ปุ่มวาร์ปร้านค้า + ตารางไอเทม 5 คอลัมน์<br>• **ขวา (35%):** Inspector แสดงรายละเอียดไอเทม, จำนวนที่มี, ปุ่ม `ใช้งานทันที` และ Inline **Quick-Use Pig Picker** (เลือกหมูเป้าหมายสำหรับยา/ยาโตไว/รีโรลสเตตัสในแผงขวาเลย) | `PhoneWide`: 58/42 Split (ตาราง 3 คอลัมน์); `PhoneCompact`: ตาราง 3 คอลัมน์เต็มจอ แตะไอเทมเปิด **Slide-Over Drawer** กดใช้และเลือกหมูเป้าหมายได้สะดวก |
| **`CORE-05`** Feeding & Water Trough (`รางอาหารและน้ำ` — `FarmCareStation.Trough`)<br>*Source:* `StarterPlayerScripts.UI.PigCareHUD` (`src/Client/UI/PigCareHUD.client.lua`) | **Care Station Showcase Grid (Hay Day Style)** | `modal_frame_main`, `header_ribbon_gold`, `btn_close_red`, `tray_inset_parchment`, `progress_bar_track`, `progress_bar_fill_white`, `card_frame_common/rare/epic`, `btn_action_green/blue` | • **ส่วนบน:** ถาดสถานะ 2 หลอดคู่ (`ระดับอาหาร` ย้อมส้มทอง + `ระดับน้ำ` ย้อมฟ้า พร้อมปุ่ม `เติมน้ำ` สีฟ้า)<br>• **ส่วนล่าง:** ตารางอาหาร 10 ระดับ (`I016`–`I025` ใช้ `food_icons/` เดิม) แสดง `+kg`, `+ความสุข`, จำนวนที่มี, จำนวนถุงที่ต้องใช้ (`FeedRequiredBags`) และปุ่ม `เสิร์ฟอาหาร` — *ปลอด Emoji 100% อยู่แล้ว* | เปลี่ยนจากย่อสเกลทั้งแผง `0.58` ที่ทำตัวหนังสือเล็ก มาเป็น **หลอดอาหาร/น้ำแถวเดียวกะทัดรัดด้านบน (`24%` สูง) + ตารางการ์ดอาหาร 2 คอลัมน์เลื่อนแนวตั้ง** ตัวเลข `+kg` และปุ่มเสิร์ฟอ่านชัด `>= 13px` |
| **`CORE-06`** Farm Upgrade & Processing Factory (`ขยายฟาร์ม` / `โรงงานแปรรูป`)<br>*Source:* `GameHUD.Modal` -> `openUpgradeModal("Upgrade" \| "Factory")` | **2-Tab Upgrade & Production Split-View (Stardew / Hay Day Style)** | `modal_frame_main`, `header_ribbon_gold`, `btn_close_red`, `tab_active_gold`, `tab_inactive_blue`, `tray_inset_parchment`, `slot_empty_dashed`, `progress_bar_*`, `btn_action_gold/green` | • **แท็บ 1 `ขยายฟาร์ม`:** ภาพโรงนา Lv.1–5 (`assets/ui/farm_levels/`), เปรียบเทียบความจุคอกปัจจุบัน -> ระดับถัดไป, ราคาเหรียญ/เงื่อนไขเลเวลฟาร์ม, ปุ่ม `อัปเกรด` สีทอง<br>• **แท็บ 2 `โรงงานแปรรูป`:** ภาพโรงงาน Lv.1–5 (`assets/ui/factory_levels/`), ช่องสายพานแปรรูป (`slot_empty_dashed`), ตัวเลือกหมู, หลอดนับถอยหลัง, ปุ่ม `เก็บรายได้` สีเขียว | บนมือถือจัดเป็น **ภาพระดับ+ข้อมูลอยู่ซ้าย/บน (เลื่อนแนวตั้งได้)** และรายการช่องแปรรูปเป็น **1 คอลัมน์การ์ดกว้าง** ปุ่ม `อัปเกรด`/`เก็บรายได้` ใหญ่เต็มความกว้างการ์ด |
| **`CORE-07`** Crafting Table (`โต๊ะคราฟวัตถุดิบ`)<br>*Source:* `GameHUD.Modal` -> `openCraftingModal()` | **Recipe Split-View (Stardew Valley Style)** | `modal_frame_narrow`, `header_ribbon_gold`, `btn_close_red`, `tray_inset_parchment`, `slot_empty_dashed`, `card_frame_common/rare`, `btn_action_green/disabled` | • **ซ้าย:** รายการสูตรคราฟต์ (การ์ดมีไอคอนสติกเกอร์ผลลัพธ์ + ป้ายจำนวนที่คราฟต์ได้)<br>• **ขวา:** ช่องวัตถุดิบที่ต้องใช้ (สีเขียวเมื่อครบ / สีแดงเมื่อขาด), คำอธิบายผลลัพธ์, ปุ่ม `คราฟต์` (เขียว หรือ Disabled หินอุ่นเมื่อของไม่พอ) | `PhoneWide`: 50/50 Split กะทัดรัด; `PhoneCompact`: รายการสูตรเต็มจอ แตะเปิด Drawer รายละเอียดวัตถุดิบ + Sticky ปุ่ม `คราฟต์` ด้านล่าง |

---

### หมวดที่ 3: Economy & Shops (5 รายการ: `SHOP-01` – `SHOP-05`)

| ID & ชื่อเมนู (EN / TH) + แหล่งที่มา | Layout Archetype ใหม่ | Blank Frame Pieces ที่ใช้ | รายละเอียดโครงสร้างหน้าจอ & การกำจัด Emoji | พฤติกรรมบนมือถือ (Mobile Responsive) |
|---|---|---|---|---|
| **`SHOP-01`** Farm Market & Pig Shop (`ร้านขายหมู` / `ร้านอาหารและยา` — `PigMarketUI.Shop`)<br>*Source:* `StarterPlayerScripts.UI.PigMarketUI` (`src/Client/UI/PigMarketUI.client.lua`) | **Shop Showcase Grid (Brawl Stars × Hay Day — ภาพ Concept `03`)** | `modal_frame_main`, `header_ribbon_gold`, `header_ribbon_banner_sm`, `btn_close_red`, `tab_active_gold`, `tab_inactive_blue`, `hud_currency_pill`, `tray_inset_parchment`, `card_frame_*`, `btn_action_green/blue/gold` | • **โหมด Poppy (ร้านหมู):** แสดง `C001` 3D Portrait ขนาดใหญ่ + แคปซูลความจุคอก + ปุ่มเลือกเพศสติกเกอร์ `Male`/`Female` + ปุ่มซื้อสีเขียว + การ์ดคู่มือ `ผสมพันธุ์เพื่อปลดล็อก!` (`T_BreedToUnlock_Diagram`) & ตาราง 6 ความหายาก<br>• **โหมด Lily (อาหาร & ยา):** 2 แท็บ (`อาหารหมู`, `ยา & ยีน`) + แคปซูลเหรียญหัวหน้าต่าง + ตารางการ์ดสินค้าพร้อมปุ่มซื้อ `×1` (เขียว) และ `×5` (ทอง) — *ปลอด Emoji 100% อยู่แล้ว* | โหมด Poppy สลับเป็นแนวตั้งเลื่อนได้ (การ์ดซื้อหมูบน + คู่มือผสมพันธุ์ล่าง); โหมด Lily ปรับเป็น **2 คอลัมน์การ์ดใหญ่** เลื่อนแนวตั้ง ปุ่ม `×1`/`×5` สูง `>= 44px` |
| **`SHOP-02`** Robux Premium Shop (`ร้าน Robux` — `RobuxShopWoodFrame`)<br>*Source:* `StarterPlayerScripts.UI.GameHUD` (`src/Client/UI/GameHUD.client.lua` + Studio `GiftSystem`) | **Premium Store Grid (Brawl Stars Style)** | `modal_frame_main`, `header_ribbon_gold`, `header_ribbon_banner_sm`, `btn_close_red`, `tab_active_gold`, `tab_inactive_blue`, `card_frame_legendary/epic/rare`, `btn_action_green/gold/blue` | • **ปลดระวางกรอบแยก `RobuxShopWoodFrame`** หันมาใช้ `modal_frame_main` เหมือนทุกหน้าในเกม<br>• **3 แท็บ:** `Passes` (VIP Pass 299 R$ แบนเนอร์เด่นด้านบน), `Potions` (Growth Lv.4 x1/x3/x5, Labor/Recovery, Prank Poison), `Coins`<br>• การ์ดแต่ละใบมีปุ่มซื้อ Robux สีทอง/เขียว + ปุ่มส่งของขวัญสีฟ้า/ชมพูพร้อม **`gift_icon_*` สติกเกอร์ (ลบ `🎁` Emoji ออก 100%)** | แบนเนอร์ VIP ด้านบนสูงไม่เกิน `32%` ของ Modal; การ์ดสินค้าแสดง **2 คอลัมน์** เลื่อนแนวตั้ง (หรือ Carousel) ปุ่มซื้อและปุ่มของขวัญแยกชัดเจนไม่กดพลาด |
| **`SHOP-03`** Gift Shop Modal (`ส่งของขวัญให้เพื่อน` — `GiftShopUI.Panel`)<br>*Source:* `StarterPlayerScripts.UI.GiftShopUI` (`src/Client/UI/GiftShopUI.client.lua`) | **2-Column Trade/Gift Split-View (Adopt Me! × Anime Pixel)** | `modal_frame_main`, `header_ribbon_gold`, `btn_close_red`, `tray_inset_parchment`, `input_search_bar`, `card_frame_rare/epic`, `btn_action_green/blue` | • **ปลดระวาง Baked PNG `gift_friend_bg.png` (`97821083359670`)** ใช้กรอบ 9-Slice Kit แทนเพื่อให้ยืดรับจอมือถือได้ไม่เพี้ยน<br>• **ซ้าย (50%):** รายการไอเทม Robux ที่ส่งเป็นของขวัญได้ (ราคา `GetProductInfo` สด)<br>• **ขวา (50%):** ช่องค้นหา Username/UserId + รายชื่อผู้เล่นในเซิร์ฟเวอร์ (AvatarHeadShot) + ปุ่มยืนยัน `ซื้อเป็นของขวัญ • xx R$` พร้อม **`gift_icon_*` (ลบ `🎁` Emoji ออก)** | `PhoneWide`: 50/50 Split เลื่อนอิสระ 2 ฝั่ง; `PhoneCompact`: ขั้นตอน 2 สเต็ป (`1. เลือกของขวัญ` -> `2. เลือกเพื่อน & ยืนยัน`) ในกรอบเดียว ลดความแออัด 100% |
| **`SHOP-04`** Candy Cane Exchange Shop (`ร้านแลก Candy Cane` — `CandyCaneExchangeShopGui`)<br>*Source:* `StarterPlayerScripts.UI.CandyCaneShopUI` (`src/Client/UI/CandyCaneShopUI.client.lua`) | **Limited Event Shop Grid (Cozy Valley Frame + Seasonal Accent)** | `modal_frame_main`, `header_ribbon_gold` (หรือป้ายย่อยแดงเทศกาล), `btn_close_red`, `hud_currency_pill`, `tray_inset_parchment`, `card_frame_legendary/epic`, `btn_action_green/disabled` | • **ปลดระวาง Baked PNG เขียวเข้ม `candy_cane_exchange_bg.png` (`89469549139499`)** เปลี่ยนมาใช้ `modal_frame_main` ของธีมกลาง แล้วคงกลิ่นอายคริสต์มาสผ่านแบนเนอร์/ไอเทม (`icon_christmas_farm_arch`, `icon_sleigh_pig_p025`) และ `hud_currency_pill` สีแดงเทศกาล<br>• **Emoji ที่ต้องลบ:** แทน `🎄 ✓ 🍬` ด้วย `icon_christmas_tree`, `Check`, `icon_candycane` | แถบยอด Candy Cane บนหัวหน้าต่าง + การ์ดของรางวัล **2 คอลัมน์** เลื่อนแนวตั้ง (หรือ 1 แถวใหญ่บนจอเล็ก) ปุ่มแลกสูง `>= 46px` |
| **`SHOP-05`** Festival Mystery Pig Gacha (`openGacha`)<br>*Source:* `GameHUD.Modal` -> `openGacha()` | **Gacha Showcase Banner (Pet Sim 99 Style)** | `modal_frame_narrow`, `header_ribbon_gold`, `header_ribbon_banner_sm`, `btn_close_red`, `tray_inset_parchment`, `card_frame_legendary`, `btn_action_green`, `btn_action_gold` | แบนเนอร์กล่องสุ่มหมูเทศกาล + แถบป้ายเรตโอกาสออกแต่ละความหายาก (ใช้สี Rarity Tokens + `rarity_badges/`) + ปุ่มคู่ 50/50 ด้านล่าง (`สุ่มด้วยเหรียญ` สีเขียว / `สุ่มด้วยกล่อง` สีทอง) + เชื่อมฉากเปิดเผยกับ `CORE-03` | จัดวางแนวตั้งสะอาด (แบนเนอร์ `45%` + เรต `30%` + ปุ่มสุ่มคู่ `>= 48px` ติดล่าง `25%`) |

---

### หมวดที่ 4: Breeding, Co-op & Social (3 รายการ: `SOC-01` – `SOC-03`)

| ID & ชื่อเมนู (EN / TH) + แหล่งที่มา | Layout Archetype ใหม่ | Blank Frame Pieces ที่ใช้ | รายละเอียดโครงสร้างหน้าจอ & การกำจัด Emoji | พฤติกรรมบนมือถือ (Mobile Responsive) |
|---|---|---|---|---|
| **`SOC-01`** Co-op Breeding Booth (`ซุ้มยืมพ่อแม่พันธุ์` — `CoopBoothUI`)<br>*Source:* `StarterPlayerScripts.UI.CoopBoothUI` (`src/Client/UI/CoopBoothUI.client.lua`) | **Dual-Mode Breeding Lab Split-View (Stardew × Anime Pixel)** | `modal_frame_main`, `header_ribbon_gold`, `btn_close_red`, `tray_inset_parchment`, `slot_empty_dashed`, `input_search_bar`, `progress_bar_*`, `card_frame_*`, `btn_action_green/gold/red` | • **โหมดเจ้าบ้าน (Host):** ซ้ายเลือกหมูโตเต็มวัย -> ขวาตั้งค่าธรรมเนียม (พร้อมสรุปหักภาษี 10%), หลอด Stamina `5/5` + เวลารีเจน, Milestone ชื่อเสียง (10/50/200), ปุ่ม `เปิด/ปิดซุ้ม`<br>• **โหมดแขก (Guest):** ด้านบนแสดง `หมูเจ้าบ้าน A + หมูของเรา B -> แถบ % โอกาสลูกหมู` + ช่องเลือก Gene Potion Lv.1–3 + ปุ่ม `จ่ายและผสมพันธุ์` — *ปลอด Emoji 100% อยู่แล้ว (20 ไอคอนใน `assets/ui/coop_booth/`)* | `PhoneWide`: 55/45 Split; `PhoneCompact`: โหมด Guest วาง `A + B -> %` ด้านบน (`48%`) + รายการเลือกหมู/ยาด้านล่าง (`52%`) พร้อม Sticky ปุ่ม `จ่ายและผสมพันธุ์` |
| **`SOC-02`** Social, Co-op Expedition & World Boss (`เพื่อน & ทีม` — `openSocial`)<br>*Source:* `GameHUD.Modal` -> `openSocial()` | **3-Tab Social & Raid Hub (Anime Pixel Tabs)** | `modal_frame_main`, `header_ribbon_gold`, `btn_close_red`, `tab_active_gold`, `tab_inactive_blue`, `tray_inset_parchment`, `progress_bar_track`, `progress_bar_fill_white`, `btn_action_green/blue/gold/red` | แยก 3 ฟีเจอร์ให้ชัดเจนด้วยแท็บทอง/ฟ้าด้านบน:<br>• **แท็บ 1 `เพื่อน & เยี่ยมชม`:** รายชื่อผู้เล่นในเซิร์ฟเวอร์ + ประวัติช่วย/แกล้ง/เอาคืน + ปุ่ม `เยี่ยมชม` / `แกล้ง`<br>• **แท็บ 2 `ปาร์ตี้สำรวจ`:** เลือกโซน, สร้าง/เข้าห้อง, รายชื่อสมาชิกพร้อมสถานะ Ready, ปุ่ม `ออกเดินทาง`<br>• **แท็บ 3 `บอสโลก`:** แบนเนอร์บอส + หลอดเลือดบอสสีแดงขนาดใหญ่ + นับถอยหลัง + ตารางรางวัลความเสียหาย + ปุ่ม `โจมตีบอส` | แท็บ 3 แท็บกว้างเท่ากันอ่านง่าย; แถวผู้เล่น/ห้องปาร์ตี้เป็นการ์ด 1 คอลัมน์เต็มความกว้าง ปุ่มกดด้านขวาสูง `>= 44px`; หน้าบอสโลกเรียงบน-ล่างสะอาด |
| **`SOC-03`** Village NPC Dialogue (`VillageDialogue`)<br>*Source:* `Controllers.NPCInteractionController` (**Studio-only** — Live Verified ว่าสร้างแบบ Runtime ไม่มี static `StarterGui.VillageDialogue`) | **RPG Dialogue Box (Cozy Valley Crafted)** | `modal_frame_narrow` (แบบแบนล่างจอ), `header_ribbon_banner_sm` (ป้ายชื่อ NPC), `tray_inset_parchment`, `btn_action_blue/gold/green` | กล่องบทสนทนาขอบไม้แกะสลักพร้อมป้ายชื่อ NPC พาดขอบบนซ้าย (`Farmer Ben`, `Lily`, `Poppy`, `Pippa`, `Mayor Hogwood`, `Mr. Celebration`), ข้อความสองภาษา TH/EN อ่านง่าย, ปุ่มตัวเลือกสูงสุด 4 ปุ่มด้านขวา/ล่าง<br>• **Emoji ที่ต้องลบ:** แทน `★` บน `Start Guided Tutorial` ด้วย `icon_star` สติกเกอร์ | วางล่างกลางเว้นระยะ `CoreUISafeInsets` (ซ่อน HUD ชั่วคราวระหว่างคุย), กล่องข้อความกว้าง `<= 92%` ปุ่มตัวเลือกจัดเป็นกริด `2×2` สูงปุ่มละ `>= 44px` |

---

### หมวดที่ 5: Adventure, Progression, Index & Quests (6 รายการ: `PROG-01` – `PROG-06`)

| ID & ชื่อเมนู (EN / TH) + แหล่งที่มา | Layout Archetype ใหม่ | Blank Frame Pieces ที่ใช้ | รายละเอียดโครงสร้างหน้าจอ & การกำจัด Emoji | พฤติกรรมบนมือถือ (Mobile Responsive) |
|---|---|---|---|---|
| **`PROG-01`** Piggy Collection Book (`สมุดสะสมหมู` — `PiggyCollectionUI`)<br>*Source:* `StarterPlayerScripts.UI.GameHUD` (Studio v703 rebuild — *ต้อง Sync ลง repo*) | **Split-View 65/35 Almanac (Anime Pixel × Animal Crossing)** | `modal_frame_main`, `header_ribbon_gold`, `btn_close_red`, `tab_active_gold`, `tab_inactive_blue`, `tray_inset_parchment`, `input_search_bar`, `card_frame_*`, `progress_bar_*`, `btn_action_blue/gold/green` | คงโครงสร้าง v703 ที่ดีเยี่ยมอยู่แล้ว แต่**อัปเกรดกรอบ Programmatic ทั้งหมดมาใช้ Blank UI Frame Kit**:<br>• หัวหน้าต่าง: ริบบิ้น + `PigMascot` + แถบความคืบหน้า % + ช่องค้นหา/เรียง<br>• 9 แท็บความหายาก (`ALL` + 8 เหรียญ Medallion จาก `rarity_badges/`)<br>• ซ้าย: ตารางหมู 4×2 (ตัวไม่เจอเป็นเงา `?`) หรือสลับเป็น `สูตรลับหมู`<br>• ขวา: 3D `GlassShowcase` (`120413881543015`) + รายละเอียด + 3 ปุ่ม (`สูตรลับหมู`, `ดูออร่า FX`, `ถูกใจ`)<br>• ล่าง: ปุ่มเปลี่ยนหน้า + หีบ Milestone 25/50/75/100% — *ปลอด Emoji 100% อยู่แล้ว* | `PhoneWide`: 58/42 Split, แท็บ 9 ความหายากเลื่อนแนวนอนได้ (`ScrollingFrame X`), ตารางซ้าย 3 คอลัมน์; `PhoneCompact`: ตารางเต็มจอ 3 คอลัมน์ + แตะเปิด **Slide-Over Showcase Drawer** (มีหีบ Milestone แถบล่างกะทัดรัด) |
| **`PROG-02`** Adventure Battle, Expedition & Daily Quests (`ผจญภัย` / `สำรวจ` / `เควสรายวัน`)<br>*Source:* `GameHUD.Modal` -> `openAdventure()` & `openExpedition()` | **3-Tab Unified Mission Hub (Anime Pixel Tabs)** | `modal_frame_main`, `header_ribbon_gold`, `btn_close_red`, `tab_active_gold`, `tab_inactive_blue`, `tray_inset_parchment`, `slot_empty_dashed`, `progress_bar_*`, `btn_action_green/gold/blue` | ยุบ 2 ฟังก์ชันให้เชื่อมต่อกันลื่นไหลผ่าน 3 แท็บทอง/ฟ้า:<br>• **แท็บ 1 `ผจญภัย`:** การ์ด 4 ไบโอม (`assets/ui/biomes/`), ช่องจัดทีม 3 ตัว (`slot_empty_dashed`), ปุ่มเข้าต่อสู้<br>• **แท็บ 2 `ส่งสำรวจ`:** แบนเนอร์เทศกาล, แถบสรุปทีมที่กำลังออกสำรวจ+เวลาถอยหลัง, เลือกโซน+ระยะเวลา 5m–8h+ทีม 1–3 ตัว<br>• **แท็บ 3 `เควสรายวัน`:** รายการเควสพร้อมหลอดความคืบหน้าและปุ่ม `รับรางวัล` สีเขียว (มี `badge_notif_pip` ที่แท็บ)<br>• **Emoji ที่ต้องลบ:** แทน `✓` ด้วยสติกเกอร์ `Check` | แท็บ 3 แท็บขนาดเท่ากัน; การ์ดไบโอมปรับเป็น **2 คอลัมน์** (หรือ 1 คอลัมน์แนวนอนบนจอเล็ก); รายการเควสเป็นแถวกว้าง 1 คอลัมน์ ปุ่ม `รับรางวัล` ขวาสุดสูง `>= 44px` |
| **`PROG-03`** Multi-Category & Weekly Leaderboards (`อันดับ` — `openLeaderboard`)<br>*Source:* `GameHUD.Modal` -> `openLeaderboard()` (+ Studio weekly patch) | **Tabbed Ranked List** | `modal_frame_main`, `header_ribbon_gold`, `header_ribbon_banner_sm`, `btn_close_red`, `tab_active_gold`, `tab_inactive_blue`, `tray_inset_parchment`, `btn_action_blue` (Refresh) | • แบนเนอร์รางวัลประจำเดือน / รีเซ็ตรายสัปดาห์วันจันทร์<br>• **แก้ความไม่เข้ากันของแถบแท็บสีเขียวอ่อนเดิม:** ใช้แท็บหลัก (`ทั้งหมด` vs `รายสัปดาห์`) คู่กับปุ่มกรองหมวดสีฟ้า (`มูลค่าฟาร์ม`, `โรงงาน`, `ยอดไลค์`, ฯลฯ)<br>• การ์ดอันดับของตัวเองติดด้านบน (ไฮไลต์สีทอง) + รายการ Top 50 ใน `tray_inset_parchment` พร้อมเหรียญอันดับ 1/2/3 สติกเกอร์ | แถบเลือกหมวดย่อยเลื่อนแนวนอนได้; แถว Top 50 แสดง 1 คอลัมน์กระชับ (อันดับ + Avatar + ชื่อ + ค่าคะแนนชิดขวา) ตัวเลขขนาด `>= 14px` ไม่ล้นขอบ |
| **`PROG-04`** Farm Level & EXP Info (`เลเวลฟาร์ม` — `FarmLevelUI.InfoPanel`)<br>*Source:* `StarterPlayerScripts.UI.FarmLevelUI` (`src/Client/UI/FarmLevelUI.client.lua`) | **Progression Overview Modal** | `modal_frame_narrow`, `header_ribbon_gold`, `btn_close_red`, `tray_inset_parchment`, `progress_bar_track`, `progress_bar_fill_white`, `card_frame_common/legendary` | ด้านบนแสดงเลเวลปัจจุบัน (1–50), ฉายา 7 ระดับ, หลอด EXP สีเขียว -> กลางแสดงรางวัล Milestone ถัดไป (เหรียญทุกเลเวล + หีบทุก 5 เลเวล) -> ล่างเป็นตารางแหล่งเก็บ EXP เลื่อนได้พร้อม 14 ไอคอนสติกเกอร์ (`assets/ui/farm_level/`) — *ปลอด Emoji 100% อยู่แล้ว* | จัดเรียงแนวตั้งใน 1 `ScrollingFrame` (ส่วนหัวเลเวลติดบน `28%`, ส่วนรางวัลและคู่มือ EXP เลื่อนได้ `72%`) เว้น `PaddingRight = 14px` |
| **`PROG-05`** Daily Login 7-Day & NPC Orders (`ล็อกอิน 7 วัน` / `ออเดอร์ NPC` — `NewSystemsUI.Window`)<br>*Source:* `StarterPlayerScripts.UI.NewSystemsUI` (`src/Client/UI/NewSystemsUI.client.lua`) | **2-Tab Reward Calendar & Order Board** | `modal_frame_main`, `header_ribbon_gold`, `btn_close_red`, `tab_active_gold`, `tab_inactive_blue`, `tray_inset_parchment`, `card_frame_common/legendary`, `progress_bar_*`, `btn_action_green/disabled` | • **แท็บ 1 `ล็อกอิน 7 วัน`:** แถบ Streak + หลอดความคืบหน้า + การ์ดวันที่ 1–6 (3×2) + การ์ดใหญ่ **วันที่ 7 หมูโตเต็มวัย** (`card_frame_legendary`) + ปุ่มรับรางวัลสีเขียว<br>• **แท็บ 2 `ออเดอร์ NPC`:** การ์ดออเดอร์แสดงหมู/ไอเทมที่ต้องการ, รางวัลเหรียญ+EXP, ปุ่ม `ส่งมอบ`<br>• **Emoji ที่ต้องลบ:** แทน `✓ 🔒 ★ 🔥` ด้วย `Check`, `Lock`, `Star`, `icon_flame_streak` | วันที่ 1–6 สลับเป็น **กริด 3×2 กะทัดรัด** + การ์ดวันที่ 7 ด้านขวา/ล่าง (`PhoneCompact` เลื่อนแนวตั้ง 2 คอลัมน์ + การ์ดวันที่ 7 กว้างเต็มแถว) ปุ่ม `รับรางวัล` สูง `>= 46px` |
| **`PROG-06`** Rewards / Redeem Codes & Mail Inbox (`โค้ด & รางวัล` / `กล่องจดหมาย` — `RewardsAndAdminUI`)<br>*Source:* `StarterPlayerScripts.UI.RewardsAndAdminUI` (**Studio-only**) | **2-Tab Rewards & Inbox Modal** | `modal_frame_narrow`, `header_ribbon_gold`, `btn_close_red`, `tab_active_gold`, `tab_inactive_blue`, `tray_inset_parchment`, `input_search_bar`, `btn_action_green/gold/red` | รวม `RewardsModal` และ `MailModal` ไว้ในหน้าต่าง Kit เดียวกัน 2 แท็บ:<br>• **แท็บ 1 `เติมโค้ด & รางวัล`:** ช่องใส่โค้ด `input_search_bar` + ปุ่ม `ยืนยันโค้ด` สีเขียว + รายการรางวัล Milestone<br>• **แท็บ 2 `กล่องจดหมาย`:** การ์ดจดหมายระบบ/ของขวัญแอดมิน/ของขวัญ Robux จากเพื่อน (แสดงไอคอนกล่องของขวัญ `gift_icon_*`) + ปุ่ม `เปิดกล่อง` / `รับทั้งหมด` / `ลบ`<br>• **Emoji ที่ต้องลบ:** ลบ `🎁` ในปุ่ม `MailOpenGift` ออกใช้ไอคอนสติกเกอร์แทน | แก้ปัญหา `MinSize` ล้นจอมือถือแบบถาวรด้วย `ModalSafeBox`; ช่องใส่โค้ดและปุ่มยืนยันวางแถวเดียวกัน (`70/30`), การ์ดจดหมาย 1 คอลัมน์เต็มความกว้าง |

---

### หมวดที่ 6: System, Loading, Settings, Toasts & Announcements (8 รายการ: `SYS-01` – `SYS-08`)

| ID & ชื่อเมนู (EN / TH) + แหล่งที่มา | Layout Archetype ใหม่ | Blank Frame Pieces ที่ใช้ | รายละเอียดโครงสร้างหน้าจอ & การกำจัด Emoji | พฤติกรรมบนมือถือ (Mobile Responsive) |
|---|---|---|---|---|
| **`SYS-01`** Loading Screen (`HappyPigLoadingScreen`)<br>*Source:* `ReplicatedFirst.LoadingScreen` (**Studio-only**, Live Verified) | **Full-Screen Splash (`ScreenInsets.None`)** | `progress_bar_track`, `progress_bar_fill_white`, `btn_action_green` (`เข้าสู่ฟาร์มเลย!`), `btn_action_blue/gold` (`TH`/`EN`), `toast_banner` (กล่อง Tips) | ฉากพื้นหลังเต็มจอไร้ขอบ (`ScreenInsets.None`, สลับภาพตามฤดูกาลได้ เช่น `bg_christmas_xmas` หรือฉากฟาร์มปกติ) + โลโก้เกม + ปุ่มสลับภาษา TH/EN + หลอดโหลดจาก Kit + กล่อง Tips + ปุ่ม `เข้าสู่ฟาร์มเลย!` สีเขียว | `Stage` กลางจอปรับด้วย `UIScale` ให้พอดีทั้งแนวนอน (`667×375`) และแนวตั้ง (`390×844`) โดยปุ่ม `เข้าสู่ฟาร์มเลย!` อยู่เหนือ Home Indicator เสมอ |
| **`SYS-02`** Settings (`ตั้งค่า` — `openSettings`)<br>*Source:* `GameHUD.Modal` -> `openSettings()` | **Categorized Settings Modal** | `modal_frame_narrow`, `header_ribbon_gold`, `btn_close_red`, `tray_inset_parchment`, `progress_bar_*` (Slider), `btn_action_green/disabled` (Toggle), `btn_action_blue` | แบ่ง 3 ถาด `tray_inset_parchment` ชัดเจน: **1) เสียง (Audio):** เปิด/ปิด + Slider BGM/SFX; **2) กราฟิก (Graphics):** Performance Mode, เงา, ออร่าหมู; **3) การเล่น & ภาษา (Gameplay):** เลือกภาษา TH/EN, ตัวเลือกแสดงผล HUD | เรียง 1 คอลัมน์เลื่อนแนวตั้งภายใน `ScrollingFrame`, ปุ่ม Toggle ทุกตัวกว้าง `>= 64×44px` และหัว Slider ใหญ่พอให้นิ้วลากง่ายบนมือถือ |
| **`SYS-03`** Fragmented Toasts (6 ระบบ -> **Consolidated into `ToastSystem`**)<br>*Source:* `GameHUD.Toast`, `PigMarketUI.Toast`, `NewSystemsUI.Toast`, `GiftToastUI`, `CoopBoothToast`, `RewardsAndAdminUI.MailToast` | **Unified Priority Toast Queue (`ToastSystem`)** | `toast_banner`, `badge_notif_pip` | **ยุบทั้ง 6 ระบบเหลือ Module/ScreenGui เดียว** (`DisplayOrder = 65`) รองรับประเภท `Success` (ไอคอน `Check` เขียว), `Info` (ฟ้า), `Warning` (ส้ม), `Error` (แดง), `Gift` (`gift_icon_*`) — จัดคิวแสดงทีละใบ ไม่ทับกันและไม่ชน `TimerCard`<br>• **Emoji ที่ต้องลบ:** ลบ `🎁` ใน `GiftToastUI` | วาง **บนกลางใต้ Safe Inset** กว้างสูงสุด `70%` จอ, `Active = false` (ไม่บังการแตะฟาร์ม), ตัดบรรทัดไม่เกิน 2 บรรทัดแล้วหายเอง |
| **`SYS-04`** Offline Progress Toast (`OfflineProgressToast`)<br>*Source:* `StarterPlayerScripts.UI.OfflineProgressToast` (`src/Client/UI/OfflineProgressToast.client.lua`) | **Rich Toast Card (Routed via `ToastSystem`)** | `toast_banner` (ขนาดสูง 2 บรรทัด), `tray_inset_parchment` | แบนเนอร์ต้อนรับหลังกลับเข้าเกม (`>= 60 วินาที` สูงสุด 48 ชม.) แสดงเวลาออฟไลน์, หมูที่โตขึ้น, ลูกหมูที่เกิด — ส่งผ่านคิว `ToastSystem` เพื่อไม่ชนกับ Toast อื่น<br>• **Emoji ที่ต้องลบ:** แทน `🐷` ด้วย `PigMascot` (`72375409549900`) | กว้างสูงสุด `min(82% W, 420px)` บนกลางจอ อ่านชัด 2 บรรทัด กดแตะเพื่อปิดได้ทันที |
| **`SYS-05`** Pig Birth Notice (`PigBirthNotice`)<br>*Source:* **Studio-only** (`PigInspectController` / breeding client) | **Rich Celebratory Toast (Routed via `ToastSystem`)** | `toast_banner`, `card_frame_*` (ไอคอนย่อความหายาก) | แบนเนอร์ฉลองลูกหมูแรกเกิด (แสดงไอคอนสายพันธุ์ + ป้ายระดับความหายาก + ชื่อสายพันธุ์) ส่งเข้าคิว `ToastSystem` เพื่อเลิกชน `HUD-06` `TimerCard` | กว้าง `<= 78%` บนกลางจอ แตะเพื่อกระโดดไปดูลูกหมูได้ทันที |
| **`SYS-06`** Farm Level Floating FX (`FarmLevelFX`: `ExpPopup`, `LevelUpPopup`)<br>*Source:* `StarterPlayerScripts.UI.FarmLevelUI` (`src/Client/UI/FarmLevelUI.client.lua`) | **Floating FX & Level-Up Celebration Overlay** | `header_ribbon_gold`, `modal_frame_dialog` (Level-Up Card), `hud_currency_pill` (`+N EXP` pill) | ลอย `+N EXP` กะทัดรัดใกล้แถบเลเวล + การ์ดฉลอง Level Up แสดงเลเวลใหม่, ฉายาใหม่, รางวัลเหรียญ/หีบ — *ปลอด Emoji 100% อยู่แล้ว* | `LevelUpPopup` จัดกึ่งกลาง `ModalSafeBox` ไม่กินพื้นที่เกิน `80%` จอ แตะที่ใดก็ได้เพื่อปิดต่อได้ไว |
| **`SYS-07`** Admin Broadcast & Reboot Overlay (`AdminAnnouncementUI`)<br>*Source:* `StarterPlayerScripts.UI.AdminAnnouncementUI` (`src/Client/UI/AdminAnnouncementUI.client.lua`) | **System Alert Banner & Holding Screen (`DisplayOrder = 70`)** | `toast_banner` (Broadcast/Reboot), `modal_frame_dialog` (Holding Server Card), `header_ribbon_banner_sm` | ปรับจากสีไม้เข้มเก่ามาใช้กรอบ Kit ธีมกลาง (Broadcast = ขอบไม้+ริบบิ้นทอง, Reboot 10s = แบนเนอร์แดง, Holding Server = การ์ดกลางจอ + ฉากมืด `ScreenInsets.None`)<br>• **Emoji ที่ต้องลบ:** แทน `📢 ⚠` ด้วยสติกเกอร์ `icon_megaphone` และ `Warning` | แบนเนอร์ Broadcast กว้าง `<= 88%` บนกลางจอ ไม่ล้นขอบ; Holding Card ปรับด้วย `UIScale` อ่านชัดทั้งแนวนอนและแนวตั้ง |
| **`SYS-08`** Roblox Leaderstats (`leaderstats.Money`)<br>*Source:* `ChristmasEventServer.server.luau` | **Roblox CoreGui (Read-Only Native)** | *(CoreGui — ไม่สามารถใส่ Blank PNG ได้)* | แสดงคอลัมน์ `Money` สะท้อนค่า `Coins` บน PlayerList มาตรฐานของ Roblox (คงไว้ตามเดิม ตรวจสอบว่าไม่แสดง Emoji ในชื่อคอลัมน์) | จัดการอัตโนมัติโดย Roblox CoreGui (ซ่อนพับได้บนมือถือ) |

---

### หมวดที่ 7: World-Space BillboardGuis & SurfaceGuis (10 รายการ: `WLD-01` – `WLD-10`)

| ID & ชื่อเมนู (EN / TH) + แหล่งที่มา | Layout Archetype ใหม่ | Blank Frame Pieces ที่ใช้ | รายละเอียดโครงสร้างหน้าจอ & การกำจัด Emoji | พฤติกรรมบนมือถือ (Mobile Responsive) |
|---|---|---|---|---|
| **`WLD-01`** Pig Overhead Stage, Growth & Pregnancy Badges<br>*Source:* `PigCareHUD.client.lua` | **World Billboard (Cozy Compact Pill)** | `hud_currency_pill` (พื้นหลังการ์ดหัวหมู), `progress_bar_track`, `progress_bar_fill_white` | ป้ายลอยเหนือหัว `FarmPig` แสดงระยะเติบโต, หลอด Growth, ไอคอนสถานะ/ความต้องการ และการ์ดตั้งครรภ์ (`99411558621363`) — *ปลอด Emoji 100% อยู่แล้ว* | จำกัด `MaxDistance` (`45–60 studs`) เพื่อไม่ให้ป้ายเต็มจอบนมือถือจอเล็ก และใช้ `Size` แบบ Studs ผสม `UISizeConstraint` ให้อ่านออกไม่บวม |
| **`WLD-02`** Feeding Gain Floating Numbers<br>*Source:* `src/Server/Feeding/FeedingManager.lua` | **Transient World Billboard** | *(ข้อความตัวเลขลอยพร้อม `UIStroke` `#3A1E0C` + ไอคอนสติกเกอร์ขนาดเล็ก)* | ตัวเลขลอยขึ้น 1.9 วิเมื่อให้อาหาร (`+X.XX kg` สีเขียว + ไอคอนหัวใจสติกเกอร์ `+N ความสุข` สีชมพู) ปรับฟอนต์ให้ตรง `UITheme.Fonts` | ขนาดปานกลางคมชัด ไม่ซ้อนบังหมูทั้งคอกเมื่อให้อาหารพร้อมกันหลายตัว |
| **`WLD-03`** Pig Care Floating Reactions<br>*Source:* `Controllers.CareAnimationController` (**Studio-only**) | **Transient World Icon Billboard** | *(ใช้ไอคอนสติกเกอร์หัวใจ/ยา/ดาวจาก `assets/ui/`)* | ไอคอนสติกเกอร์ลอยขึ้นเมื่อลูบ/รักษา/ส่งกำลังใจ ตรวจสอบให้ทุกไอคอนเป็นสไตล์ Cozy Valley ขอบครีมเดียวกัน | คงขนาดพอเหมาะบนจอเล็ก ไม่รบกวนการแตะเลือกหมู |
| **`WLD-04`** Player VIP Overhead Crest<br>*Source:* `src/Server/Services/PlayerService.lua` + `GameHUD` | **World Overhead Crest** | `icon_vip_overhead` (`118836294020809`) + `icon_sparkle_fx` | ตราสัญลักษณ์ VIP เหนือหัวผู้เล่นที่มี `Pass_VIPFarmPass` + แอนิเมชัน `PulseScale` — *เปลี่ยนตัวอักษร `✦` ให้เป็นภาพ `icon_sparkle_fx` เพื่อความคมชัดเท่ากันทุกเครื่อง* | ตั้ง `MaxDistance` เหมาะสม ไม่บังป้ายชื่อหรือ UI มือถือ |
| **`WLD-05`** Farm Gate Plaque & Owner Like Sign<br>*Source:* `FarmSignController` (**Studio-only**) on `Farm 1..6` | **World SurfaceGui Signboard** | `modal_frame_dialog` (พื้นป้ายไม้), `header_ribbon_banner_sm`, `btn_action_red` หรือ `btn_action_white` (ย้อมชมพูสำหรับปุ่มไลค์) | ป้ายซุ้มประตู `GateFarmPlaque` (`<Name>'s Farm`) + ป้าย `OwnershipDisplay` แสดง AvatarHeadShot, ฉายาเจ้าของฟาร์ม, ปุ่มกดไลค์<br>• **Emoji ที่ต้องลบ:** แทน `❤️` ใน `"❤️ กดไลค์ฟาร์มนี้ • N"` ด้วยไอคอนสติกเกอร์ `Heart` จาก `coop_booth/` | ใช้ฟอนต์ใหญ่หนา `TextScaled` + `Padding` ชัดเจน อ่านออกได้ตั้งแต่ระยะเดินผ่านบนจอมือถือ |
| **`WLD-06`** Co-op Booth Signboard & Live Status Billboard<br>*Source:* `src/Server/World/BuildCoopBooth.lua` + `CoopBoothService.lua` | **World SurfaceGui + Live Billboard** | `header_ribbon_banner_sm`, `hud_currency_pill` | ป้ายซุ้ม `SignGui` (`ซุ้มยืมพ่อแม่พันธุ์` + ไอคอนหัวใจ, ย้อมสีขอบตาม Tier เงิน/ทอง) + `BillboardGui` สถานะเปิดซุ้ม/ราคาค่าเช่า — *ปลอด Emoji 100% อยู่แล้ว* | แสดง `BillboardGui` เฉพาะเมื่อเปิดซุ้มและอยู่ในระยะ `<= 55 studs` เพื่อลดความรกบนจอมือถือ |
| **`WLD-07`** Plaza Santa Event Notice Board<br>*Source:* `src/Client/Events/EventBoardDisplay.client.luau` | **World Event SurfaceGui** | `modal_frame_main` (พื้นป้ายไม้), `header_ribbon_gold`, `tray_inset_parchment` | ป้ายประกาศกิจกรรม Santa Sleigh กลางลาน Plaza (`EventBoard_Header` & `EventBoard_Screen`) + นาฬิกาหมุน<br>• **Emoji ที่ต้องลบ:** แทน `🎅` ด้วยไอคอนสติกเกอร์ `icon_santa_hat` / `t_ui_santa_event_icon` | ข้อความตัวใหญ่คอนทราสต์สูง อ่านชัดเมื่อเดินเข้าใกล้บนมือถือ |
| **`WLD-08`** Plaza Weekly Leaderboard Board<br>*Source:* `LeaderboardService.UpdatePlazaBoard` (Studio) | **World Leaderboard SurfaceGui** | `modal_frame_main`, `header_ribbon_gold`, `tray_inset_parchment` (3 คอลัมน์) | ป้ายอันดับรายสัปดาห์ 3 คอลัมน์ (`WeeklyFarmValue`, `WeeklyFactory`, `WeeklyLikes` อันดับ 1–10) ปรับพื้นหลังและหัวคอลัมน์ให้ใช้เฟรม Kit ไม้-ครีม-ทอง แทนกรอบเรียบ | จัดลำดับตัวอักษรขนาดใหญ่ (10 แถวพอดีไม่เบียด) พร้อม `ProximityPrompt` กดเปิด `PROG-03` อ่านละเอียดบนมือถือ |
| **`WLD-09`** Plaza Stall Signs & NPC Nameplates<br>*Source:* `CommunityPlaza` (`SM_PlazaMarketStall`, `VillageNPCs`) | **World Stall SurfaceGui & NPC Nameplate** | `header_ribbon_banner_sm` (ป้ายร้าน), `hud_currency_pill` (ป้ายชื่อ NPC 7 ตัว) | ป้ายซุ้มร้านค้า (`MARKET`, `SNACKS`, `COMING SOON`, `SUPPLIES`) + ป้ายชื่อ NPC 7 ตัว (`FarmerBen`, `Lily`, `Poppy`, `Pippa`, `Mayor Hogwood`, `Mr. Celebration`, `MerryTheElf`) ใช้พื้นไม้-ครีมและฟอนต์กลางชุดเดียวกัน | ป้ายชื่อ NPC จำกัด `MaxDistance = 45 studs` และใช้ `LightInfluence = 0` ให้อ่านออกทั้งกลางวัน/กลางคืนบนมือถือ |
| **`WLD-10`** Candy Cane Pickup Popup<br>*Source:* `src/Client/Events/ChristmasEventClient.client.luau` | **Transient World Pickup Billboard** | *(ไอคอน `icon_candycane` + ตัวเลข `+N` พร้อม `UIStroke`)* | ป๊อปอัปลอยขึ้นเมื่อเก็บกล่องของขวัญ Candy Cane<br>• **Emoji ที่ต้องลบ:** แทน `"+N 🍬"` ด้วย `ImageLabel (icon_candycane)` + `TextLabel ("+N")` | กะทัดรัด ชัดเจน และหายไปภายใน ~1.2 วิ |

---

### หมวดที่ 8: Admin & Developer Tools (2 รายการ: `ADM-01` – `ADM-02`)

| ID & ชื่อเมนู (EN / TH) + แหล่งที่มา | Layout Archetype ใหม่ | Blank Frame Pieces ที่ใช้ | รายละเอียดโครงสร้างหน้าจอ & การกำจัด Emoji | พฤติกรรมบนมือถือ (Mobile Responsive) |
|---|---|---|---|---|
| **`ADM-01`** Admin Control Panel (`AdminConsoleUI`)<br>*Source:* `StarterPlayerScripts.UI.AdminConsoleUI` (`src/Client/UI/AdminConsoleUI.client.lua`) | **Sidebar-Tab Admin Workbench (Unified Cozy Valley Frame)** | `modal_frame_main`, `modal_frame_dialog` (Player Picker & Reboot Confirm), `header_ribbon_gold`, `btn_close_red`, `tab_active_gold`, `tab_inactive_blue`, `tray_inset_parchment`, `input_search_bar`, `btn_action_green/gold/blue/red/disabled` | • **ปรับจากพื้นไม้สีเข้ม (`60,34,16`)** มาใช้ `modal_frame_main` ธีมกลางเดียวกันทั้งเกม (ใช้สี `header_ribbon_gold` + ตรา Admin แยกเอกลักษณ์)<br>• 6 แท็บด้านซ้าย (`Players`, `Pig Spawner`, `Economy & Items`, `Event Controls`, `Server Settings`, `Command Logs`), Player Picker, Broadcast Box, Reboot Confirm, Footer สถานะเซิร์ฟเวอร์/FPS/Ping; ซ่อน/ตัดปุ่มที่ยังไม่ Implement ออก<br>• **Emoji ที่ต้องลบ (11 ตัว):** แทน `⛔ ✕ ⏳ ✓ ⚠ ☑ ☐ ♂ ♀ ★ ⚡` ทั้งหมดด้วยไอคอนสติกเกอร์ (`admin_console/icons/`, `coop_booth/`, `kit_icons/`, `checkbox_*.png`) | บน `PhoneWide`/`PhoneCompact` ยุบ Sidebar 6 แท็บด้านซ้ายเป็น **แถบแท็บเลื่อนแนวนอนด้านบน** เพื่อให้พื้นที่จัดการคำสั่งกว้างเต็ม 100%, ปุ่มคำสั่งขั้นต่ำ `44×44px` |
| **`ADM-02`** Legacy Admin Modal (`RewardsAndAdminUI.AdminModal`)<br>*Source:* `StarterPlayerScripts.UI.RewardsAndAdminUI` (**Studio-only**) | **Retired / Delete** | *(ไม่มี — ลบออก)* | ปิดใช้งานอยู่แล้ว (`USE_LEGACY_ADMIN_PANEL = false`) — ลบโค้ดและอินสแตนซ์ทิ้งทั้งหมดใน Phase 4 เมื่อปรับ `RewardsAndAdminUI` | ไม่ใช้งาน (ถูกลบออก) |

---

## 7. ร่างกฎธีมถาวรสำหรับ `GEMINI.md` (Draft Permanent UI Theme & Responsive Rule — Pending User Confirmation)

> **หมายเหตุ:** ข้อความด้านล่างเป็น **ร่างกฎ (Draft)** เท่านั้น **ยังไม่ได้เขียนลงใน `GEMINI.md`** จะนำไปแทนที่ Rule 3 เดิมใน `GEMINI.md` ก็ต่อเมื่อผู้ใช้ยืนยันธีม (Option A หรือ Option B) เรียบร้อยแล้ว

```markdown
## 3. UI Architecture, Blank-Frame Kit, Unified Theme & Mobile-First Rule

Every UI screen, modal, HUD element, toast, dialog, or world signboard created or updated in this repository **MUST** follow these standards:

1. **External Blank-Frame 9-Slice Kit Only (No Raw Programmatic Modal Boxes)**:
   - Never build new modals, dialogs, tabs, cards, or HUD pills using raw plain Roblox `Frame` + `UICorner` + `UIStroke` alone.
   - Always build UI through the centralized modules **`ReplicatedStorage.Shared.UI.UITheme`**, **`UIFactory`**, and **`ResponsiveLayout`**, backed by transparent zero-text Blank PNG assets (`<= 1024×1024 px`) under `assets/ui/kit/` with verified `ScaleType.Slice` (`SliceCenter` + adaptive `SliceScale`) or `ScaleType.Fit`.
   - Maintain the 3-layer elevation grammar across every modal: Layer 0 Dimmer (`ScreenInsets.None`) -> Layer 1 Outer Frame (`modal_frame_*`) + Overhanging `header_ribbon_gold` + Overhanging `btn_close_red` inside `ModalSafeBox` -> Layer 2 Gold Active / Sky-Blue Inactive Tabs + `tray_inset_parchment` -> Layer 3 Rarity Cards & 2.5D Action CTAs.

2. **Consistent Unified Theme — Cozy Valley Crafted Farm RPG** *(Option A; update tokens here if Option B Midnight is chosen)*:
   - **Ink Outline**: `#3A1E0C` (`RGB(58, 30, 12)`) | **Outer Wood Bezel**: `#9C5626 -> #7A3E18` + Gold Trim `#F4C144`.
   - **Modal Canvas (L1)**: `#FFF6E0 -> #F6E6C6` | **Inset Trays (L2)**: `#E8D1A7` (stroke `#B8844E`) | **Cards (L3)**: `#FFFDF7`.
   - **Header Ribbon / Active Tab**: Honey Gold `#F8BA3A -> #E28520` | **Inactive Tab / Secondary CTA**: Sky Blue `#52AEE8 -> #2E83C9`.
   - **Confirm/Buy CTA**: Meadow Green `#5AC447 -> #369629` | **Close/Destructive/Notif Pip**: Coral Red `#EB4D55 -> #C42B35` | **Disabled**: Warm Stone `#B6A693 -> #91816E`.
   - **Text**: Primary `#482610`, Secondary `#845630`, On-CTA `#FFFDF5` (`2px` `#3A1E0C` stroke on headers/buttons only; never stroke small body text).
   - **Typography (Thai-Safe)**: Use Thai-complete `FontFace` (never deprecated `Gotham` or Thai-incomplete `FredokaOne`). Enforce `UITextSizeConstraint (MinTextSize = 11)` + `>= 20%` vertical padding so stacked Thai vowels/tone marks never clip.

3. **Zero Emoji Policy — Custom Sticker Icons Only**:
   - Never put any Unicode emoji or dingbat (`🐷 🧬 💰 ⚡ ⏳ 🔔 🎉 ✅ ⭐ ♂ ♀ ✓ ✕ 🎁 🍬 🎅 🎄 🔥 ❤️ 📢 ⚠ ☑ ☐ ⛔ …`) in any in-game GUI, toast, billboard, SurfaceGui, or system message.
   - Reuse uploaded Cozy Valley sticker packs (`assets/ui/icons/`, `coop_booth/`, `farm_level/`, `rarity_badges/`, `admin_console/icons/`, `food_icons/`, `kit_icons/`) via `ImageLabel`/`ImageButton` + `rbxassetid://`, and record every new Asset ID in the dated Hand-off log.

4. **Mobile-First Responsive & Safe-Zone Engineering**:
   - Split `ScreenInsets`: Interactive HUD/Modals/Toasts use `Enum.ScreenInsets.CoreUISafeInsets` (`ClipToDeviceSafeArea = true`); full-screen dimmers/loading screens use `Enum.ScreenInsets.None`.
   - **Mobile No-Go Zones (`TouchEnabled == true`)**: Strictly ZERO clickable HUD buttons in Bottom-Left (`DynamicThumbstick`: `0–28% W × 0–42% H`) and Bottom-Right (`JumpButton`: `0–26% W × 0–38% H`).
   - **Zero-Clip Borders & Overhangs**: Wrap every modal in `ModalSafeBox` (`24px` top / `16px` right overhang reserve), scale `SliceScale` (`0.55–0.60` Phone, `0.75–0.80` Tablet, `0.90–1.00` Desktop), enforce `UIPadding` inside every `ScrollingFrame` (`8px` L/T/B, `14–16px` Right), keep touch targets `>= 44×44` effective screen px (`btn_close_red >= 48×48`), and use Tap-First interactions (Split-View -> Compact 58/42 -> Slide-Over Drawer on `PhoneCompact`).

5. **Mandatory 4-Viewport Studio Emulator QA Gate**:
   - Before marking any UI change done, visually verify (`screen_capture`) across all 4 Roblox Studio Device Emulator profiles: **iPhone SE (`667×375`)**, **iPhone 14 Pro / 15 (`844×390` or `932×430`)**, **iPad (`1024×768`)**, and **Desktop (`1920×1080` & `1280×720`)**. Zero clipped borders/overhangs, zero `TouchGui` overlap, zero clipped Thai marks, zero emoji.
```

---

## 8. แผนการทำงานเป็นเฟส (Phased Rollout Roadmap) & รายการคำถามให้ User ยืนยัน

### 8.1 แผนการทำงานเป็นเฟส (Phased Rollout Roadmap)

| เฟส | เป้าหมายหลัก | ขอบเขตงาน & สิ่งส่งมอบ | ด่านตรวจ QA |
|---|---|---|---|
| **Phase 0: Approval & Sync** | ยืนยันดีไซน์ + ซิงก์สคริปต์ Studio | 1. ผู้ใช้ยืนยันรายการในหัวข้อ 8.2<br>2. อัปเดต `GEMINI.md` Rule 3 เป็นกฎถาวร<br>3. ดึงโค้ด Studio-only 6 ตัว + `GameHUD` v703 มา Sync ลง `src/` เป็น Baseline ก่อนแก้ไข | ตรวจ Git diff สะอาดและรันใน Studio ผ่าน 100% |
| **Phase 1: Blank UI Kit & Foundation** | สร้าง Asset Kit จริง + สร้างแกนกลางโค้ด | 1. Export **27+ Blank PNGs** (`<= 1024px` โปร่งใส) จาก Vector Library ลง `assets/ui/kit/` + สร้าง **9+ Sticker Icons** แทน Emoji ที่เหลือลง `assets/ui/kit_icons/`<br>2. อัปโหลดทั้งหมดขึ้น Roblox และบันทึก Asset IDs<br>3. สร้าง `ReplicatedStorage.Shared.UI.{UITheme, UIFactory, ResponsiveLayout, ToastSystem}` | ทดสอบ Sandbox ScreenGym เช็ก `SliceCenter` + `SliceScale` + ภาษาไทยบน 4 Viewports |
| **Phase 2: HUD, LayoutGuard & Toasts** | ยกเครื่อง HUD ให้ปลอดภัยบนมือถือ 100% | 1. ปรับ `HUD-01..08` รวม Dock (`Codes`, `Mail`, `Login`, `FarmLevel`) + แก้ชื่อ `BarnCapacityPill`<br>2. ย้ายระบบแจ้งเตือน `SYS-03` (6 ตัว), `SYS-04`, `SYS-05` เข้า `ToastSystem` ศูนย์กลาง<br>3. เปิดใช้ Mobile No-Go Zones & Collapsible Drawer บน `TouchEnabled` | ผ่าน 4-Viewport Emulator QA (เน้น `Thumbstick`/`JumpButton` clearance) |
| **Phase 3: High-Traffic Core Modals** | ปรับโฉมหน้าจอหลักที่ผู้เล่นใช้บ่อยสุด | 1. ควบรวมและสร้าง `CORE-01` + `CORE-02` (**Pig Roster Split-View + Inspector + 4 Sub-Dialogs**) + `CORE-03` (Breeding Reveal)<br>2. อัปเกรด `PROG-01` (`PiggyCollectionUI` v703) ใส่กรอบ Blank Kit<br>3. ปรับ `SHOP-01` (`PigMarketUI`), `CORE-04` (`Bag`), `CORE-05` (`Trough`), `SOC-01` (`CoopBoothUI`) | ผ่าน 4-Viewport Emulator QA (ตรวจ Drawer mode บน iPhone SE + Zero Emoji) |
| **Phase 4: Economy, Events, World & Admin** | เก็บครบทุกหน้าจอที่เหลือ + ปลดระวางโค้ดเก่า | 1. ปรับ `SHOP-02..05` (ปลด Baked PNG ของ `GiftShopUI` & `CandyCaneShopUI`), `CORE-06..07`, `SOC-02..03`<br>2. ปรับ `PROG-02..06`, `SYS-01..02`, `SYS-06..07`<br>3. ปรับ World Billboards/SurfaceGuis (`WLD-01..10`) กำจัด Emoji ทุกจุด<br>4. ปรับ `ADM-01` (`AdminConsoleUI`) ให้ตรงธีมกลาง + ลบ `ADM-02` ทิ้งถาวร | Full Regression QA ครบทั้ง 49 รายการบน 4 Viewports + อัปเดต Hand-off & Push `DrNeet-DEV` |

---

### 8.2 รายการคำถามให้ผู้ใช้ยืนยันก่อนลงมือ (Confirmation Checklist)

กรุณาตรวจสอบภาพ Concept ทั้ง 3 รูปด้านบนและยืนยันประเด็นต่อไปนี้ เพื่อให้ทีมเริ่ม **Phase 1** ได้ทันที:

1. **เลือกธีมหลักของเกม (Theme Choice):**
   - [ ] **Option A (แนะนำ):** **Cozy Valley Crafted Farm RPG** (กรอบไม้โอ๊ค-คิ้วทอง-พื้นครีมพาร์ชเมนต์ ตามภาพ Concept `01`–`03`, เข้ากับฟาร์มหมู 3D และไอคอนเดิม 170+ ชิ้น)
   - [ ] **Option B:** **Cozy Midnight / Pixel Fantasy** (พื้นกรมท่าเข้ม-ขอบทอง สไตล์ Anime Pixel ต้นฉบับ)
2. **การควบรวมหน้าจอ `MyPigs` (`CORE-01`) + `PigInformation` (`CORE-02`):**
   - [ ] **ยืนยันรวมเป็น Split-View เดียว** (แบบภาพ Concept `02`: เปิดจาก HUD เห็นทั้งตารางซ้ายและ Inspector ขวาในหน้าเดียว; กด `E`/คลิกหมูในโลกยังเปิดตรงหน้า Inspector ตัวนั้นได้ทันที)
3. **การปรับโครงสร้าง HUD บนมือถือ & การแก้ชื่อ `FarmStatsPill`:**
   - [ ] **ยืนยัน** ให้ย้ายปุ่ม Dock ล่างซ้าย/ล่างขวา (รวม `Codes`, `Mail`, `Daily Login`, `Settings`) ขึ้นเป็นแถบกะทัดรัดบนซ้าย + ปุ่ม **"เมนูเพิ่มเติม" (Drawer)** เมื่อเล่นบนมือถือ (`TouchEnabled`) เพื่อไม่ชนจอย/ปุ่มกระโดด และแก้ป้าย `Lv.N • X/Y` เป็น `คอกหมู X/Y • ระดับคอก N`
4. **แนวทางธีมหน้าจอเทศกาล (`SHOP-04` Candy Cane, `HUD-06` Santa Timer, `SYS-01` Loading):**
   - [ ] **ยืนยัน (แนะนำ):** ใช้กรอบ Blank UI Kit ธีมกลางเดียวกัน แต่**เปลี่ยนสีริบบิ้น/แบนเนอร์/ไอเทมด้านในเป็นโทนเทศกาล** (ให้ดูเป็นเกมเดียวกัน ไม่โดดเป็นคนละเกม)
   - [ ] หรือต้องการคงสีเขียวเข้มคริสต์มาสแยกเฉพาะหน้าเทศกาล
5. **การยุบรวมระบบ Toast และปลดระวางโค้ดเก่า:**
   - [ ] **ยืนยัน** ยุบ Toast ทั้ง 6 ระบบ (`SYS-03`) + `SYS-04` + `SYS-05` เข้า **`ToastSystem` ศูนย์กลาง 1 เดียว** และ**ลบ `ADM-02`** (Legacy Admin Modal) ทิ้งถาวร
6. **การปรับปรุง `GEMINI.md` Rule 3:**
   - [ ] **ยืนยัน** ให้บันทึก "ร่างกฎธีมถาวร & Mobile-First QA Gate" (หัวข้อ 7) ลงใน `GEMINI.md` Rule 3 หลังเลือกธีมแล้ว
7. **ฟอนต์ภาษาไทยมาตรฐาน (`FontFace`):**
   - [ ] **แนะนำ:** **Noto Sans Thai** (อ่านง่ายที่สุดบนจอมือถือ 375px สระและวรรณยุกต์ไม่ซ้อนทับ) หรือต้องการใช้ **Prompt / Sarabun** (กรุณาระบุหากมีฟอนต์โปรด)
