# Hand-off: Mecha Pig ↔ White Tiger Transformer V2 (Blender)

- **วันที่:** 2026-12-08
- **เครื่องมือ:** Blender 5.3.0 เท่านั้น (bpy, bmesh, Armature, Drivers, Constraints, Geometry Nodes, Shader Nodes) ทำสดใน Blender ที่เปิดอยู่ผ่าน socket ของ add-on (`P025_SleighPig/scripts/blender_live.py`)
- **สถานะ:** งานใน Blender ครบตาม master prompt V2 แล้ว แก้รอบ 2 ตามภาพอ้างอิงทุกมุม และแก้รอบ 3 ตามภาพ turnaround (Ref03) ครบ 5 มุมแล้ว (ดูหัวข้อ 0) **นำเข้า Roblox Studio แล้วเป็นหมูตัวใหม่ P030** (หัวข้อ 11, TeamCreate v437) ไม่ได้แตะ P026 (V1)
- **ไฟล์หลัก (local):** `D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2\Mecha_Pig_White_Tiger_Transformer_V2.blend` (22.8 MB, pack รูปที่เป็นไฟล์ครบทุกรูป, เปิดซ้ำแบบ headless ตรวจแล้ว: 259 objects, 306 bones, 13 actions, game mesh 19,856 tris)
- **ไฟล์ V1 ต้นฉบับไม่ถูกเขียนทับ:** `...\Mecha_Pig_White_Tiger_Transformer\Mecha_Pig_White_Tiger_Transformer.blend`
- **FBX เกม (local):** `...\V2\export\MechaPigWhiteTiger_Game.fbx` (41.8 MB) + โฟลเดอร์ `.fbm` texture
- **ใน repo:** `assets/pigs/MechaPigWhiteTiger/V2/` (สคริปต์, ภาพ JPG, ชีต, texture, วิดีโอ, `TRANSFORMATION_MAP.md`, `stats.json`, `qa_game_model.json`)
  - ไม่ได้ใส่ `.blend` (25 MB) และ `.fbx` (44 MB) ลง git เพราะใหญ่ สร้าง FBX ใหม่ได้จาก `.blend` ด้วย `v2_export.py`
  - ไฟล์ V1 (P026) ใน `assets/pigs/MechaPigWhiteTiger/` เดิมไม่ได้แก้
  - ภาพเทียบกับภาพอ้างอิงของรอบ 2 อยู่ใน `V2/review_round2/`  `cmp_r22_pig` / `cmp_r22_tiger` (มุม hero, ข้าง, หน้า + ภาพอ้างอิง), `cmp_r22_cu` (ภาพใกล้หัวทั้งสองร่าง), `sheet_tf_r22` (เฟรมการแปลงร่าง วิ่ง กระโดด), `game_r22` (เวอร์ชันเกม)
  - ภาพเทียบรอบ 3 อยู่ใน `V2/review_round3/`  `turn_t1` ถึง `turn_t11` (แถว: ภาพอ้างอิงหมู, โมเดลหมู, ภาพอ้างอิงเสือ, โมเดลเสือ  คอลัมน์: หน้า ข้าง หลัง บน 3/4), `Ref03_Turnaround_Sheet` `side_cmp_t11` (มุมข้างเสือเทียบภาพ) และ `r3csteps_sheet` (การแปลงร่างทุก 0.1)
- **สำรองรอบ 1:** `V2\backup_round1_Mecha_Pig_White_Tiger_Transformer_V2.blend`

---

## 0. รอบ 3: เทียบกับภาพ turnaround (Ref03) ทุกมุม

ผู้ใช้ส่งภาพ turnaround (`V2/reference/Ref03_Turnaround_Sheet.png`: หมูและเสือ มุมหน้า ข้าง หลัง บน 3/4) และให้ดูทุกมุม รอบนี้ทุกครั้งที่แก้จะเรนเดอร์ครบ 5 มุมทั้งสองร่างแล้ววางเทียบกับภาพอ้างอิงในแผ่นเดียว
- `v2_turnaround.py` (ใน Blender, ตั้ง `TAG`) เรนเดอร์ `renders/checks/ta_<TAG>_<pig|tiger>_<view>.png` พื้นหลังโปร่งใส กล้อง ortho พอดีกรอบ
- `turnaround_cmp.py TAG` (Python ระบบ + Pillow) รวมเป็น `renders/checks/turn_<TAG>.png`

