# Hand-off: ปรับปรุง UI ล็อกอินรายวัน 7 วัน (Cozy Valley + Responsive Mobile) & ตรวจ UI ใน Studio — 2026-12-15

## 1. สถานะ Roblox Studio & Repo
- **Place ID:** `117448148254928` (`[BETA TEST] Raise a Piggy!`)
- **Branch:** `DrNeet-DEV`
- **สถานะ Studio:** อัปเดต `StarterPlayer.StarterPlayerScripts.UI.NewSystemsUI` ใน Studio TeamCreate แล้วและทดสอบ Play Mode + `screen_capture` ผ่าน Roblox Studio MCP (ยังไม่ได้ Publish)
- **สำรองข้อมูลใน Studio:** `ServerStorage.Backups.Login7Day_2026-12-15.NewSystemsUI` (`Disabled = true`)

## 2. สิ่งที่เปลี่ยนแปลง (`StarterPlayer.StarterPlayerScripts.UI.NewSystemsUI` / `src/Client/UI/NewSystemsUI.client.lua`)
1. **HUD Tile (ซิงก์ v574 + อัปเดตใน repo):**
   - นำ `OrdersTile` ออกจากแถบ HUD (`LoginOrdersRow` คงชื่อเดิมไว้เพื่อให้ `HudLayoutGuard` ซ่อน/หลบได้ถูกต้อง — ออร์เดอร์ลูกค้ายังเปิดผ่าน `NPCOrderBoardPrompt` ใน Plaza ได้ตามเดิม)
   - ย้าย `LoginTile` ไปที่ `x=88` ข้างปุ่ม `จดหมาย` (`RewardsAndAdminUI.CodesAndMailRow`) พร้อมซิงก์ `UIScale` (`FitScale`) และ `Position` กับ `HappyPigGameHUD.LeftIconMenu` / `RewardsAndAdminUI.CodesAndMailRow`
   - เพิ่มพื้นหลัง `UIGradient` + แถบเงา `Sheen` + เอฟเฟกต์กดปุ่มยุบ + `UITextSizeConstraint` (`13..22` ไทย / `12..18` อังกฤษ) + ขอบตัวอักษรสีขาว `Thickness = 2.6`

2. **ปรับโฉมหน้าต่างล็อกอินรายวัน 7 วัน (Cozy Valley Theme + Responsive Mobile):**
   - **ธีม Cozy Valley (`GEMINI.md` Rule 3):** พื้นหลังครีมอบอุ่นไล่สี `RGB(255,246,224)` → `RGB(246,230,198)` ขอบไม้ `RGB(132,74,34)`, แถบหัวส้มน้ำผึ้ง `RGB(246,174,52)` → `RGB(224,128,32)` พร้อมป้ายนับสตรีค (`🔥 X/7`), แถบความคืบหน้า 7 วัน, ปุ่ม Claim 3D และปุ่มปิดสีแดง `RGB(224,68,76)`
   - **Responsive Mobile (`fitWindowToScreen` + `UIScale`):** คำนวณจาก `screen.AbsoluteSize` (ใต้ topbar inset):
     - **Desktop / iPad:** `k = 1.0` (`860x472` บน `914x572` / `860x560` บน `1920x1080`) กริด `3×2` (วันที่ 1–6) + การ์ดใหญ่ **Day 7 Hero** ทางขวา
     - **มือถือแนวนอน:** `iPhone 14 (844x390)` `k = 0.690`, `Samsung Galaxy A06 (800x360)` `k = 0.585`, `iPhone 7 (667x375)` — แสดงครบทุกการ์ด ไม่มีขอบ/ข้อความโดนตัด
     - **จอแคบ/แนวตั้ง (`availW < 540`):** สลับเป็น `ScrollingFrame` 2 คอลัมน์ + Day 7 Hero เต็มความกว้าง พร้อม `UIPadding` (`8/8/8/14`)
   - **บั๊กที่พบและแก้ไขระหว่างทดสอบใน Studio Play Mode (`screen_capture`):**
     - **แก้ `TextWrapped = false` ทับ `TextScaled = true`:** การตั้ง `TextWrapped = false` หลัง `TextScaled = true` ทำให้ Roblox รีเซ็ต `TextScaled = false` และตัวหนังสือหดเหลือ `8px` ในหลายจุด → ลบ `TextWrapped = false` ออกและใช้ `TextTruncate.AtEnd` แทน
     - **แก้ปุ่ม `ClaimCTA` ตัวอักษรเขียวกลืนพื้นหลัง:** การวาง `UIGradient` สีเขียวบน `TextButton` โดยตรงทำให้ข้อความสีขาวถูกคูณสีเขียวไปด้วย → ย้าย `UIGradient` ไปที่ `Frame` (`Bg`) ด้านหลัง และวาง `TextLabel` (`Label`) แยกเป็นลูกด้านหน้าให้ตัวหนังสือสีขาวคมชัด
     - **ขยายพื้นที่ข้อความรางวัลบนการ์ดวันที่ 1–6:** ปรับ `Icon` และ `Reward` (`MinTextSize = 8`) เพื่อไม่ให้รางวัล 2 บรรทัด (วันที่ 3 และ 5) ถูกตัดเป็น `...` บนมือถือจอสั้น (`800x360`, `667x375`)

