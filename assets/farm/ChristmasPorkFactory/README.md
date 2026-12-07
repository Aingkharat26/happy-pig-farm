# Christmas Pork Factory (LV.1 – LV.5)

## ไฟล์หลัก
| ไฟล์ | คืออะไร |
|---|---|
| `Christmas_Pork_Factory.blend` | โปรเจกต์ Blender ที่แก้ไขได้ทั้งหมด (5 เลเวล, 4 Actions, กล้อง, ไฟ) |
| `renders/Preview_LV01..05.png` | ภาพตัวอย่างแต่ละเลเวล (1920×1080, กล้องตัวเดียวกัน) |
| `renders/Upgrade_LV0X_to_LV0Y.mp4` | วิดีโออัปเกรด 4 คลิป (1280×720, 60 fps, 252 เฟรม = 4.2 วินาที) |
| `export/Christmas_Pork_Factory_LV01..05.fbx` | โมเดลพร้อม import เข้า Roblox แยกทีละเลเวล |
| `export/FactoryUpgradeData.lua` + `FactoryUpgradePlayer.lua` | ModuleScript สำหรับเล่นแอนิเมชันอัปเกรดด้วย TweenService |
| `export/Christmas_Pork_Factory_tweens.json` | ข้อมูลตำแหน่ง/pivot/ขนาดทุกชิ้น และคีย์แอนิเมชัน (หน่วย studs) |
| `scripts/` | สคริปต์ที่สร้างทั้งหมด (`build_factory.py` สร้างไฟล์ .blend ใหม่ได้ทุกเมื่อ) |

## ขนาดและตำแหน่ง
- หน่วย: เมตร, 1 stud = 0.28 m (ตามสเปค Roblox)
- กรอบสูงสุดของแปลง: 30 × 26 × 26 studs (8.4 × 7.28 × 7.28 m) วัดจากช่อง ProcessingFactory เดิมใน Farm 1 (แปลง 80×80 studs)
- LV.5 ใช้จริง 29.9 × 22.2 × 19.3 studs (กว้าง × ลึก × สูง) ไม่รวมควัน
- จุดกำเนิด (0,0,0) = กลางช่องโรงงานที่พื้น, ด้านหน้า = -Y ใน Blender (= +Z ใน Roblox)
- LV.1 อยู่ที่เดิมทุกเลเวล, ส่วนต่อเติมขยายไปทางขวา ด้านหลัง และขึ้นด้านบน

## Collections
`Factory_Common` (แผ่นหิมะ, หิมะตก) · `Factory_LV01`..`Factory_LV05` (แต่ละอันมีเฉพาะชิ้นที่เลเวลนั้นเพิ่ม) · `Render_Setup` (กล้อง, แสง, พื้นสำหรับเรนเดอร์)

## Actions (60 fps)
| Action | เฟรม |
|---|---|
| Upgrade_LV01_to_LV02 | 1–252 |
| Upgrade_LV02_to_LV03 | 301–552 |
| Upgrade_LV03_to_LV04 | 601–852 |
| Upgrade_LV04_to_LV05 | 901–1152 |

แต่ละ Action ตั้ง Manual Frame Range ไว้ และมี marker บน timeline เล่นทีละคลิปได้โดยตั้ง frame range ตามตาราง
สถานะเลเวลเต็ม: LV1 = เฟรม 1, LV2 = 280, LV3 = 580, LV4 = 880, LV5 = 1180
Action วนซ้ำ (FX): FX_Snowfall, FX_ChimneySmoke_LV03, FX_ConveyorLine_LV04, FX_Fans_LV05, FX_RefrigerationSteam_LV05

## ใช้ใน Roblox
1. Import `Christmas_Pork_Factory_LV05.fbx` ด้วย 3D Importer (หน่วยไฟล์ = เมตร) จะได้ทุกชิ้นเป็น MeshPart ชื่อเดียวกับใน Blender
2. ใส่ `FactoryUpgradeData` และ `FactoryUpgradePlayer` เป็น ModuleScript คู่กัน
3. `Player.setLevel(model, n)` ซ่อน/แสดงตามเลเวล, `Player.play(model, "Upgrade_LV01_to_LV02")` เล่นอัปเกรด
4. สีอยู่ใน vertex color ของแต่ละ mesh (ไม่มีรูป texture) ไฟ/ควัน/หิมะตก ให้ใช้ PointLight / ParticleEmitter ใน Roblox แทน
