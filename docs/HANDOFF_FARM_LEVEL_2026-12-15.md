# Hand-off — ระบบเลเวลฟาร์ม (Farm Level / EXP) 2026-12-15

> **กฎโปรเจกต์ (owner สั่ง 2026-12-15):** ไอคอนทุกอันที่แสดงในเกมต้อง **เจนรูปใหม่** แล้วอัปโหลดเป็น ImageLabel asset — **ห้ามใช้ emoji** ใน UI/ข้อความของเกม

## แยกจากระบบเดิม
- `FarmLevel` เดิม (attribute + `Economy.FarmLevel`, ป้าย "Lv.2 • 5/7" ใน GameHUD) = **เลเวลอัปเกรดฟาร์ม 1–5** ไม่ได้แตะ
- ระบบใหม่ใช้ชื่อ `FarmExp*` ทั้งหมด:
  - เซฟ: `Economy.FarmExpLevel`, `Economy.FarmExp`, `Economy.FarmExpTotal` (PigDataStore copy Economy ทั้งก้อนอยู่แล้ว → เซฟอัตโนมัติ)
  - Daily: `Store.Daily(player).FarmExpCare` (นับ EXP ดูแลหมูต่อวัน รีเซ็ตตามวันไทย)
  - Player attributes: `FarmExpLevel`, `FarmExp`, `FarmExpToNext`, `FarmExpTotal`
  - RemoteEvent: `ReplicatedStorage.Remotes.FarmLevelEvent` (server → client: `"Exp"`, `"LevelUp"`)

## ไฟล์
| Studio | Repo |
|---|---|
| `ReplicatedStorage.Shared.Config.FarmLevelConfig` | `src/Shared/Config/FarmLevelConfig.lua` |
| `ServerScriptService.Services.FarmLevelService` | `src/Server/Services/FarmLevelService.lua` |
| `StarterPlayer.StarterPlayerScripts.UI.FarmLevelUI` | `src/Client/UI/FarmLevelUI.client.lua` |
| hooks ใน 11 สคริปต์ (แท็ก `[FarmLevel 2026-12-15]`) | 6 ไฟล์ใน `src/` แก้ตรง, ที่เหลือดู `docs/PATCHES_FARM_LEVEL_2026-12-15.md` |
| — | `tools/generate_farm_level_icons.py`, `assets/ui/farm_level/*.png`, `assets/ui/farm_level/preview/*.jpg` |

## สูตรเลเวล
- เลเวลสูงสุด 50
- EXP ที่ต้องใช้เลเวล L → L+1 = `max(100, ปัดสิบ(60 × L^1.4 + 40))` → Lv1 100, Lv2 200, Lv5 610, Lv10 1,550, Lv20 4,020, Lv49 ~14,000

## EXP แต่ละกิจกรรม
| กิจกรรม | EXP | กันฟาร์ม |
|---|---|---|
| ให้อาหาร (ต่อหมู 1 ตัวที่กิน) | 4–28 ตามระดับอาหาร (รำข้าว 4 … แอปเปิลทอง 28) | หมูตัวเดิม 60 วิ + เพดานรายวัน |
| หมูดื่มน้ำ | 2 | หมูตัวเดิม 120 วิ + เพดานรายวัน |
| อาบน้ำหมู | 6 | หมูตัวเดิม 180 วิ + เพดานรายวัน |
| ลูบหมู | 3 | หมูตัวเดิม 90 วิ + เพดานรายวัน (+คูลดาวน์ลูบเดิมของเกม) |
| หมูโต Juvenile / Adult | 25 / 50 | หมูตัวเดิมขั้นเดิมครั้งเดียว |
| ผสมพันธุ์ / คลอด | 20 / 40 | ผสม: หมูตัวเดิม 60 วิ |
| ผจญภัย ชนะด่าน 1–4 / แพ้ | 20 / 35 / 55 / 80 / แพ้ 5 | จำกัดรอบผจญภัยของเกมเดิม |
| สำรวจ / สำรวจทีม | 30 / 40 | — |
| ตีบอสโลก / ล้มบอส | 3 / 60 | ตี: 8 วิต่อผู้เล่น + เพดานรายวัน |
| ส่งออเดอร์ NPC | 40 | — |
| โรงงาน: หมูเสร็จ / คราฟต์ | 15 / 10 | — |
| ขายหมู | 10 | — |
| ล็อกอินรายวัน | 50 | วันละครั้ง |

**เพดานรายวัน:** EXP จากดูแลหมู (ให้อาหาร/น้ำ/อาบ/ลูบ/ตีบอส) รวมไม่เกิน 2,500 ต่อวัน