## 3. ผลทดสอบใน Roblox Studio Play Mode (`screen_capture` + Device Simulator)
- **Game Setting:** `ScreenOrientation = Enum.ScreenOrientation.LandscapeSensor`
- **Desktop (`914x572`), `iPhone 14 (844x390)`, `Samsung Galaxy A06 (800x360)`, `iPhone 7 (667x375)`:**
  - `LoginTile` (`ล็อกอิน`) วางเรียงข้าง `จดหมาย` พอดีทุกขนาดจอ
  - หน้าต่างล็อกอิน 7 วันแสดงครบทุกองค์ประกอบ, `TextFits = true`, วันที่ 3 และ 5 ไม่ตัด `...`
  - ทดสอบกดรับรางวัลวันที่ 2 บน `iPhone 7`: ได้รับ `500 เหรียญ`, toast แสดงผลถูกต้อง, การ์ดเปลี่ยนเป็น `✓ รับแล้ว`, ป้ายสตรีคอัปเดตเป็น `🔥 2/7`, ปุ่มเปลี่ยนเป็น `✓ รับแล้ววันนี้ • กลับมาพรุ่งนี้`, Console ไม่มี Lua error
- **HTML Visual Preview:** `C:\Users\engka\.gemini\antigravity\brain\2fcb7230-93c9-4efb-bff3-ff9e8d04b54c\scratch\login_7day_preview.html`

## 4. ผลตรวจ UI ส่วนอื่นในเกม (Studio `screen_capture` บน `iPhone 14` / `Galaxy A06` + Static Code Audit)
- **ผ่าน / ดูดีบนมือถือ:**
  - `HappyPigLoadingScreen`: แสดงสวยครบถ้วน ปุ่มเข้าฟาร์มกดได้ชัดเจน
  - `GameHUD` (`Bag` / `Upgrade` / `RobuxShopWoodFrame`): ย่อสเกลพอดีจอ ไม่มีขอบโดนตัด
  - `PiggyCollectionUI` (`PIGGY COLLECTION`), `GiftShopUI` (`ส่งของขวัญให้เพื่อน`), `RewardsAndAdminUI` (`MailModal`): สเกลลงตัวพอดีจอ `800x360` (ยกเว้นเปิดตรงด้วย `.Visible` ในการทดสอบบางตัวไม่ได้เรียกฟังก์ชัน populate ข้อมูล)
- **จุดที่พบว่าต้องปรับปรุงเพิ่มเติม (ยังไม่ได้แก้ในรอบนี้):**
  1. **`GameHUD` ปุ่ม `ขยายฟาร์ม` บน `Galaxy A06 (800x360)`:** ข้อความบนไอคอนโดนตัดเหลือ `ขยายฟา` (จากภาพ `HUD_GalaxyA06`)
  2. **`PigMarketUI` (`FARM SHOP`) บน `Galaxy A06 (800x360)`:** กล่องเหรียญมุมซ้ายบนตัดเลข `1,923,952` เหลือ `1,923,9` (จากภาพ `PigMarketUI_GalaxyA06`)
  3. **`CandyCaneExchangeShopGui` บน `Galaxy A06 (800x360)`:** ย่อเหลือ `278x235` ทำให้ค่อนข้างเล็กและไม่มี `UIPadding`
  4. **Theme / Code Audit ใน `src/Client/`:**
     - `GameHUD.client.lua:1043-1055` (`VisitBar`) และ `:610-635` (`Toast`) ยังใช้สีกรมท่าเข้ม `(22,26,38)` / `(24,28,42)`
     - `HudLayoutGuard.client.lua:72` vs `ChristmasEventClient.client.luau:199`: `WarningBanner` กับ `TutorialBanner` ซ้อนกันใต้ `TimerCard`
     - `OfflineProgressToast.client.lua:66-72`: ความกว้างคงที่ `420px` (หากเปิดบนจอ < 420px จะล้นขอบ)
     - `AdminConsoleUI.client.lua:1704, 1932, 2172`: `ScrollingFrame` ขาด `PaddingTop`/`PaddingLeft` และโทนไม้เข้ม

## 5. สิ่งที่ยังค้าง
- กด Publish ใน Studio (`Alt+P`) เมื่อพร้อมใช้งานจริง
- พิจารณาแก้ 4 จุดเพิ่มเติมในหัวข้อที่ 4 ในรอบถัดไป
