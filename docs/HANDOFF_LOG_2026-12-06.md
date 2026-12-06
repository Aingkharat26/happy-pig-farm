# เอกสาร Handoff และประวัติการแก้ไข — Happy Pig Farm (`[BETA TEST] HAPPY PIG FARM`)

- **วันที่**: 2026-12-06
- **Roblox Place**: `[BETA TEST] HAPPY PIG FARM`
  - **Place ID**: `117448148254928`
  - **Studio ID**: `9f3d9e65-a08d-4f0e-a1a2-97ff8fd3a466`
- **สถานะ Studio ปัจจุบัน**: โหมด `Edit` (หยุดโหมด Play หลังทดสอบเรียบร้อยแล้ว)
  > ⚠️ **สถานะการบันทึก**: การแก้ไขทั้งหมดอยู่ใน DataModel โหมด `Edit` ของ Roblox Studio ที่เปิดอยู่ **ยังไม่ได้กด Save ขึ้น Roblox Cloud** (`save_place`) กรุณากด Save (`Ctrl+S` หรือ `File > Save to Roblox`) และ Publish เมื่อพร้อมใช้งานจริง

---

## สรุปการแก้ไขทั้งหมด

### 1. ขยายขนาดฟอนต์ภาษาไทยทุกหน้าให้ใหญ่และอ่านง่ายเทียบเท่า EN
สาเหตุหลักที่ฟอนต์ภาษาไทยเล็กกว่าฝั่ง EN ที่ `TextSize` เท่ากัน เกิดจาก fallback ฟอนต์ไทยใน Roblox เผื่อพื้นที่สระ/วรรณยุกต์ด้านบน–ล่างทำให้ความสูงตัวอักษรเล็กกว่าอักษรละติน (`FredokaOne`/`GothamBlack`) ประมาณ 25–30% รวมถึงหลายหน้าต่างถูกจำกัด `MaxTextSize` ไว้เพียง `11–14px`:

- **`StarterPlayer.StarterPlayerScripts.UI.GameHUD`**:
  - ปรับ `fitText` (`applyFitSize`) ให้บันทึก `_FitMin` / `_FitMax`, คูณ `MaxTextSize` เพิ่ม ~1.22 เท่า (`MinTextSize = min(maxSz, minSz + 1)`) อัตโนมัติเมื่อภาษาเป็น `"th"`, และรีเฟรชทุกป้ายผ่าน `refreshTexts()` เมื่อสลับภาษา TH/EN
  - ขยายขนาดฟอนต์และความสูงการ์ด/ปุ่มใน Persistent HUD (ไอคอนเมนู, `settingsLbl`, `toast`, `visitBar`, `modalTitle`) และทุก Modal (`Upgrade`, `Factory`, `Pigdex`, `Leaderboard`, `Social`, `Gacha`, `Adventure`, `Expedition`/ภารกิจรายวัน, `MyPigs`, `Bag` พร้อมปรับ `cellH = 114` และ `gridWrap = 244`, `Settings`, `RobuxShop`)
- **`StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController`**:
  - ปรับ `fitText` (`applyFitInspect`) เพิ่มตัวคูณ ~1.2 เท่าสำหรับภาษาไทย พร้อมรีเฟรชใน `localize()` และขยายฟอนต์ในหน้า `PigInformation` (`Head`, `Portrait`, `Tabs`, `Actions`, `General`, `Status`, `Stats`, `Genetics`), `SaleDialog`, `BreedDialog`, `RerollDialog`, และ `PigBirthNotice`
- **`StarterPlayer.StarterPlayerScripts.UI.PigCareHUD`**:
  - ขยายขนาดหน้าต่าง `FarmCareStation.Trough` (`520×396` → `560×428`), ขยาย 2×2 `FeedTierGrid` (`CellSize` สูง `80` → `88`), ปรับ `fitText` ให้รองรับการขยายอัตโนมัติในภาษาไทย, และขยายฟอนต์ป้ายลอย `PregText`
- **`StarterPlayer.StarterPlayerScripts.UI.PigMarketUI`**:
  - ปรับ `fitText` (`applyFitMarket`) เพิ่มตัวคูณ ~1.18 เท่าสำหรับภาษาไทย พร้อมรีเฟรชตาม `PigUILanguage` และขยายฟอนต์การ์ดร้านลิลี่
