# Hand-off: ปรับปรุง UI ล็อกอินรายวัน 7 วัน (Cozy Valley + Responsive Mobile) & ตรวจโค้ด UI Repo — 2026-12-15

## 1. สถานะ Roblox Studio & Repo
- **Place ID:** `117448148254928` (`[BETA TEST] Happy Pig Farm`)
- **Branch:** `DrNeet-DEV`
- **สถานะ Studio:** ยังไม่ได้เชื่อมต่อ Roblox Studio MCP ใน Antigravity (`mcp_config.json` ว่างเปล่า) จึงเป็นการปรับและตรวจสอบโค้ดฝั่ง **Git Repo** + สร้าง **HTML Interactive Preview** (ยังไม่ได้ซิงก์เข้า Studio หรือถ่ายภาพ `screen_capture` ใน Studio Play mode)

## 2. สิ่งที่เปลี่ยนแปลง (`src/Client/UI/NewSystemsUI.client.lua`)
1. **รวมแพตช์ HUD Tile เวอร์ชัน Studio v574 เข้า Repo:**
   - นำ `OrdersTile` ออกจากแถบ HUD (`LoginOrdersRow` คงชื่อเดิมไว้เพื่อให้ `HudLayoutGuard` ซ่อน/หลบได้ถูกต้อง — ออร์เดอร์ลูกค้ายังเปิดผ่าน `NPCOrderBoardPrompt` ใน Plaza ได้ตามเดิม)
   - ย้าย `LoginTile` ไปที่ `x=88` ข้างปุ่ม `จดหมาย` (`RewardsAndAdminUI.CodesAndMailRow`) พร้อมซิงก์ `UIScale` (`FitScale`) และ `Position` กับ `HappyPigGameHUD.LeftIconMenu` (มี fallback ปลอดภัย)
   - เพิ่มพื้นหลัง `UIGradient` + แถบเงา `Sheen` + เอฟเฟกต์กดปุ่มยุบ + `UITextSizeConstraint` (`13..22` ภาษาไทย / `12..18` ภาษาอังกฤษ) + ขอบตัวอักษรสีขาว `Thickness = 2.6`

2. **ปรับโฉมหน้าต่างล็อกอินรายวัน 7 วัน (Cozy Valley Theme + Responsive Mobile):**
   - **ธีม Cozy Valley (`GEMINI.md` Rule 3):** พื้นหลังครีมอบอุ่นไล่สี `RGB(255,246,224)` → `RGB(246,230,198)` ขอบไม้ `RGB(132,74,34)`, แถบหัวส้มน้ำผึ้ง `RGB(246,174,52)` → `RGB(224,128,32)` พร้อมป้ายนับสตรีค (`🔥 X/7`) และปุ่มปิดสีแดง `RGB(224,68,76)`
   - **ปรับขนาดอัตโนมัติ (`fitWindowToScreen` + `UIScale`):** คำนวณจาก `screen.AbsoluteSize` (หัก Topbar inset แล้ว)
     - **Desktop (`1920x1080`) / iPad (`1024x768`):** `k = 1.0` (`860x560`) แสดงกริด `3×2` (วันที่ 1–6) ทางซ้าย + การ์ดใหญ่ **Day 7 Grand Reward** ทางขวา
     - **Landscape Phone (`844x390`, `800x360`, `667x375`):** `k ≈ 0.632–0.693` (`860x440` logical) แสดงครบทั้งหน้าจอไม่มีตัวหนังสือ/ขอบโดนตัด
     - **Portrait / Narrow (`390x844`, `availW < 540`):** สลับเป็น `ScrollingFrame` 2 คอลัมน์ (วันที่ 1–6) + การ์ด Day 7 เต็มความกว้าง พร้อม `UIPadding` (`8/8/8/14`) กัน `UIStroke` โดนตัดขอบ + หัวข้อ/ปุ่ม Claim ตรึงบน-ล่าง
   - **สถานะการ์ดชัดเจน:** `Claimed` (เขียวอ่อน + เครื่องหมาย `✓`), `Today` (ขอบทองกระพริบ + กดที่การ์ดเพื่อรับได้เลย), `Locked` (ครีม + ป้ายล็อก), `Day 7 Hero` (ริบบิ้น `★ รางวัลใหญ่! ★` + ไอคอนหมู Rare + เหรียญ + โพชั่น)
   - **หน้าต่าง NPC Orders (`renderOrders`):** ปรับให้รองรับ `fitWindowToScreen()` + `narrow` mode (3 คอลัมน์บนแนวนอน / 1 คอลัมน์เลื่อนได้บนแนวตั้ง) พร้อม `UIPadding` ครบทุกด้าน

3. **HTML Visual Preview:**
   - สร้างไฟล์จำลองแบบโต้ตอบได้สำหรับสลับดู Desktop / iPad / iPhone 14 / Galaxy A06 / iPhone 7 / Portrait Phone และสลับภาษา TH/EN

