# Hand-off: ปรับปรุง UI ร้านขายหมู (`PigMarketUI`) — ดาว Rarity, ซ่อนเวลาโตเต็มวัย, สีเดียวกับหมูของฉัน — 2026-12-15

## 1. สถานะ Roblox Studio & Repo
- **Place:** `[BETA TEST] Raise a Piggy!` (Place ID: `117448148254928`, Universe ID: `1078022592`)
- **TeamCreate Version:** `666` (Saved in Studio; ยังไม่ได้ Publish)
- **Branch:** `DrNeet-DEV`
- **ไฟล์ที่แก้ไข (Repo ↔ Studio):**
  - `src/Client/UI/PigMarketUI.client.lua` ↔ `StarterPlayer.StarterPlayerScripts.UI.PigMarketUI`

## 2. สรุปการเปลี่ยนแปลง (ครบ 5 รายการ)
1. **ลบข้อความ "โตเต็มวัย" ออกจากการ์ดหมูฝั่งซ้าย:**
   - ลบ `GrowTime` label (`โตเต็มวัย ...`) รวมถึงโค้ดที่ไม่ใช้งาน (`GrowthConfig` require, `formatGrowTime`, `adultSec`)
   - ปรับสมดุลระยะแนวตั้งในการ์ดซ้ายใหม่ (`PortraitBox` `Y=42, H=0.40`, `PigName` `Y=0.535, H=0.105`, `GenderRow` `Y=0.665, H=0.125`) ให้ลงตัวทั้ง Desktop และหน้าจอแคบ
2. **เพิ่มดาวบนป้าย Rarity มุมซ้ายบน (`RarityBadge`):**
   - ขยายขนาดเป็น `118x26` (สูงเท่า `CapacityPill` `88x26`) แสดงชื่อระดับพร้อมจำนวนดาวจาก `breed.Stars` (เช่น `COMMON ★`) พร้อม `UIPadding` (`2,2,6,6`)
3. **ลบตัวเลขจำนวนหมู `(N)` ออกจากการ์ดระดับความหายากฝั่งขวาทั้ง 6 ใบ:**
   - ลบการนับ `rarityCounts` และการแสดง `(9)`, `(8)`, `(1)` ออก แสดงเฉพาะชื่อระดับ (`RarityName`) และดาว (`RarityStars`)
4. **แก้ไขดาวของระดับ `Special` เป็น 6 ดาว (`★★★★★★`):**
   - แก้ `RARITY_PILLS` ของ `Special` จาก `"★+"` เป็น `"★★★★★★"` แสดงผลครบ 6 ดาวในบรรทัดเดียวชัดเจน
5. **ปรับสี Rarity ในร้านขายหมูให้ตรงกับหน้า "หมูของฉัน" (`GameHUD`):**
   - นำตาราง `MY_PIGS_RARITY_THEME` จาก `StarterPlayer.StarterPlayerScripts.UI.GameHUD` มาใช้กับทั้ง `RarityBadge` ฝั่งซ้ายและการ์ด `Rarity_Uncommon`–`Rarity_Secret` ฝั่งขวา (ไล่สีพาสเทลแนวตั้ง `bgTop` → `bgBot`, ขอบ `UIStroke` สี `theme.border` ความหนา `2.0px`, `RarityGrid` มี `UIPadding 6px` และ `CellPadding 10x10` ป้องกันขอบโดนตัด, ตัวอักษรสีน้ำตาลเข้ม `C.Text` อ่านคมชัด)

### อัปเดตเพิ่มเติม (Option 2 — การ์ดแนะนำ 3 ขั้นตอนฝั่งขวา)
- เปลี่ยนหัวข้อการ์ดฝั่งขวา (`GuideTitle`) จาก `"ผสมพันธุ์เพื่อปลดล็อก!"` เป็น `"วิธีหาหมูระดับหายาก"` / `"How to Get Rare Pigs"` เพื่อไม่ให้ผู้เล่นเข้าใจผิดว่าผสมพันธุ์แล้วจะปลดล็อกมาซื้อในร้านได้
- เพิ่มแถบขั้นตอน 3 ขั้น (`StepStrip`) สไตล์ Cozy Valley ครีม-ขอบน้ำตาลพร้อมลูกศร `→`:
  1. `1. ซื้อหมู ♂ + ♀` (`1. Buy ♂ + ♀`)
  2. `2. เลี้ยงให้โตเต็มวัย` (`2. Grow to Adult`)
  3. `3. ผสมพันธุ์ในฟาร์ม!` (`3. Breed on Farm!`)
- ปรับตำแหน่ง `DiagramWrap` (`Y=0.258, H=0.258`) และเพิ่มคำอธิบาย `RarityCaption` (`"ระดับที่มีโอกาสออกจากการผสมพันธุ์เท่านั้น"` / `"Obtained by breeding only (not sold in shop)"`) เหนือ `RarityGrid` (`Y=0.598, H=0.378`)
- ปรับความสูง `rightHolder` บนจอแคบจาก `290` → `320` ให้แสดงครบทุกส่วนโดยไม่อัดแน่น

## 3. ผลทดสอบ QA (Code Review & Roblox Studio Play Mode)
- **Code Diff Review:** ตรวจสอบ `git diff -- src/Client/UI/PigMarketUI.client.lua` แล้ว ครบทั้ง 5 ข้อ + Option 2 3-step guide โค้ดสะอาด ไม่มีไฟล์อื่นถูกแก้ไขโดยไม่ตั้งใจ
- **Play Mode Visual QA (`screen_capture`):**
  - `COMMON ★` แสดงดาวและสีตรงกับหมูของฉัน ไม่ล้น/ไม่ตัดขอบ
  - ไม่มีป้าย "โตเต็มวัย" การ์ดซ้ายจัดวางสมดุล
  - การ์ดฝั่งขวาแสดงหัวข้อ `"วิธีหาหมูระดับหายาก"`, แถบ 3 ขั้นตอนพร้อมลูกศร, ไดอะแกรม, คำอธิบายผสมพันธุ์เท่านั้น, และการ์ด Rarity 6 ใบไม่มีเลข `(N)`, `Special` แสดง `★★★★★★` ครบ 6 ดาว, สีพื้นและขอบตรงกับหน้า "หมูของฉัน" ไม่มี `UIStroke` หรือข้อความโดนตัด

## 4. สิ่งที่ยังค้าง
- กด Publish (`Alt+P`) ใน Roblox Studio เมื่อพร้อมปล่อยอัปเดตจริง