- **`StarterPlayer.StarterPlayerScripts.UI.RewardsAndAdminUI`**:
  - ปรับ `fitText` (`applyFitRew`) เพิ่มตัวคูณ ~1.2 เท่าสำหรับภาษาไทย พร้อมรีเฟรชใน `refreshTexts()` และขยายฟอนต์ใน `MailToast`, แคปชั่นปุ่ม HUD, `RewardsModal`, และ `MailModal` (ขยายความสูงการ์ดจดหมาย `122` → `132`)
- **`StarterPlayer.StarterPlayerScripts.Controllers.NPCInteractionController`**:
  - ขยาย `DialogueCard` (`228` → `244`, กว้างสุด `600`), `Speaker` (`15..24`), `Message` (`14..20`), และตัวเลือกสนทนา `Option1`–`Option4` (`12..19`)
- **`ReplicatedFirst.LoadingScreen`**:
  - ขยายแถบโหลด `BarBg` สูง `38px`, `LoadingDock` กว้างสุด `740px`, ปุ่ม `BtnTH`/`BtnEN` (`120×40px`, `BtnTH` ขนาด `24px`, `BtnEN` ขนาด `19px`), และใช้ `TextScaled` + `UITextSizeConstraint` บน `Status` (`MaxTextSize = 24` ใน TH / `19` ใน EN), `Tip` (`23` / `18`), และ `EnterButton` (`276×56px`, `28` / `23`) พร้อมสลับค่าตามภาษาใน `applyLanguage()`
- **`ReplicatedStorage.Shared.Modules.PigBreedingAnimationUI`**:
  - เพิ่มตัวคูณขยายภาษาไทย ~1.2 เท่าใน `fitText` และขยับเพดานฟอนต์บนการ์ดพ่อแม่พันธุ์, คำบรรยาย, และปุ่มปิด

---

### 2. แก้ปัญหาฟอนต์ไทยบางทั่วทั้งเกม + ปรับแถบแนะนำผู้เล่นใหม่ (`TutorialController`)
จากการทดสอบแสดงผลจริงใน Studio พบว่า **`Enum.Font.GothamBold`** และ **`Enum.Font.GothamBlack`** เท่านั้นที่แสดงฟอนต์ไทยแบบ **ตัวหนา** ส่วน `FredokaOne`, `BuilderSansBold`, `BuilderSansExtraBold`, `BuilderSansMedium`, `Gotham`, และ `GothamMedium` จะแสดงผลเป็นฟอนต์ไทย **แบบบาง (Regular)** ทั้งหมด:

- **`StarterPlayer.StarterPlayerScripts.Controllers.TutorialController`**:
  - เปลี่ยน `descLbl` จาก `Gotham` และ `skipBtn` จาก `GothamMedium` เป็น **`GothamBold`** (เมื่อเป็นภาษาไทย) และหัวข้อ `titleLbl` เป็น **`GothamBlack`**, ขยายขนาดการ์ด (`600×110px`), ขยายปุ่ม `ข้าม` (`74×30px`) และ `ถัดไป` (`96×30px`) ด้วย `TextScaled` (`13..18px`) และ `descLbl` (`13..19px`)
  - ปรับตำแหน่งแบนเนอร์เป็น `Y = 14` และลด `DisplayOrder` จาก `22` → `15` เพื่อให้อยู่หลังหน้าต่าง Modal (`DisplayOrder >= 22`) ไม่ซ้อนทับหัวข้อหน้าต่างเวลาเปิดเมนู
- **เพิ่ม `applyLangFont` + `DescendantAdded` ในสคริปต์ UI หลัก** (`GameHUD`, `RewardsAndAdminUI`, `PigMarketUI`, `PigCareHUD`):
  - เก็บฟอนต์ EN เดิมไว้ใน `_EnFont` แล้วสลับทุก `TextLabel` / `TextButton` / `TextBox` เป็น `GothamBold` (หรือ `GothamBlack` สำหรับหัวข้อ/ชื่อปุ่มที่กำหนด `_ThFont = "GothamBlack"`) อัตโนมัติเมื่อใช้ภาษาไทย และคืนฟอนต์ EN เดิม (`FredokaOne` / `BuilderSans*`) ทันทีเมื่อสลับเป็น EN