## 3. สรุปผลการตรวจสอบโค้ด UI ทั้งหมดใน Repo (`src/Client/`)
> หมายเหตุ: เป็นการตรวจระดับโค้ด (Static Code Audit) สำหรับไฟล์ที่มีใน `src/Client/` เท่านั้น ส่วน UI ที่มีเฉพาะใน Studio (`PigMarketUI`, `PiggyCollectionUI`, `RewardsAndAdminUI`, `PigInformation`, `CandyCaneExchangeShopGui`, `VillageDialogue`, `FarmerBenTutorial`, `HappyPigLoadingScreen`) ยังไม่สามารถตรวจได้จนกว่าจะต่อ Studio MCP

- **High:**
  - `GameHUD.client.lua:1043-1055` (`VisitBar`) และ `:610-635` (`Toast`) ยังใช้สีกรมท่าเข้ม `RGB(22,26,38)` / `(24,28,42)` ขัดกับธีม Cozy Valley และ `Toast` ซ้อนบน `ChristmasEventUI.TimerCard`
- **Medium:**
  - `GameHUD.client.lua:6937, 7010-7015`: จอแนวตั้ง (`390x844`) ไม่เข้าโหมด `compact` (`vp.Y < 560`) ทำให้ `BottomRightIcons` (กว้าง 350px) ล้นขอบซ้ายออกนอกจอ (`x ≈ -65`)
  - `HudLayoutGuard.client.lua:79-110`: บนจอแนวตั้ง `390x844` การ์ด `TutorialBanner` ถูกบีบแล้ว clamp `designW=300` จนล้นขอบซ้าย (`x ≈ -80..220`)
  - `HudLayoutGuard.client.lua:72` vs `ChristmasEventClient.client.luau:199`: `WarningBanner` กับ `TutorialBanner` วางชิดใต้ `TimerCard` (`+4` vs `+6`) ทำให้ซ้อนทับกันตอนแจ้งเตือนอีเวนต์
  - `ChristmasEventClient.client.luau:96-107`: บนจอแนวตั้ง `390px` `TimerCard` (กลางจอ `x=121..269`) ทับกับ `RightResourceBars` (`x>=140`)
  - `GiftShopUI.client.lua:159-168, 445-449`: สเกลบนมือถือสั้น (`0.55–0.60`) และแนวตั้ง (`0.425`) ทำให้ฟอนต์ในช่องค้นหา/ชื่อของขวัญเล็กลงเหลือ ~5–9 px
  - `AdminConsoleUI.client.lua`: แคนวาส `1280x720` ย่อเหลือ ~0.30–0.46 บนมือถือ, ใช้โทนไม้เข้ม, และ `ScrollingFrame` ที่บรรทัด `1704, 1932, 2172` ขาด `PaddingTop`/`PaddingLeft`
  - `AdminAnnouncementUI.client.lua:272-286`: แผ่นป้ายใช้โทนดำ-น้ำตาลเข้ม และ `UIScale` ของการ์ดไม่อัปเดตเมื่อหมุนจอ
  - `OfflineProgressToast.client.lua:66-72`: ความกว้างคงที่ `420px` ไม่มี `UIScale` จึงล้นขอบข้าง ~15px บนจอแนวตั้ง `390px`

## 4. สิ่งที่ทดสอบแล้ว & สิ่งที่ยังค้าง
- **ตรวจสอบแล้ว (Static + Math + Cross-check):**
  - ตรวจความถูกต้องของ `NewSystemsUI.client.lua` เทียบกับ `DailyLoginService.lua`, `NewSystemsConfig.lua`, `GameHUD.client.lua` (`LeftIconMenu`), และ `HudLayoutGuard.client.lua` (`CHROME` & `PANELS`) แล้ว
  - ตรวจสอบคณิตศาสตร์ Responsive ทั้ง 6 ขนาดหน้าจอ (`1920x1080`, `1024x768`, `844x390`, `800x360`, `667x375`, `390x844`) แล้ว
  - **หมายเหตุ:** เครื่องนี้ไม่มี `luau-analyze` ใน PATH จึงตรวจ syntax/strict ด้วยการอ่านโค้ด และยังไม่ได้รัน Playtest จริงใน Studio
- **สิ่งที่ค้าง:**
  1. นำ `src/Client/UI/NewSystemsUI.client.lua` ไปอัปเดตใน Roblox Studio (`StarterPlayer.StarterPlayerScripts.UI.NewSystemsUI`) แล้วเปิด Play Mode + `screen_capture` ตรวจภาพจริงทุกอุปกรณ์ตามกฎ `GEMINI.md`
  2. (แนะนำรอบถัดไป) แก้บั๊กมือถือ/ธีมใน `GameHUD.client.lua`, `HudLayoutGuard.client.lua`, `OfflineProgressToast.client.lua`, `ChristmasEventClient.client.luau` หลังเชื่อมต่อ Studio MCP แล้ว