## รางวัลเลเวลอัป
- ทุกเลเวล: เหรียญ `100 + 20 × เลเวลใหม่`
- ทุก 5 เลเวลได้ไอเทมเพิ่ม (ถุงอาหารระดับสูงขึ้น + ไอเทมพิเศษ), ถ้ากระเป๋าเต็มส่งเข้า Mail
- ฉายา: 1 ชาวไร่มือใหม่, 5 คนเลี้ยงหมูขยัน, 10 เจ้าของฟาร์มน้อย, 20 ผู้เชี่ยวชาญหมู, 30 ปรมาจารย์ฟาร์ม, 40 ตำนานแห่งหุบเขา, 50 ราชาฟาร์มหมู

## ไอคอน (เจนใหม่ทั้งหมด, `tools/generate_farm_level_icons.py`)
Badge 131048406695813 · ExpOrb 127278994658917 · LevelUpBurst 94200146154351 · RewardChest 83855101816678 ·
Feed 73966094749926 · Water 102001872009172 · Bath 124406687653562 · Pet 133375462175490 · Adventure 111050854025411 ·
Growth 97690394352745 · Breed 118090180643445 · Order 128481044038967 · Factory 110549046880078 · Login 79493411832673

## UI
- **HUD**: การ์ดใต้แถบเหรียญ/แคนดี้/คอก (ไอคอนดาว+เลข, "เลเวลฟาร์ม N", แถบ EXP) กดเปิดหน้าต่างข้อมูล
- **+EXP**: ป๊อปอัปไอคอนกิจกรรม + "+N EXP" มุมขวา
- **Level Up**: แสงวิ้ง + ป้ายเลเวลใหญ่ + ฉายาใหม่ + ชิปรางวัล (เหรียญ/ไอเทม) + ปุ่ม "เยี่ยมเลย!" รอให้หน้าโหลดหายก่อน, หลายเลเวลแสดงต่อคิว
- **หน้าต่างข้อมูล**: เลเวล/ฉายา/แถบ EXP, รางวัลเลเวลถัดไป, วิธีได้ EXP (ไอคอนทุกแถว), หมายเหตุเพดานรายวัน
- TH/EN ตาม `Localization.GetLanguage`, ลงทะเบียนกับ `HudLayoutGuard`, ย่อขนาดตามจอมือถือ
- ไม่มี emoji (หัวข้อในหน้าต่างข้อมูลใช้ไอคอน RewardChest / ExpOrb แทน)

## การทดสอบ (Studio Play)
- ลูบหมูผ่าน remote จริง +3, ลูบซ้ำ = คูลดาวน์ ไม่ได้ EXP ✓
- ให้อาหารรางจริง (แอปเปิลทอง) หมู 4 ตัว = +28 ×4, Lv1 56 → Lv2 68/200 ✓
- AddExp ทดสอบ Pet/Feed/Adventure/BossHit/คูลดาวน์/source ผิด ✓
- เลเวลอัปหลายขั้น (+2000 → Lv6, เหรียญ +900) + ป๊อปอัปต่อคิว + รางวัล Lv5 ✓
- เซฟ: Store.Close → Store.Open → ค่าเดิม (2/103/203) ✓
- มือถือ iPhone 14: HUD การ์ดใต้แถบไม่ทับ, ป๊อปอัป +EXP ✓
- Console: ไม่มี error จากระบบนี้

## ยังค้าง / ต่อยอด
- Owner ต้อง Publish place เอง
- ปุ่ม Admin "Set Level" ยังไม่ทำ (มี `FarmLevelService.SetLevel(player, level, exp)` พร้อม)
- Leaderboard เลเวลฟาร์มยังไม่ทำ
- ป้าย "Lv.N • หมู/คอก" ของ GameHUD เป็นเลเวลอัปเกรดฟาร์ม อาจสับสนกับเลเวลฟาร์มใหม่ — พิจารณาเปลี่ยนข้อความ
- เสียงเลเวลอัป: เล่นเมื่อมี `SoundService.LevelUp` (ยังไม่มีในเกม)

## วิธีย้อนกลับ
- ลบ `FarmLevelService` / `FarmLevelUI` / `FarmLevelConfig` และเอาบรรทัด `.Start()` ใน `Main` ออก — hooks ทุกจุดใช้ `pcall(require)` จะไม่พัง
- หรือคืนสคริปต์จาก `ServerStorage.Backups.FarmLevel_2026-12-15` (ระวัง: Main/HudLayoutGuard ในแบ็กอัปยังไม่มีบรรทัด CoopBooth ที่อีกงานเพิ่มทีหลัง)