- **ลดความหนาเส้นขอบดำบนปุ่ม (`TextOutline`)**:
  - ปรับเส้นขอบข้อความ (`ApplyStrokeMode.Contextual`) บน `makeBtn` ใน `GameHUD` (`0.85` → `0.6`, `Transparency = 0.48`) และ `RewardsAndAdminUI` (`1.6` → `0.6`, `Transparency = 0.48`) เพื่อไม่ให้ขอบดำกินเนื้อตัวอักษรไทยสีขาว
- **เพิ่มเติม**:
  - `NPCInteractionController`: สลับ `Speaker`, `Message`, และปุ่มตัวเลือกเป็น `GothamBlack` / `GothamBold` ในภาษาไทย (`renderDialogue()`)
  - `LoadingScreen`: ตั้ง `BtnTH` เป็น `GothamBlack`, และสลับ `Status`, `Tip`, `EnterButton` เป็น `GothamBold`/`GothamBlack` ในภาษาไทย
  - `PigInspectController`: แก้จุดที่เหลือใน `GenePanel` (`FredokaOne`/`GothamMedium` → `GothamBold`)

---

### 3. นำคำว่า `Co-op` ออกจากเมนูเพื่อน และแก้ปัญหาปุ่มล้นกรอบในหน้า `ปาร์ตี้สำรวจ`
- **`ReplicatedStorage.Shared.Config.Localization`**:
  - `NavSocial`: `"เพื่อน/Co-op"` → **`"เพื่อน"`**
  - `SocialTitle`: `"สังคม Co-op & เยี่ยมฟาร์มเพื่อน"` → **`"เพื่อน • เยี่ยมฟาร์ม & ปาร์ตี้ล่าบอส"`** (`Friends, Party & World Boss` ใน EN)
  - `NoLogsYet`: `"ยังไม่มีประวัติการช่วยเหลือหรือการป่วน"` → **`"ยังไม่มีประวัติการช่วยเหลือเพื่อนในตอนนี้"`** (ให้สอดคล้องกับโหมดฟาร์มสงบ)
  - `Tip3`: เปลี่ยน `"รวมทีม Co-op ล่า World Boss"` → **`"รวมทีมปาร์ตี้ล่า World Boss"`**
- **`ReplicatedStorage.Shared.Config.CoopConfig`**:
  - `COOP_MEADOW`: `"ทุ่งหญ้าพันธมิตร Co-op"` → **`"ทุ่งหญ้าพันธมิตร"`** (`Harmony Meadow Raid` ใน EN)
  - `COOP_SKY_SHRINE`: `"วิหารเมฆา Co-op"` → **`"วิหารเมฆา"`**
- **`StarterPlayer.StarterPlayerScripts.UI.GameHUD` (`openSocial`, `makeBtn`)**:
  - ปรับแท็บในเมนูเพื่อนเป็น `"เยี่ยมฟาร์มเพื่อน"` | **`"ปาร์ตี้สำรวจ"`** (`Party Raid`) | `"บอสประจำโลก"`, ลบคำว่า `Co-op` ออกจากปุ่มสร้างห้อง, สถานะ, โบนัสทีม, ปุ่มเข้าร่วม, และ Toast ทั้งหมด พร้อมแปลคำที่ค้างเป็นภาษาอังกฤษในหน้าทั้ง 3 แท็บ (สถานะหมูเพื่อน, คูลดาวน์/เลือกทีมบอส, สถานะห้องปาร์ตี้) และเพิ่มการ์ดแจ้งเตือนเมื่อยังไม่มีห้องออนไลน์
  - เพิ่มพารามิเตอร์ `hoverScale` ใน `makeBtn` เพื่อใช้การขยายแบบพอดี (`1.015`–`1.02`) กับแท็บและปุ่มแนวกว้าง
  - จัด Layout หน้า **`ปาร์ตี้สำรวจ`**: ขยาย `SocialTabs` (`56px`, padding `6px`, ระยะห่าง `10px`), เพิ่ม `tabGap`, ขยายการ์ด `hero` (`124px`, ขอบ `14/12px`, ช่องว่างปุ่มโซน `12px`), และจัดกึ่งกลางปุ่ม `CreateCoop` (`AnchorPoint = 0.5, 0`, กว้าง `1, -28`, `hoverScale = 1.015`) ไม่ให้ขยายล้นขอบเมื่อชี้เมาส์

