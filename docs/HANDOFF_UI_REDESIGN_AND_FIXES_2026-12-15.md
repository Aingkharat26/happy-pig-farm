# Hand-off: ปรับโฉม PigMarketUI (2 แท็บ) & แก้ปัญหา UI ทุกส่วนใน Studio/Repo — 2026-12-15

## 1. สถานะ Roblox Studio & Repo
- **Place ID:** `117448148254928` (`[BETA TEST] Raise a Piggy!`)
- **Branch:** `DrNeet-DEV`
- **สถานะ Studio:** อัปเดตและทดสอบ Play Mode + `screen_capture` ผ่าน Roblox Studio MCP แล้ว (ยังไม่ได้ Publish)
- **สำรองข้อมูลใน Studio:** `ServerStorage.Backups.UIFixes_2026-12-15` (`Disabled = true`, ประกอบด้วย `GameHUD`, `HudLayoutGuard`, `OfflineProgressToast`, `AdminConsoleUI`, `AdminAnnouncementUI`, `CandyCaneShopUI`, `PigMarketUI`)

## 2. สรุปการปรับปรุงทั้งหมด
### A. ปรับโฉมร้านค้าฟาร์ม 2 แท็บใหม่ (`PigMarketUI`)
- **ตำแหน่ง:** `StarterPlayer.StarterPlayerScripts.UI.PigMarketUI` ↔ `src/Client/UI/PigMarketUI.client.lua`
- **สิ่งที่เปลี่ยน:**
  - เปลี่ยนจากกรอบรูปภาพเดิม (`FARM_FRAME_IMAGES`) + hitbox ล่องหน เป็น UI สไตล์ **Cozy Valley Warm Wood & Cream** ครบชุด (พื้นหลังครีมไล่สี `RGB(255,246,224)`→`RGB(246,230,198)`, ขอบไม้ `RGB(132,74,34)`, แถบหัวส้มน้ำผึ้ง, ช่องเหรียญ `CoinPill` กว้าง `174px` ไม่ตัดเลข `1,923,952+`, ปุ่มปิดสีแดง)
  - **2 แท็บชัดเจน (`🐷 น้องหมู` & `🍎 อาหาร & ยา`):** รักษากฎฝั่งเซิร์ฟเวอร์ (`PigService`: `BuyPig` ต้องอยู่ใกล้ `Pippa`, `BuyItem` ต้องอยู่ใกล้ `Lily`) โดยแสดงทั้ง 2 แท็บพร้อมไอคอนล็อกและ toast แนะนำร้านเมื่อกดแท็บของอีกร้าน
  - **แท็บ 1 (`น้องหมู`):** การ์ดซ้ายแสดงหมู 3D (`PigPortrait3D`, `C001`), ป้าย `COMMON`, จำนวนคอก `3/12`, เวลาโต, ปุ่มเลือกเพศ `♂ ตัวผู้` / `♀ ตัวเมีย`, ปุ่มซื้อ 3D + การ์ดขวา `ผสมพันธุ์เพื่อปลดล็อก!` พร้อม 6 ระดับความแรร์ (`UIPadding` ครบ) — เรียง 2 คอลัมน์บนแนวนอน และสลับเป็น `ScrollingFrame` บนจอแคบ
  - **แท็บ 2 (`อาหาร & ยา`):** แถบกรองหมวดหมู่ (`ทั้งหมด`, `🍎 อาหาร`, `🧪 ยา & ยีน`) + กริดเลื่อนได้ 3 คอลัมน์ (แนวนอน) / 2 คอลัมน์ (จอแคบ) แสดงการ์ดไอเทมพร้อมแท็ก `+kg`/ชนิด, จำนวนที่มี, ราคา, และปุ่มซื้อ `×1` / `×5`
  - **ซิงก์ Remote/Sequence:** ใช้ `shopState.Sequence + 1` ตาม `Economy.Snapshot(player).Sequence` และอัปเดตเมื่อซื้อ/เปิดร้าน เพื่อป้องกัน `Stale`
  - **Responsive Mobile:** `fitPanelToScreen()` ใช้ `UIScale` (`0.5..1.0`) จาก `screen.AbsoluteSize` (`852x436` `k=0.991` บน Desktop `914x572`, `503x257` `k=0.585` บน `Galaxy A06 800x360`)