**ร่างหมู**
- ขายาวขึ้น (เท้าต่ำลง 0.10 m) หัวใหญ่ขึ้น 1.22 เท่า (`pscale` ใหม่ของ `Head_CTRL`) ลำตัวแคบลง
- สีตามภาพ: ลำตัวเข้ม ไหล่ขาว แถวแผ่นขาวตามแนวสันหลัง หน้าผากกับสะโพกเป็นสีกราไฟต์ (object attribute `pig_dark` ใน `M_Ceramic_White_Tiger_Stripes` จางหายตอนแปลงเป็นเสือ)
- หูใหญ่ขึ้น 1.25 เท่า (`pscale` ของ `Head_Ear_Tip_*`) ด้านในหูสีเข้ม (`M_Ear_Inner_Titanium` #23282F)

**ร่างเสือ**
- ขาหน้าย่อหมอบและกว้างขึ้น หัวใหญ่ขึ้น 1.18 เท่า ลายลำตัวหนาขึ้น
- คอและหัวยกขึ้น 0.10 m ตามที่ผู้ใช้ทัก (`Neck_CTRL` T ปลาย z 0.615, `Head_CTRL` T z 0.615→0.59) หัวสูงเกือบเท่าแนวหลังเหมือนภาพข้าง
- มุมข้างตามที่ผู้ใช้ทักว่าไม่ตรง: ขาหน้ายื่นไปข้างหน้า (ศอกพับใต้อก y -0.31, ข้อมือ/อุ้งเท้าไปข้างหน้า 0.11 m เท้าหน้าอยู่ใต้หัว) ไหล่เป็นโหนกสูงสุดแล้วลาดไปก้น (`Armor_Withers_Plate` เปลี่ยนเป็นแผ่นโดมกว้าง 0.58 m ยอด z 0.945 ร่างหมูย่อ 0.5 เก็บในตัว) อ้าปากกว้างขึ้น (`Jaw_CTRL` RX -20)
- ลายบนขาทุกท่อน (ปลอกขาชั้นนอกมีลายแล้ว) ลายข้างหัว 3 เส้นต่อข้าง (`Head_Skull_Core`)
- ด้านหลัง: เพิ่ม `Armor_Rump_Rear_Plate` (กระดูก `Armor_Rump_Rear`) แผ่นขาวมีลายปิดโครงสะโพก ร่างหมูเก็บอยู่ในตัว (ย่อ 0.3) ฝาก้นดำของหมูย่อหายไป (`tscale` 0.10)
- หางออกจากสะโพกต่ำกว่าเดิม แล้วโค้ง S ปลายงอมาข้างหน้า
- เช็กการแปลงร่างทุก 0.05 (`v2_steps.py`): ไม่มีชิ้นกระโดดหรือหลุด เท้าติดพื้นทั้งสองร่าง

**ที่ยังต่างจากภาพอ้างอิง (รู้แล้ว)**
- เสือ: ลายลำตัวยังเป็นแถบตั้ง ไม่เฉียงกว้างแบบภาพ อกยังตื้นกว่าภาพ หางยังสูงกว่าภาพเล็กน้อย
- หมู: หัวยังกว้างแบนกว่าภาพ มุมบนยังเห็นแผ่นขาวเป็นสี่เหลี่ยมใหญ่ ไม่ได้แบ่งเป็นแผ่นย่อยเหมือนภาพ
- QA เวอร์ชันเกมยังเจอชิ้นซ้อนกัน (z-fighting) ตอนร่างหมู เพราะชิ้นของเสือเก็บซ้อนอยู่ในตัว เหมือนรอบ 2

## 0b. รอบ 2: แก้ตามภาพอ้างอิงทุกมุม

ผู้ใช้ทักว่ารอบแรกไม่ได้เทียบภาพอ้างอิงทุกมุม รอบนี้เทียบ hero / ข้าง / หน้า / หลัง / บน / ภาพใกล้หัว ทุกครั้งที่แก้ (`check_all.ps1 -Tag rN`)

**ร่างหมู**
- ตัวกลมขึ้น (ลำตัวทรงถังโค้งกว่าเดิม) ลายขาวดำเป็นแผ่น ปุ่มข้อต่อไหล่/สะโพกโผล่ให้เห็น
- จมูกยาวขึ้นราว 3.5 ซม. หน้าขาวมีแถบดำพาดตา หางม้วนเห็นชัด กีบใหญ่ขึ้น
- หูกว้างขึ้น ปลายแหลม (เดิมผอมสูงคล้ายหูกระต่าย)

**ร่างเสือ**
- ลำตัวกว้างขึ้น ท้องคอดขึ้นไปทางสะโพก ลายหนาขึ้นและเฉียงไปด้านหลัง อุ้งเท้าและเล็บใหญ่ขึ้น ขาห่างกันขึ้น
- ลายเสือโผล่ตามการแปลงร่าง: node `StripeReveal` ใน `M_Ceramic_White_Tiger_Stripes` ขับด้วย TA (เริ่ม 0.30 เต็มที่ 0.65) ชิ้นที่ชื่อมี `_Pig_` (ยกเว้นแก้ม) มี attribute `stripe_always` = 1 ลายของหมูจึงอยู่ตลอด
- พุงไม่เป็นแผ่นดำใหญ่แล้ว: แผ่นอานหมูสีดำหมุนลงไปเป็นเกราะท้องแล้วหดเหลือ 0.75 (`tscale` ใหม่ใน `v2_rig.Bone`, driver ที่ scale ของ `MCH_TF_Armor_Saddle_*`) จึงซ่อนอยู่ใต้แถบเอว
- หน้า: ลายหน้าผาก คิ้ว ใบแก้ม หนาขึ้น และมีลายเฉียงสองเส้นบนแผ่นแก้ม (ซ่อนในร่างหมู)
- หาง: ออกจากสะโพกต่ำเกือบขนาน แล้วโค้งขึ้นเป็นรูป S ปลายงอไปข้างหน้า (เดิมตั้งตรงขึ้นฟ้า)
- `Mech_Chest_Frame` เปลี่ยนเป็นเซรามิกขาว ไม่มีลูกกลมดำโผล่ระหว่างคอกับไหล่

**ที่ยังต่างจากภาพอ้างอิง (รู้แล้ว)**
- หมู: ขาสั้นกว่าภาพอ้างอิง (ในภาพขายาวราว 1/3 ของความสูง) แผ่นแก้มยังดูเหลี่ยม หัวยังมีขอบหมวกที่หน้าผาก
- เสือ: ลำตัวด้านบนยังแบนตรง ไม่มีโหนกไหล่ และยืนตรง ไม่ได้ย่อตัวเหมือนภาพ
- ขาเสือหนากับขาหมูเรียวขัดกัน เพราะเป็นชิ้นเดียวกันที่ยืด/หด

---

## 1. ตัวเลขที่ตรวจแล้ว

| รายการ | ค่า |
|---|---|
| ชิ้นส่วนกลไก (render master) | 161 ชิ้น, 197,100 tris |
| Armature `ARM_Mecha_Pig_WhiteTiger` | 306 bones (143 deform) |
| Drivers | 574 ตัว (armature + วัสดุ + VFX) |
| VFX objects | 68 ชิ้น (Energy 31, Electricity 24, Sparks 8, Trails 5) |
| วัสดุ | 12 แบบ (`M_Ceramic_White`, `M_Ceramic_White_Tiger_Stripes`, `M_Ice_Blue_Glow`, `M_Claw_Chrome` ฯลฯ) |
| แอนิเมชัน | 13 actions ที่ 30 FPS |
| ขนาดร่างหมู (TA 0) | 0.56 × 1.06 × 0.89 m (รวมหู) |
| ขนาดร่างเสือ (TA 1) | 0.71 × 2.10 × 1.49 m (รวมหาง) |
| Objects ในไฟล์ | 259 |
| เวอร์ชันเกม `SM_MechaPigWhiteTiger_Game` | 19,856 tris (ต่ำกว่า 20k ต่อ mesh), 10,876 verts, 1 วัสดุ `M_Game_Atlas`, 143 vertex groups |
| Atlas | 2048² × 5 แผ่น (BaseColor, Normal, Roughness, Metallic, Emission) |
| FBX (import กลับตรวจแล้ว) | 1 armature 290 bones, 1 mesh 19,854 tris, 13 actions, 5 images |

## 2. การควบคุม

เลือก `ARM_Mecha_Pig_WhiteTiger` → Pose Mode → `Root_CTRL` → Custom Properties

- **`TransformAmount`** 0 = ร่างหมู, 1 = ร่างเสือขาว ขับกลไกจริงทุกชิ้น (ไม่มีการซ่อน/สลับร่าง)
- **`EnergyPulse`** เรืองแสงรอยต่อ ตา แกนพลังงาน และสายฟ้า
- **`RunTrail`** แถบพลังงานตอนวิ่ง
- **`Shockwave`** คลื่นกระแทกที่พื้น
- ถ้าจะเลื่อน TransformAmount เองต้องถอด action ที่ใส่อยู่ออกก่อน

ทุกข้อต่อที่ขยับเป็นกระดูกคู่ (ตัวควบคุม + `MCH_TF_*`) ค่า TA ขับ `MCH_TF_*` ผ่าน driver curve ที่มีช่วงเวลาของตัวเอง ชิ้นส่วนแข็งผูกกับกระดูกตรงๆ จึงไม่ยืดหรือบิดเบี้ยว ลูกสูบใช้ Damped Track ข้อพับข้อมือ/ข้อเท้าหลังใช้ IK

## 3. Collections

`00_Reference_Images`, `01_Master_Character` (160 ชิ้นแบ่งเป็น `02_Shared_Mechanical_Core` ถึง `09_Tail_Mechanisms`), `10_Armature`, `11_Transformation_Controls`, `12_VFX_Energy`, `13_VFX_Electricity`, `14_VFX_Sparks`, `15_VFX_Trails`, `16_Optimized_Game_Model`, `17_Studio_Lighting`, `18_Preview_Cameras`, `19_Validation`

`16_Optimized_Game_Model` ซ่อนใน viewport ไว้ เพราะซ้อนทับกับชิ้น render

## 4. แอนิเมชัน (30 FPS)

| Action | เฟรม |
|---|---|
| PIG_IDLE | 1–91 |
| PIG_WALK | 1–37 |
| PIG_RUN | 1–25 |
| PIG_JUMP | 1–31 |
| TRANSFORM_PIG_TO_TIGER | 1–151 |
| TRANSFORM_TIGER_TO_PIG | 1–151 |
| TIGER_IDLE | 1–91 |
| TIGER_WALK | 1–43 |
| TIGER_RUN | 1–25 |
| TIGER_SPRINT | 1–19 |
| TIGER_JUMP | 1–37 |
| TIGER_ROAR | 1–61 |
| FULL_TRANSFORMATION_LOOP | 1–481 |

ช่วงของการแปลงร่าง 151 เฟรม: ปลุกพลังงาน 1–15, ปลดล็อกเกราะ 16–35, ขยายลำตัว 36–65, ขาและอุ้งเท้า 66–95, หัวและหาง 96–120, ล็อกเกราะ 121–140, เสือตื่น 141–151 (รายละเอียดทีละชิ้นใน `TRANSFORMATION_MAP.md`)

## 5. VFX (Blender เท่านั้น)

รอยต่อเรืองแสง, วงแหวนข้อต่อ, พลังงานไหลตามสันหลัง, วงแหวนโฮโลแกรม, คลื่นกระแทกที่พื้น, สายฟ้า, ประกายไฟ (Geometry Nodes ที่จุดข้อต่อ), แถบพลังงานตอนวิ่ง, เอฟเฟกต์คำราม ทุกอย่างขับด้วย property ของ `Root_CTRL`

**ใช้ใน Roblox ไม่ได้ตรงๆ:** driver และ Geometry Nodes ไม่ออกไปกับ FBX ถ้าจะลงเกมต้องทำ VFX ใหม่ในเอนจิน (Beam / ParticleEmitter / Highlight)

## 6. ผลงานที่ส่ง

- **ภาพ 20 ภาพ** `V2/renders/`: 01–05 ร่างหมู (หน้า ข้าง หลัง บน 3/4), 06–10 ร่างเสือ, 11–14 ภาพใกล้ (หัว ไหล่ อุ้งเท้า หาง), 15–18 ระหว่างแปลงร่าง 25/50/75/100%, 19 คำราม + VFX, 20 เปรียบเทียบหมู/เสือ
- **ชีต 4 แผ่น** (3840×2160) `V2/sheets/`: A Main Concept, B Turnaround, C Transformation Sequence, D Component Breakdown
- **วิดีโอ 5 คลิป** (1280×720 H.264) `V2/videos/`: Pig_Idle_Preview, Pig_To_Tiger_Preview, Tiger_Run_Preview, Tiger_To_Pig_Preview, Full_Transformation_Loop
- **แผนที่การแปลงร่าง** `TRANSFORMATION_MAP.md` วัดจากไฟล์จริงทั้ง 160 ชิ้น: เกาะกับชิ้นไหน เลื่อนกี่ ซม. หมุนกี่องศา ขยับช่วงเฟรมไหน
- **เวอร์ชันเกม** + texture 5 แผ่น + FBX

## 7. ลำดับสคริปต์ (สร้างใหม่ได้ทั้งหมด)

รันใน Blender ที่เปิดอยู่ด้วย `python ...\P025_SleighPig\scripts\blender_live.py <script.py>` ยกเว้นที่บอกว่า headless

1. `v2_stageA_setup.py` บันทึกเป็นไฟล์ V2 แยกจากต้นฉบับ, สร้าง collections, รูปอ้างอิง, กล้อง ortho
2. `v2_build.py` โครงกระดูก + rig + drivers + ชิ้นส่วนทั้งหมด + แสง (ใช้ `v2_lib`, `v2_rig`, `v2_parts_core`, `v2_torso`, `v2_head`, `v2_legs`, `v2_tail`, `v2_lighting`)
3. `v2_vfx.py` VFX ทั้งหมด
4. `v2_anim.py` แอนิเมชัน 13 ชุด (ตรวจด้วย `v2_anim_check.py`)
5. `v2_final.py` ภาพ 01–19 + ภาพเทียบ → `compose_20.py` (Python ระบบ + Pillow) → `sheets.py` ชีต A–D
6. `v2_videos.py` วิดีโอ (headless: `blender -b V2.blend -P v2_videos.py -- [ชื่อคลิป]`)
7. `v2_game.py` ตั้ง `STEP` = `mesh` → `bake` → `material` (ตัวเลือก `TARGET` ตอนนี้ใช้ 19500, `RESO`) แล้ว `run_game_check.py` เรนเดอร์ตรวจ และ `v2_qa_game.py` เขียน `qa_game_model.json`
   - แก้บั๊กรอบนี้: `STEP mesh` ต้องเปิด collection `16_Optimized_Game_Model` ใน viewport ไม่อย่างนั้น UV ไม่ถูก unwrap (สคริปต์เปิดให้เองแล้ว) และ `bake` เคยสร้างรูปใหม่ทุก pass ทำให้เหลือแค่ pass สุดท้าย (แก้แล้ว ใช้รูปเดียวทุก pass และไม่ใช้รูปที่ pack ค้างไว้)
8. `v2_export.py` FBX → ตรวจด้วย `verify_fbx.py` (headless)
9. `v2_map.py` สร้าง `TRANSFORMATION_MAP.md`

## 8. QA เวอร์ชันเกม

| ตรวจ | ร่างหมู (TA 0) | ร่างเสือ (TA 1) |
|---|---|---|
| ระยะจากพื้น | -0.0003 m | 0.0 m |
| คู่หน้าซ้อนกัน (z-fighting) | 1,262 คู่ | 194 คู่ |
| ชิ้นลอย (ไม่แตะชิ้นอื่น) | 20 | 27 |
| หน้าประกบหลังชนหลัง | 471 คู่ | 254 คู่ |
| จุดซ้ำ | 28 | 28 |

## 9. ข้อจำกัดที่รู้แล้ว (ยังไม่ได้แก้)

- **z-fighting ในร่างหมู** ส่วนใหญ่เป็นชิ้นเสือที่หดซ้อนอยู่ข้างในเกราะหมู (มองไม่เห็นจากข้างนอก) แต่ตัว master เองก็มีหน้าระนาบเดียวกันอยู่ด้านในด้วย
- **ชิ้นลอย 25–30 ชิ้น** เป็นหมุดและชิ้นเล็กที่วางชิดผิวแต่ไม่ได้ต่อกัน
- **จมูกหมูในเวอร์ชันเกมดูเหลี่ยม** หลังลด poly
- **UV** 2,656 islands ความละเอียดประมาณ 313 px/m บน atlas 2048 ถ้าต้องการคมกว่านี้ใช้ `RESO = 4096`
- **ลายเสือในเวอร์ชันเกมเป็น texture นิ่ง** ชิ้นที่ใช้ร่วมกัน (ไหล่ สะโพก แก้ม) จึงมีลายเสือติดอยู่ในร่างหมูด้วย ต่างจากตัว master ที่ลายค่อยๆ โผล่ ถ้าจะให้เหมือนต้องสลับ texture หรือ SurfaceAppearance ตอนแปลงร่างในเกม
- **แผ่นอานหดด้วย bone scale** FBX มี scale key แต่ Roblox ไม่น่าจะเล่น scale ของ bone ใน animation ได้ (ยังไม่ได้ทดสอบ) ถ้าไม่ได้ พุงเสือในเกมจะเห็นแผ่นดำเหมือนรอบแรก
- **ร่างหมูในตัว master** ชิ้นต่ำสุดจมพื้นประมาณ 7 มม. (เวอร์ชันเกมแก้แล้ว 0.0001 m)
- **Roblox:** ยังไม่ได้ทดสอบ FBX นี้ใน Studio, driver และ GN ไม่ออกไปกับ FBX (ทุก action ถูก bake เป็น bone keys)
- **ลิมิต triangle ต่อ mesh ของ Roblox:** โพสต์ใน DevForum (ไม่ใช่เอกสารทางการ) บอกราว 20k tris ต่อ mesh และบางโพสต์ของ skinned mesh บอก 10k ต่อ MeshPart รอบนี้ลดเวอร์ชันเกมเหลือ 19,827 tris ให้ต่ำกว่า 20k แล้ว ถ้าลิมิตจริงคือ 10k ยังต้องแยกเป็น 2 mesh

## 10. ถ้าจะนำลง Roblox ต่อ

1. import ด้วย 3D Importer (rig + animations) แล้วตรวจจำนวน bone และ tris ต่อ MeshPart ถ้า importer บอกว่าเกินลิมิต ให้แยกเป็น 2 mesh (ใช้ attribute `part_id` แยกได้) แล้ว export ใหม่
2. อัปโหลด texture 5 แผ่นเป็น SurfaceAppearance (Emission ใช้ผ่าน Neon หรือ Highlight แยก)
3. อัปโหลด 13 แอนิเมชันเป็น Animation asset
4. ทำ VFX ใหม่ในเอนจินตามชีต A/C
5. ตัดสินใจว่าจะแทน P026 (V1) หรือเป็นหมูตัวใหม่

(หัวข้อ 10 เป็นแผนเดิม ทำจริงแล้วตามหัวข้อ 11 ซึ่งต่างจากแผน: ใช้ GLB ที่สร้างจากสคริปต์ ไม่ใช่ FBX และเป็นหมูตัวใหม่ P030)

---

## 11. P030 ในเกม (Roblox Studio)

- **Place:** [BETA TEST] HAPPY PIG FARM (placeId 117448148254928) บันทึกแล้ว **TeamCreate v437** (v436 = ติดตั้งครั้งแรก, v437 = เสือวิ่งไปจริง) ยังไม่ได้ publish ให้ผู้เล่น
- **Template:** `ServerStorage.AssetTemplates.Pigs.Limited.P030_MechaTigerV2`
- **Registry:** `{"P030","MechaTigerV2","Mecha White Tiger Pig V2","หมูหุ่นรบเสือขาว V2","Limited",6,100,"Limited Event"}` motion `MechaTigerTransform`, BodyScale 1.65, ไม่มีเพศ, ผสมพันธุ์ไม่ได้
- **ไฟล์ใน repo:** `assets/pigs/MechaPigWhiteTiger/V2/roblox/`
  - `scripts/v2_roblox.py` export headless จาก V2 blend (ไม่ save ทับ): `blender -b Mecha_Pig_White_Tiger_Transformer_V2.blend -y -P scripts/v2_roblox.py` ได้ `P030_MechaTigerV2.glb` (1.5 MB), `P030_AnimPoses.json` (7.1 MB), `P030_Points.json`, `P030_Export.json`
  - `scripts/v2_animsaves_rbxm.py` สร้าง `P030_AnimSaves.rbxm` (KeyframeSequence 12 ท่า, 3.9 MB) จาก AnimPoses
  - `install_p030_template.lua` สคริปต์สร้าง template ใน Studio (Edit mode)
  - `ImportedPigSkin_P030_block.lua` สำเนาบล็อกที่ใส่ใน `ImportedPigSkin`
  - `tex/FX_P030_*.png` texture VFX, `screens/` ภาพทดสอบใน Play
  - ไม่ได้ใส่ GLB, AnimPoses.json, rbxm และ atlas 1024 ลง git (สร้างใหม่ได้จากสคริปต์ ไฟล์ local อยู่ที่ `...\V2\roblox\`)

### 11.1 ทำไมแยก 3 mesh
Roblox เล่น scale ของ bone ไม่ได้ ชิ้นที่ย่อ/ขยายระหว่างร่างจึงแยกเป็น MeshPart และ cross-fade ด้วย Transparency ตอนสลับร่าง
- **P030_Shared** (16,988 tris) ชิ้นที่ขนาดเท่ากันทั้งสองร่าง หัวทั้งกลุ่มต่างกันไม่ถึง 6% จึงใช้ขนาดกลาง k = 0.9835 (หัวในเกมคือ scale 1.20 ของ master ปรับเป็นค่ากลาง)
- **P030_PigOnly** (1,538) Rump_Cap, Saddle_L/R, Ear_Tip_L/R ขนาดร่างหมู
- **P030_TigerOnly** (2,652) Withers, Rump_Rear และสำเนา Saddle_L_T/R_T, Ear_Tip_L_T/R_T ขนาดร่างเสือ (bone `_T` แยก)
- เกณฑ์: ชิ้นที่ scale < 0.6 ในร่างใดร่างหนึ่งถือว่าเป็นของอีกร่าง
- rig แบน: bone ทุกตัวอยู่ใต้ Root ไม่มี rotation ตอน rest ท่าเก็บเป็น delta ในแกน Blender (Root ของ GLB หมุน (x,y,z)→(-x,z,y) แต่ bone ลูกใช้แกน Blender) หน่วย 1 m = 3.5 studs หัวหันไป -Z

### 11.2 ท่าและเวลา
- 12 ท่า 30 FPS: Pig_Idle, Pig_Walk, Pig_Run, Pig_Jump, Transform_Pig_To_Tiger, Tiger_Idle, Tiger_Walk, Tiger_Run, Tiger_Sprint, Tiger_Roar, Tiger_Jump, Transform_Tiger_To_Pig
- จุดสลับ mesh (TransformAmount ผ่าน 0.5): หมู→เสือ 2.133 s, เสือ→หมู 2.867 s (เก็บเป็น attribute `SwapToTiger` / `SwapToPig`)
- **TigerShow** (16.5 s, เล่นเองเป็นช่วงๆ, หลังตื่น, และตอนลูบ): Transform_Pig_To_Tiger 0–5 → Tiger_Roar 5–7 → Tiger_Run 7–9 → Tiger_Jump 9–10.2 → Tiger_Idle 10.2–11.5 → Transform_Tiger_To_Pig 11.5–16.5
- เดินปกติใช้ Pig_Walk/Run/Jump/Idle
- **เสือวิ่งไปจริง (v437):** ท่า Tiger_Run เป็นท่าวิ่งอยู่กับที่ server จึงขยับตัวหมูเองช่วง 7.0–10.2 s ของ TigerShow (`SHOW_RUN` ใน `ServerScriptService.Pigs.PigAI` + เงื่อนไข `AI.ShowRunning` ใน `PigService` ให้เรียก `AI.Move` ทุกเฟรม)
  - ความเร็ว 7.5 studs/s × scale (1.65 = 12.4 studs/s) วัดจากความเร็วที่เท้าเสือไถลไปข้างหลังตอนแตะพื้นใน Tiger_Run เท้าจึงไม่ลื่น ช่วง Tiger_Jump 6.0 × scale
  - เลือกจุดหมายในคอกที่ทางโล่ (Route.Clear + Ground.Sample) ถ้าชนรั้วหรือหมูตัวอื่นจะหาทางใหม่ เลี้ยวได้ 3.4 rad/s
  - ทดสอบใน Play: ลูบแล้วตัวอยู่กับที่ 0–7 s, วิ่งไป 31 studs ช่วง 7–10.2 s แล้วหยุดแปลงร่างกลับที่จุดใหม่
  - P026 ไม่ได้เปลี่ยน (`SHOW_RUN` มีแค่ P030)

### 11.3 VFX ในเอนจิน (ปิดได้ด้วย `Workspace.PigSpecialEffects = false`)
แสงที่แกนพลังงาน, ประกายไฟ, ไอน้ำ, ละอองแสง, วงเวทย์บนพื้น, คลื่นกระแทก, ระเบิดตอนสลับร่าง (แฟลช + ทรงกลม Neon), เสาแสง (Beam), แสงที่ตา, trail ที่เท้า 4 ข้างและหาง, โดมโล่ตาข่าย (ForceField), วงคลื่นเสียงตอนคำราม (0.55 / 0.78 / 1.0 s), emissive กระพริบ

### 11.4 Asset ID (creator userId 1224025393)
| ของ | Asset | Image |
|---|---|---|
| Rig (Model) | 135548562142122 | |
| AnimSaves (Model) | 77354887187798 | |
| BaseColor | 134783358859056 | 131979443413416 |
| Normal | 139855984527059 | 114757237778229 |
| Roughness | 71857877475029 | 125783009023320 |
| Metallic | 134336029298474 | 120984129630733 |
| EmissiveMask | 109897653594526 | 132852456542886 |
| FX Ring | 73130178418420 | 94277561701079 |
| FX Sigil | 121428965848234 | 111772099356211 |
| FX Hex | 103855531065930 | 117389825739622 |

ใช้ซ้ำจาก P025: Glow 81057301838675, Sparkle 135691831476461, Streak 70481746034386 (rig 121353741367197 และ AnimSaves ชุดแรกเป็นของที่อัปโหลดผิดทิศ ไม่ได้ใช้)

### 11.5 สคริปต์ที่แก้ใน Studio
- `ReplicatedStorage.Shared.Config.PigBreedRegistry` แถว P030 + motion/modelRef/bodyScale/animProfile + isObtainable/FixedGender/BreedingEnabled
- `ServerScriptService.Pigs.PigAI` P030 → "TigerShow" 3 จุด (โชว์เอง, หลังตื่น, ลูบ)
- `ServerScriptService.Pigs.PigCareService` P030 ส่ง TigerShowStarted/Queued
- `StarterPlayer...Controllers.PigAnimationController` ยกเว้น locomotion ของ P030
- `StarterPlayer...UI.RewardsAndAdminUI` สีการ์ดและป้าย 🐯
- `ReplicatedStorage.Shared.Config.PigInformationText` ข้อความ TigerShow ไม่ระบุ P026 แล้ว (ใช้ร่วม)
- `ReplicatedStorage.Shared.Modules.ImportedPigSkin` บล็อก V2 (bindMechaTigerV2 / stepMechaTigerV2 / resetMechaTigerV2) เลือกเมื่อ visual มี attribute `MechaTigerVersion = 2` P026 ยังใช้โค้ดเดิม

### 11.6 ตรวจแล้ว
- หมูเกิดในฟาร์ม 1 เป็นตัวโต scale 1.65 เดินได้ สีกลางวันตรงกับภาพเวอร์ชันเกมใน Blender (`screens/01_pig_day.jpg`)
- ลูบ → TigerShowStarted, t=1.0 โล่ (`02`), t=2.2 ระเบิดสลับร่าง PigOnly 0.94 / TigerOnly 0.06 (`03`), t=4.8 ร่างเสือครบ (`04`), Tiger_Roar ตาเรือง (`05`), จบ TigerShow กลับเป็นหมู (PigOnly 0, TigerOnly 1)

### 11.7 ข้อจำกัด / ยังไม่ได้ทำ
- ลายเสือใน atlas เป็นแบบนิ่ง ชิ้นที่ใช้ร่วมจึงมีลายในร่างหมูด้วย (เหมือนเวอร์ชันเกมใน Blender)
- ตอนกลางคืนตัวดูดำมาก (ผิวโลหะสะท้อนฟ้ามืด) ถ้าต้องการให้สว่างขึ้นลด Metalness หรือเพิ่ม emissive
- Output มีคำเตือน "Failed to upload TexturePack (Referenced Asset 5 is NOT found)" แต่ texture ขึ้นในเกมปกติ
- หัวใช้ scale กลาง 0.9835 ร่างเสือหัวเล็กกว่า master ประมาณ 1.6% ร่างหมูใหญ่กว่า 1.7%
- ยังไม่ได้ทดสอบบนมือถือ และยังไม่ได้ทำเสียงคำราม
- ทดสอบใน Play ใช้ remote จริง บัญชีแอดมินจึงได้หมู P030 1 ตัว และหมูในฟาร์ม 1 ถูก GrowAllAdult
