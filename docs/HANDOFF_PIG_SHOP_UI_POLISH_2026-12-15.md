# Hand-off: ปรับปรุง UI ร้านขายหมู (`PigMarketUI`) — ดาว Rarity, ซ่อนเวลาโตเต็มวัย, สีเดียวกับหมูของฉัน — 2026-12-15

## 1. สถานะ Roblox Studio & Repo
- **Place:** `[BETA TEST] Raise a Piggy!` (Place ID: `117448148254928`, Universe ID: `1078022592`)
- **TeamCreate Version:** `668` (Saved in Studio; ยังไม่ได้ Publish)
- **Branch:** `DrNeet-DEV`
- **ไฟล์ที่แก้ไข / เพิ่มใน Repo:**
  - `src/Client/UI/PigMarketUI.client.lua`
  - `assets/ui/rarity_badges/badge_common.png` .. `badge_limited.png` (8 ไฟล์ PNG พื้นใส)
  - `tools/extract_rarity_badges.py`
  - `README.md`
- **สคริปต์ที่ซิงก์ใน Roblox Studio (ครบทั้ง 7 จุดที่เชื่อมโยงกัน — TeamCreate v668):**
  1. `ReplicatedStorage.Shared.Config.PigRarityConfig` — อัปเดตชุดสี RGB เฉพาะระดับความหายากทั้ง 8 ระดับไม่ให้ซ้ำกัน
  2. `ReplicatedStorage.Shared.Config.PigInformationText` — ปรับชื่อระดับภาษาอังกฤษให้เป็นมาตรฐานเดียวกัน (`Common`, `Uncommon`, `Rare`, `Epic`, `Legend`, `Special`, `Secret`, `Limited`)
  3. `StarterPlayer.StarterPlayerScripts.UI.PigMarketUI` — ใช้ `ImageLabel` ป้าย 2D Illustrated Rarity Badges บนการ์ดซ้าย (`RarityBadge`) และกริด 6 ระดับฝั่งขวา (`RarityGrid`)
  4. `StarterPlayer.StarterPlayerScripts.UI.GameHUD` — อัปเดตสีและชื่อภาษาอังกฤษบนแท็บ `Piggy Collection` (`COL_TABS`), `CARD_PASTEL_BG`, ป้าย `RarityPill` ในหน้า `PIGGY DETAILS`, และป้าย `RarityBadgeImg` บนการ์ดหน้า "น้องหมูของฉัน"
  5. `StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController` — แสดงป้าย `RarityBadgeImg` มุมบนการ์ดรูปหมูหน้าข้อมูลหมู
  6. `StarterPlayer.StarterPlayerScripts.UI.RewardsAndAdminUI` — ซิงก์ตาราง `RARITY_COLORS`
  7. `StarterPlayer.StarterPlayerScripts.UI.AdminConsoleUI` — ซิงก์ตาราง `RARITY_COLORS`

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

### อัปเดตเพิ่มเติม (Distinct High-Tier Rarity Palette — `PigMarketUI` + Studio `GameHUD`)
- อัปเกรดพาเลตต์ `MY_PIGS_RARITY_THEME` (และ `RARITY_COLORS` ใน Studio `GameHUD`) ให้ทุกระดับมีเฉดสีเฉพาะตัว ไม่ซ้ำกัน (แก้ปัญหา `Epic` ชนกับ `Secret` โทนม่วง และ `Special` ชนกับ `Limited` โทนชมพู):
  - **`Common`:** Warm Stone (`bg 252,249,243 → 238,232,222`, `border 154,144,130`, `2.0px`)
  - **`Uncommon`:** Emerald (`bg 236,254,240 → 196,242,208`, `border 42,166,84`, `2.0px`)
  - **`Rare`:** Sapphire Sky (`bg 230,246,255 → 186,224,254`, `border 40,122,222`, `2.0px`)
  - **`Epic`:** Amethyst Purple (`bg 246,232,255 → 218,186,252`, `border 148,62,218`, `2.2px`)
  - **`Legendary`:** Royal Golden Amber (`bg 255,248,204 → 255,212,102`, `border 224,142,16`, `starCol 186,104,8`, `2.4px`)
  - **`Special`:** Ruby Fire + Royal Gold (`bg 246,78,52 → 178,22,42`, `border 248,198,56`, `textCol White`, `starCol 255,232,118`, `textStrokeCol 110,14,24`, `2.6px`, แสดง `★★★★★★`)
  - **`Secret`:** Obsidian Midnight + Neon Cyan (`bg 28,38,68 → 14,18,36`, `border 42,224,248`, `textCol White`, `starCol 108,244,255`, `textStrokeCol 8,14,28`, `2.6px`, แสดง `★ ??? ★` — เปลี่ยนจาก `✦` เป็น `★` เพื่อป้องกันปัญหาฟอนต์ Roblox แสดงเป็นกล่องสี่เหลี่ยม tofu)
  - **`Limited`:** Rose-Pink (`bg 255,238,248 → 254,200,228`, `border 236,92,162`, `2.2px`)