### B. แก้จุดบกพร่อง UI อื่นๆ ทั้งหมด (Studio + Repo)
1. **`GameHUD`** (`StarterPlayer.StarterPlayerScripts.UI.GameHUD` & `src/Client/UI/GameHUD.client.lua`):
   - `makeGlossyIconTile`: ปรับ `Size = UDim2.new(1, -4, 0, 22)`, `TextTruncate.AtEnd`, และ `fitText(lbl, 10, 18)` → แก้ปุ่ม **`ขยายฟาร์ม`** ไม่ให้โดนตัดเหลือ `ขยายฟา` บน `Galaxy A06 (800x360)`
   - `VisitBar` & `Toast`: เปลี่ยนจากสีกรมท่าเข้ม `(22,26,38)` / `(24,28,42)` เป็นธีม **Cozy Valley Cream & Wood** (`RGB(255,246,224)`→`RGB(246,230,198)` ขอบไม้ `RGB(132,74,34)` ตัวอักษร `RGB(72,38,16)`)
2. **`HudLayoutGuard`** (`StarterPlayer.StarterPlayerScripts.UI.HudLayoutGuard` & `src/Client/UI/HudLayoutGuard.client.lua`):
   - เช็ก `ChristmasEventUI.WarningBanner` และเพิ่มเข้า `watch` เพื่อไม่ให้ `TutorialBanner` ซ้อนทับตอนมีแจ้งเตือนอีเวนต์ และ clamp ค่า `cx` ไม่ให้การ์ดล้นขอบซ้าย/ขวา
3. **`CandyCaneShopUI`** (`StarterPlayer.StarterPlayerScripts.UI.CandyCaneShopUI` & `src/Client/UI/CandyCaneShopUI.client.lua` export ใหม่):
   - เปลี่ยน `ShopBoard` เป็นขนาดตรรกะ `860x728` + `FitScale` `UIScale` (`0.35..1.0`) คำนวณจาก `gui.AbsoluteSize` (`311x263` `k=0.362` บน `Galaxy A06`) และเพิ่ม `TextTruncate.AtEnd`
4. **`OfflineProgressToast`** (`StarterPlayer.StarterPlayerScripts.UI.OfflineProgressToast` & `src/Client/UI/OfflineProgressToast.client.lua`):
   - เปลี่ยนเป็น `Size = UDim2.new(0.92, 0, 0, 76)` (`MaxSize = 420x76`) + `FitScale` `UIScale` (`0.72..1.0`)
5. **`AdminConsoleUI` & `AdminAnnouncementUI`** (Studio + Repo):
   - เพิ่ม `PaddingTop = 6`, `PaddingLeft = 6` ใน `ScrollingFrame` ทั้ง 3 จุดของ `AdminConsoleUI` (`:1704, :1932, :2172`) กัน `UIStroke` โดนตัด
   - เชื่อม `screen:GetPropertyChangedSignal("AbsoluteSize"):Connect(refit)` และ `holdingScale` ใน `AdminAnnouncementUI` + ปรับสีพื้นโทนอุ่น `rgb(38, 22, 12)`

## 3. ผลทดสอบใน Studio Play Mode (`screen_capture` + Device Simulator)
- **Desktop (`914x572`)**:
  - `PigMarketUI` (`Pigs` และ `Supplies`): แสดงผลครบ 2 แท็บ 3D หมูหมุนได้, `Coin='1,923,952' Fits=true`, การ์ดอาหาร/ยาเรียง 3 คอลัมน์คมชัด, ไม่มี error ใน Console
- **Samsung Galaxy A06 (`800x360`)**:
  - `GameHUD`: ปุ่ม `ขยายฟาร์ม` แสดงเต็มคำ (`Fits=true Bounds=(36,11)`), `VisitBar` เป็นธีมครีม-ขอบไม้สวยงามไม่ทับ HUD
  - `PigMarketUI` (`Pigs` และ `Supplies`): ย่อด้วย `Scale = 0.585` (`503x257`) แสดงครบทั้ง 2 แท็บ `Coin='1,923,952' Fits=true` ไม่มีขอบโดนตัด ไม่มี error ใน Console
- Studio reset to default viewport.

## 4. สิ่งที่ยังค้าง
- กด Publish (`Alt+P`) ใน Studio เมื่อพร้อมใช้งานจริง
- (หมายเหตุ) `GameHUD.client.lua` ใน Repo ยังมีโครงสร้างส่วนอื่นที่เก่ากว่าเวอร์ชัน Studio (`410k` vs `351k` chars) — แนะนำใช้เวอร์ชันใน Studio เป็นหลัก
