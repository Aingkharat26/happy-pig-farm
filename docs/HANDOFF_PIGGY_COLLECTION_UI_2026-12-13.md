# Hand-off Log: Redesigned Piggy Collection Book (`สมุดหมู`) (`2026-12-13`)

## 1. สถานะ Place / Studio
- **Place:** `[BETA TEST] Raise a Piggy!` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **TeamCreate Version:** ล่าสุดหลังบันทึก (`Saved to Roblox`)

## 2. สินทรัพย์รูปภาพที่อัปโหลดใหม่
- **`assets/ui/t_ui_piggy_collection.png` (`1024x518`):**
  - Roblox Asset ID: **`rbxassetid://120004817657147`**
  - ล้างข้อความ placeholder (`-- / --`, `No. ---`, `Name:`, `Equip` ฯลฯ) ออกจากภาพต้นแบบ โดยคงกรอบไม้, ป้ายหัว `PIGGY COLLECTION`, แถบหีบ Milestone 25%–100%, ช่อง Search/Sort, ตู้กระจกโชว์หมู, และปุ่มปิด `X` ไว้อย่างคมชัด
- **`assets/ui/t_ui_collection_milestones.png` (`328x36`):**
  - Roblox Asset ID: **`rbxassetid://70537737416448`**
  - ชั้นไอคอนหีบ Milestone `25%`, `50%`, `75%`, `100%` แบบพื้นหลังโปร่งใสสำหรับวางซ้อนเหนือแถบเกจสีทอง (`ZIndex = 25`)

## 3. สรุปการแก้ไข UI (`StarterPlayer.StarterPlayerScripts.UI.GameHUD`, `PigMarketUI`, `RewardsAndAdminUI`)
1. **แถบความคืบหน้า & Milestone Overlay (`GameHUD`):**
   - วาง `MilestoneChestsOverlay` (`rbxassetid://70537737416448`) ที่ `ZIndex = 25` เหนือแถบเกจสีทอง (`ZIndex = 23`) พร้อมไล่สี `UIGradient` ให้แถบสีทองไหลลอดใต้หีบได้อย่างสวยงาม
2. **จัดลำดับแท็บระดับตามภาพต้นแบบ (`ALL` → `COMMON` → `UNCOMMON` → `RARE` → `EPIC` → `LEGEND` → `SPECIAL` → `SECRET` → `LIMITED`):**
   - ตั้งค่า `tabLay.SortOrder = Enum.SortOrder.LayoutOrder` และ `tb.LayoutOrder = tabIdx` เพื่อไม่ให้เรียงตามตัวอักษร พร้อมป้าย `RARITY (n)` และ `UIGradient` ตามรูปที่ 2
3. **ทำให้ฉากหลังสีเทาดำของทุก GUI โปร่งใสทั้งหมด (`BackgroundTransparency = 1`):**
   - `GameHUD`: `modalBackdrop`, `pigColBackdrop`, `robuxBackdrop`
   - `RewardsAndAdminUI`: `rewBackdrop`, `mailBackdrop`
   - `PigMarketUI`: `backdrop`
เมื่อกดปุ่ม **`สมุดหมู`** (`navButtons.Pigdex`) จะเปิดหน้าต่าง **`PiggyCollectionFrame`** แสดงข้อมูลจริงครบทุกส่วน:
1. **แถบความคืบหน้า & Milestone:**
   - แสดง `COLLECTION: X / Y UNLOCKED (Z%)` พร้อมแถบพลังสีทอง และปุ่มรับรางวัล Milestone (`🎁 Claim Milestone Reward`) เชื่อมต่อ `PigdexQuery:InvokeServer("ClaimMilestone", ...)`
2. **Search, Sort & Filter Tabs:**
   - ช่องค้นหาเรียลไทม์ (`Search Piggy...`), ปุ่มเรียงลำดับ (`Rarity`, `No.`, `Owned`, `Stars`), และแถบแท็บ 9 ระดับพร้อมจำนวนจริง (`ALL`, `COMMON`, `UNCOMMON`, `RARE`, `EPIC`, `LEGEND`, `SPECIAL`, `SECRET`, `LIMITED`)
3. **ตารางหมูแบบ 4×2 ต่อหน้า (`8` ตัว/หน้า) + เปลี่ยนหน้า:**
   - **ตัวที่ปลดล็อกแล้ว:** พื้นหลังพาสเทลตาม Rarity, แถบชื่อระดับหรือป้าย `SELECTED` (เหลือง+ขอบทองเมื่อเลือก), โมเดลหมู 3D (`mountMiniPigPortrait`), เลข `No. XXX - ชื่อหมู`, และจำนวนที่มี `OWNED: xN`
   - **ตัวที่ยังล็อก:** การ์ดสีเทาเข้ม พร้อมไอคอนแม่กุญแจและสัญลักษณ์ `?` (`No. XXX - ???` + `[RARITY]`)
4. **กล่อง `PIGGY DETAILS` ด้านขวา:**
   - ตู้กระจกแสดงโมเดล 3D สด (`PigPortrait3D.Mount`)
   - ป้ายระดับ, ชื่อ, เลข `No. XXX`, จำนวนที่มี, ดาว, พลังสูงสุด/Gen, จุดเด่น และวิธีหา
   - ปุ่ม 3 ปุ่มด้านล่าง: **`📖 สูตรลับ` (สลับดู Secret Breeding Recipes)**, **`✨ View Aura` (ซูม/หมุนตู้โชว์เร็ว)**, และ **`♡ Favorite` (ติดดาว/หัวใจรายการโปรด)**

## 4. ผลตรวจสอบ (QA)
- ตรวจสอบ `t_ui_piggy_collection.png` (`1024x518`) แล้ว: ลบข้อความ placeholder สะอาดหมดจด ขอบกรอบและตู้กระจกคมชัด
- แก้ไขบัค `attempt to index nil with 'Visible'` ใน `GameHUD` (`refreshTexts` บรรทัด 7385) ที่อ้างอิง `robuxWoodFrame` นอกบล็อก `do ... end` เป็น `activeModal == "RobuxShop"`
- บันทึก Place ขึ้น Roblox Cloud แล้ว