---

## บันทึกผลการทดสอบ (Playtest ใน Roblox Studio — `Client` DataModel)
1. **การขยายขนาดฟอนต์และการสลับภาษา (TH / EN)**:
   - เปิดตรวจหน้าจอจริงพร้อมเช็ก `TextFits` / `TextBounds` เทียบกรอบแม่ (`Clipped = 0`) และถ่ายภาพหน้าจอ (`screen_capture`) สำหรับ `HappyPigLoadingScreen`, HUD หลัก, `Leaderboard`, `Bag`, `Upgrade` / `Factory`, `Pigdex`, `Adventure` / `Expedition`, `RobuxShop`, `MyPigs`, `Social`, `Settings`, `RewardsModal`, `MailModal`, และ `PigInformation` (`General` / `Genetics`) รวมถึงทดสอบสลับภาษา TH ⇄ EN บน `PigInformation` และ `Bag` (`Clipped = 0` ทั้งสองภาษา)
2. **การตัดคำว่า `Co-op` และแก้ปุ่มล้นตอน Hover บนหน้า `ปาร์ตี้สำรวจ`**:
   - ตรวจ HUD ปุ่ม `เพื่อน` และทั้ง 3 แท็บในหน้า `Social` หลังแก้ครั้งล่าสุด: `Clipped = 0`, `HasCoop = false`
   - ทดสอบเลื่อนเมาส์ชี้บนปุ่ม `CreateCoop` ขณะขยายเต็มที่ (`UIScale = 1.015`): ขอบปุ่มอยู่ภายในกรอบการ์ดสีเขียวทั้งสองฝั่ง (`cbX = 259.2..1048.8` ภายใน `heroX = 251.0..1057.0`) ไม่ล้นและไม่ซ้อนทับ
3. **การตรวจความหนาฟอนต์ไทยและแถบ `TutorialBanner`**:
   - ตรวจหลังอัปเกรด `GothamBold` / `GothamBlack` บน `HappyPigLoadingScreen`, `FarmerBenTutorial`, HUD หลัก, `Social` (แท็บ 1 และ 2), และ `Bag`: พบ `ThinThaiCount = 0`, `Clipped = 0`, แถบ Tutorial อยู่ด้านหลัง Modal ไม่บังหัวข้อ, และ `get_console_output` ไม่มี error
   - *หมายเหตุ*: ป๊อปอัปเฉพาะจุด (`PigCareHUD`, `PigMarketUI`, `NPCInteractionController`, `PigBreedingAnimationUI`) ได้ปรับโค้ดชุดเดียวกันเรียบร้อยแล้ว แต่ยังไม่ได้เปิดทริกเกอร์เฉพาะฉากระหว่าง Playtest รอบล่าสุด

---

## รายชื่อสคริปต์ที่แก้ไขทั้งหมด
- `StarterPlayer.StarterPlayerScripts.UI.GameHUD` (`LocalScript`)
- `StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController` (`ModuleScript`)
- `StarterPlayer.StarterPlayerScripts.Controllers.TutorialController` (`ModuleScript`)
- `StarterPlayer.StarterPlayerScripts.Controllers.NPCInteractionController` (`ModuleScript`)
- `StarterPlayer.StarterPlayerScripts.UI.PigCareHUD` (`LocalScript`)
- `StarterPlayer.StarterPlayerScripts.UI.PigMarketUI` (`LocalScript`)
- `StarterPlayer.StarterPlayerScripts.UI.RewardsAndAdminUI` (`LocalScript`)
- `ReplicatedFirst.LoadingScreen` (`LocalScript`)
- `ReplicatedStorage.Shared.Config.Localization` (`ModuleScript`)
- `ReplicatedStorage.Shared.Config.CoopConfig` (`ModuleScript`)
- `ReplicatedStorage.Shared.Modules.PigBreedingAnimationUI` (`ModuleScript`)