### อัปเดตเพิ่มเติม (Custom-Illustrated 2D Pig Rarity Badges — 8 Assets & 7 Studio Scripts)
- สกัดป้าย 2D Illustrated Rarity Badges พื้นใสทั้ง 8 ระดับด้วย `tools/extract_rarity_badges.py` ไปยัง `assets/ui/rarity_badges/` และอัปโหลดขึ้น Roblox Cloud เรียบร้อย:

| Rarity Tier | Local File | Roblox Asset ID | Stars / Emblem |
|---|---|---|---|
| `Common` | `assets/ui/rarity_badges/badge_common.png` | `rbxassetid://103888024511281` | `COMMON ★` (Warm Wood/Bronze) |
| `Uncommon` | `assets/ui/rarity_badges/badge_uncommon.png` | `rbxassetid://73611875261556` | `UNCOMMON ★★` (Emerald Leaf) |
| `Rare` | `assets/ui/rarity_badges/badge_rare.png` | `rbxassetid://129198051865868` | `RARE ★★★` (Sapphire Gem) |
| `Epic` | `assets/ui/rarity_badges/badge_epic.png` | `rbxassetid://139922164057130` | `EPIC ★★★★` (Amethyst Star) |
| `Legendary` (`Legend`) | `assets/ui/rarity_badges/badge_legendary.png` | `rbxassetid://78703723400675` | `LEGEND ★★★★★` (Royal Gold Wings & Crown) |
| `Special` | `assets/ui/rarity_badges/badge_special.png` | `rbxassetid://85181414077741` | `SPECIAL ★★★★★★` (Ruby Fire & Royal Gold Heart) |
| `Secret` | `assets/ui/rarity_badges/badge_secret.png` | `rbxassetid://113855136748411` | `SECRET ★ ??? ★` (Obsidian Midnight & Neon Cyan Crystal) |
| `Limited` | `assets/ui/rarity_badges/badge_limited.png` | `rbxassetid://125740558931352` | `LIMITED` (Rose-Pink Ribbon Crest) |

- นำ `RARITY_BADGE_IMAGES` ไปแสดงผลด้วย `ImageLabel` (`BackgroundTransparency = 1`, `ScaleType = Enum.ScaleType.Fit`) ใน `PigMarketUI` (`RarityBadge` `108x42` ด้านบนซ้าย + `PortraitBox` ขยับลงเป็น `Y=50` ไม่ทับป้าย, และ `RarityGrid` 6 ป้ายฝั่งขวา) รวมถึงซิงก์ไปทุกหน้า UI ที่เกี่ยวข้องใน Studio (`GameHUD` น้องหมูของฉัน & Piggy Collection, `PigInspectController` ข้อมูลหมู, `PigRarityConfig`, `PigInformationText`, `RewardsAndAdminUI`, `AdminConsoleUI`)

## 3. ผลทดสอบ QA (Code Review & Roblox Studio Play Mode 4 หน้าจอ)
- **Code Diff Review:** ตรวจสอบ `git diff -- src/Client/UI/PigMarketUI.client.lua` และไฟล์ asset/script ใหม่ทั้งหมดแล้ว โค้ดสะอาด กระชับ ไม่มีการอ้างอิงค้าง
- **Play Mode Visual QA (`screen_capture` ครบ 4 หน้าจอหลัก):**
  1. **ร้านขายหมู (`PigMarketUI`)**: ป้าย `COMMON ★` มุมซ้ายบนและป้าย 6 ระดับฝั่งขวา (`UNCOMMON`..`SECRET`) แสดงอาร์ต 2D คมชัด ไม่ทับกรอบรูปหมู 3D ไม่ตัดขอบ พร้อมคำแนะนำ 3 ขั้นตอน `"วิธีหาหมูระดับหายาก"`
  2. **น้องหมูของฉัน (`GameHUD`)**: การ์ดหมูแสดงป้าย Illustrated Badge (เช่น `UNCOMMON ★★`) บนมุมล่างรูปหมูเข้ากับสีพื้นการ์ดพาสเทลอย่างกลมกลืน
  3. **ข้อมูลหมู (`PigInspectController`)**: แสดงป้าย Illustrated Badge ด้านบนการ์ดหมู 3D และชื่อความหายากภาษาอังกฤษมาตรฐาน (`Uncommon`)
  4. **สมุดสะสมหมู (`Piggy Collection` ใน `GameHUD`)**: แท็บด้านบนทั้ง 8 ระดับใช้เฉดสีแยกชัดและชื่อภาษาอังกฤษมาตรฐาน พร้อมป้าย Illustrated Badge ในช่อง `PIGGY DETAILS` ไม่ล้นและไม่มี error ใน Console

## 4. สิ่งที่ยังค้าง
- กด Publish (`Alt+P`) ใน Roblox Studio เมื่อพร้อมปล่อยอัปเดตจริง
