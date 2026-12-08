# แผนที่การแปลงร่างของชิ้นส่วน: Mecha Pig ↔ White Tiger (V2)

สร้างอัตโนมัติจาก `scripts/v2_map.py` โดยวัดชิ้นส่วนจริงทั้ง 161 ชิ้นในไฟล์ `Mecha_Pig_White_Tiger_Transformer_V2.blend`

ไม่มีการซ่อนหรือสลับชิ้น (no visibility swap): ทุกชิ้นอยู่ในฉากทั้งสองร่าง แล้วเลื่อน หมุน และล็อกเข้าที่ ด้วยกระดูก MCH_TF ที่ TransformAmount ขับผ่าน driver curve

## สรุปชิ้นหลัก (หมู → เสือ)

| ร่างหมู | กลายเป็นร่างเสือ |
|---|---|
| Black saddle shell (อานสีดำ) | แยกออกแล้วพับลงเป็นเกราะสีข้าง (flank armor) |
| Pig spine 5 segments (กระดูกสันหลัง 5 ข้อ) | ยืดออก และแถบลายเสือ 4 แถบเลื่อนออกมา |
| Short piston legs (ขาลูกสูบสั้น) | ปลอกขาแต่ละชั้นยืดซ้อน (telescope) เป็นขาเสือยาวหนา |
| Split hooves (กีบแยก) | กางออกเป็นอุ้งเท้า นิ้ว 4 นิ้ว + กรงเล็บกางออก |
| Snout disc (จมูกหมู) | หดถอยเข้าไป สันจมูกเสือ + จมูกเลื่อนออกมาข้างหน้า |
| Big pig ears (หูหมูใหญ่) | เอียงไปด้านหลังและลดต่ำลงเป็นหูเสือ |
| Cheek plates (แผ่นแก้ม) | เหวี่ยงออกเป็นใบมีดแก้ม (ruff) |
| Jaw (ขากรรไกร) | ยื่นลงมาข้างหน้า เขี้ยวบน/ล่างกางออกตอนคำราม |
| Curled, nested tail (หางม้วนซ้อน) | คลายออกเป็นหาง 14 ข้อ |
| Back light strip (แถบไฟหลัง) | เลื่อนลงเก็บในร่องกระดูกสันหลัง |

## ช่วงของการแปลงร่าง (TRANSFORM_PIG_TO_TIGER, 151 เฟรม, 30 FPS)

| เฟรม | ช่วง | TransformAmount |
|---|---|---|
| 1-15 | ปลุกพลังงาน (Energy activation) | 0.00 → 0.10 |
| 16-35 | ปลดล็อกเกราะ (Armor unlocking) | 0.10 → 0.25 |
| 36-65 | ขยายลำตัว (Torso expansion) | 0.25 → 0.50 |
| 66-95 | ขาและอุ้งเท้า (Legs and paws) | 0.50 → 0.75 |
| 96-120 | หัวและหาง (Head and tail) | 0.75 → 0.90 |
| 121-140 | ล็อกเกราะ (Armor locking) | 0.90 → 1.00 |
| 141-151 | เสือตื่น (Tiger awakening) | 1.00 → 1.00 |

TIGER_TO_PIG ใช้กลไกชุดเดียวกันย้อนกลับ (TransformAmount 1 → 0)

## วิธีอ่านตาราง

- **เลื่อน (ซม.)** คือระยะที่จุดกึ่งกลางชิ้นเลื่อนเทียบกับชิ้นแม่ที่มันเกาะอยู่ (ไม่รวมการขยายของทั้งตัว)
- **หมุน (°)** คือมุมหมุนของชิ้นเทียบกับชิ้นแม่
- **ช่วง TA / เฟรม** อ่านจาก driver curve ของกระดูก MCH_TF ของชิ้นนั้นโดยตรง
- **เคลื่อนตามชิ้นแม่** คือชิ้นที่ไม่มีกลไกของตัวเอง เกาะไปกับชิ้นแม่ (ระยะเลื่อนในโลกรวมอยู่ในคอลัมน์สุดท้าย)

ชิ้นที่มีกลไกของตัวเอง: **161 / 161** ชิ้น

## แกนกลไก (Shared mechanical core)

| ชิ้นส่วน | กระดูก | เกาะกับ | เลื่อน (ซม.) | หมุน (°) | ช่วง TA | เฟรม | ช่วงการแปลงร่าง | เลื่อนในโลก (ซม.) |
|---|---|---|---:|---:|---|---|---|---:|
| Mech_Chest_Frame | Chest_CTRL | Spine_05 | 10.3 | 2 | 0.30-0.72 | 42-90 | ขยายลำตัว → ขาและอุ้งเท้า | 40.7 |
| Mech_Energy_Core | Energy_Core_CTRL | Chest_CTRL | 2.0 | 0 | 0.30-0.70 | 42-88 | ขยายลำตัว → ขาและอุ้งเท้า | 42.1 |
| Mech_Hip_Frame | Pelvis_CTRL | Body_CTRL | 26.5 | 7 | 0.28-0.72 | 40-90 | ขยายลำตัว → ขาและอุ้งเท้า | 38.3 |
| Mech_Spine_Vertebra_01 | Spine_01 | Pelvis_CTRL | 2.1 | 3 | 0.30-0.68 | 42-86 | ขยายลำตัว → ขาและอุ้งเท้า | 37.9 |
| Mech_Spine_Vertebra_02 | Spine_02 | Spine_01 | 10.5 | 6 | 0.32-0.70 | 44-88 | ขยายลำตัว → ขาและอุ้งเท้า | 33.3 |
| Mech_Spine_Vertebra_03 | Spine_03 | Spine_02 | 10.4 | 1 | 0.34-0.72 | 46-90 | ขยายลำตัว → ขาและอุ้งเท้า | 30.8 |
| Mech_Spine_Vertebra_04 | Spine_04 | Spine_03 | 10.4 | 2 | 0.36-0.74 | 48-93 | ขยายลำตัว → ขาและอุ้งเท้า | 31.0 |
| Mech_Spine_Vertebra_05 | Spine_05 | Spine_04 | 10.4 | 0 | 0.38-0.76 | 50-98 | ขยายลำตัว → หัวและหาง | 34.3 |

## หัว (Head)

| ชิ้นส่วน | กระดูก | เกาะกับ | เลื่อน (ซม.) | หมุน (°) | ช่วง TA | เฟรม | ช่วงการแปลงร่าง | เลื่อนในโลก (ซม.) |
|---|---|---|---:|---:|---|---|---|---:|
| Head_Ear_Base_L | Head_Ear_L | Head_CTRL | 0.4 | 24 | 0.62-0.86 | 79-113 | ขาและอุ้งเท้า → หัวและหาง | 46.5 |
| Head_Ear_Base_R | Head_Ear_R | Head_CTRL | 0.4 | 24 | 0.62-0.86 | 79-113 | ขาและอุ้งเท้า → หัวและหาง | 46.5 |
| Head_Ear_Tip_L | Head_Ear_Tip_L | Head_Ear_L | 12.4 | 0 | 0.62-0.84 | 79-110 | ขาและอุ้งเท้า → หัวและหาง | 47.7 |
| Head_Ear_Tip_R | Head_Ear_Tip_R | Head_Ear_R | 12.4 | 0 | 0.62-0.84 | 79-110 | ขาและอุ้งเท้า → หัวและหาง | 47.7 |
| Head_Pig_Cheek_L | Head_Cheek_L | Head_CTRL | 3.8 | 14 | 0.55-0.86 | 72-113 | ขาและอุ้งเท้า → หัวและหาง | 41.3 |
| Head_Pig_Cheek_R | Head_Cheek_R | Head_CTRL | 3.8 | 14 | 0.55-0.86 | 72-113 | ขาและอุ้งเท้า → หัวและหาง | 41.3 |
| Head_Pig_Forehead_Dome | Head_Forehead_Dome | Head_CTRL | 3.2 | 0 | 0.55-0.85 | 72-111 | ขาและอุ้งเท้า → หัวและหาง | 40.5 |
| Head_Pig_Snout_Face | Head_Snout_Face | Head_Snout_Ring2 | 3.5 | 0 | 0.58-0.67 | 75-85 | ขาและอุ้งเท้า | 17.2 |
| Head_Pig_Snout_Housing | Head_Snout_Housing | Head_CTRL | 13.0 | 0 | 0.65-0.79 | 82-103 | ขาและอุ้งเท้า → หัวและหาง | 23.6 |
| Head_Pig_Snout_Ring2 | Head_Snout_Ring2 | Head_Snout_Housing | 3.0 | 0 | 0.58-0.66 | 75-84 | ขาและอุ้งเท้า | 20.5 |
| Head_Skull_Core | Head_CTRL | Neck_CTRL | 10.6 | 22 | 0.55-0.88 | 72-116 | ขาและอุ้งเท้า → หัวและหาง | 40.2 |
| Head_Tiger_Brow_L | Head_Brow_L | Head_CTRL | 7.2 | 30 | 0.80-0.94 | 104-129 | หัวและหาง → ล็อกเกราะ | 48.2 |
| Head_Tiger_Brow_R | Head_Brow_R | Head_CTRL | 7.2 | 30 | 0.80-0.94 | 104-129 | หัวและหาง → ล็อกเกราะ | 48.2 |
| Head_Tiger_Cheek_Blades_L | Head_Cheek_Blade_L | Head_CTRL | 16.5 | 26 | 0.72-0.92 | 89-126 | ขาและอุ้งเท้า → ล็อกเกราะ | 47.0 |
| Head_Tiger_Cheek_Blades_R | Head_Cheek_Blade_R | Head_CTRL | 16.5 | 26 | 0.72-0.92 | 89-126 | ขาและอุ้งเท้า → ล็อกเกราะ | 47.0 |
| Head_Tiger_Fang_Lower_L | Jaw_Fang_L | Jaw_CTRL | 4.5 | 0 | 0.86-0.96 | 112-132 | หัวและหาง → ล็อกเกราะ | 40.9 |
| Head_Tiger_Fang_Lower_R | Jaw_Fang_R | Jaw_CTRL | 4.5 | 0 | 0.86-0.96 | 112-132 | หัวและหาง → ล็อกเกราะ | 40.9 |
| Head_Tiger_Fang_Upper_L | Head_Fang_Upper_L | Head_Upper_Teeth | 5.0 | 0 | 0.86-0.96 | 112-132 | หัวและหาง → ล็อกเกราะ | 43.0 |
| Head_Tiger_Fang_Upper_R | Head_Fang_Upper_R | Head_Upper_Teeth | 5.0 | 0 | 0.86-0.96 | 112-132 | หัวและหาง → ล็อกเกราะ | 43.0 |
| Head_Tiger_Forehead_Plate | Head_Forehead_Tiger | Head_CTRL | 3.7 | 0 | 0.66-0.90 | 83-120 | ขาและอุ้งเท้า → หัวและหาง | 47.3 |
| Head_Tiger_Lower_Jaw | Jaw_CTRL | Head_CTRL | 8.0 | 9 | 0.70-0.88 | 87-116 | ขาและอุ้งเท้า → หัวและหาง | 41.6 |
| Head_Tiger_Muzzle_Bridge | Head_Muzzle_Bridge | Head_CTRL | 10.1 | 0 | 0.70-0.88 | 87-116 | ขาและอุ้งเท้า → หัวและหาง | 50.0 |
| Head_Tiger_Upper_Teeth | Head_Upper_Teeth | Head_CTRL | 8.9 | 0 | 0.72-0.88 | 89-116 | ขาและอุ้งเท้า → หัวและหาง | 43.6 |
| Head_Tiger_Whisker_Pad_L | Head_Whisker_Pad_L | Head_CTRL | 10.4 | 0 | 0.70-0.88 | 87-116 | ขาและอุ้งเท้า → หัวและหาง | 47.5 |
| Head_Tiger_Whisker_Pad_R | Head_Whisker_Pad_R | Head_CTRL | 10.4 | 0 | 0.70-0.88 | 87-116 | ขาและอุ้งเท้า → หัวและหาง | 47.5 |

## เกราะลำตัว (Torso armor)

| ชิ้นส่วน | กระดูก | เกาะกับ | เลื่อน (ซม.) | หมุน (°) | ช่วง TA | เฟรม | ช่วงการแปลงร่าง | เลื่อนในโลก (ซม.) |
|---|---|---|---:|---:|---|---|---|---:|
| Armor_Belly_Plate | Armor_Belly | Spine_03 | 1.9 | 4 | 0.30-0.70 | 42-88 | ขยายลำตัว → ขาและอุ้งเท้า | 29.6 |
| Armor_Chest_Front_Plate | Armor_Chest_Front | Chest_CTRL | 6.2 | 5 | 0.30-0.78 | 42-102 | ขยายลำตัว → หัวและหาง | 42.6 |
| Armor_Haunch_L_Plate | Armor_Haunch_L | Pelvis_CTRL | 6.1 | 26 | 0.12-0.95 | 18-130 | ปลดล็อกเกราะ → ล็อกเกราะ | 31.6 |
| Armor_Haunch_R_Plate | Armor_Haunch_R | Pelvis_CTRL | 6.1 | 26 | 0.12-0.95 | 18-130 | ปลดล็อกเกราะ → ล็อกเกราะ | 31.6 |
| Armor_Neck_Collar_1 | Neck_CTRL | Chest_CTRL | 7.9 | 34 | 0.45-0.82 | 57-107 | ขยายลำตัว → หัวและหาง | 40.0 |
| Armor_Neck_Collar_2 | Neck_Collar_Stage2 | Neck_CTRL | 7.5 | 0 | 0.50-0.82 | 65-107 | ขยายลำตัว → หัวและหาง | 42.2 |
| Armor_Pig_Saddle_L | Armor_Saddle_L | Spine_03 | 21.3 | 112 | 0.10-0.64 | 15-82 | ปลุกพลังงาน → ขาและอุ้งเท้า | 15.7 |
| Armor_Pig_Saddle_R | Armor_Saddle_R | Spine_03 | 13.6 | 112 | 0.10-0.64 | 15-82 | ปลุกพลังงาน → ขาและอุ้งเท้า | 20.2 |
| Armor_Pig_Side_Panel_L | Armor_Side_L | Chest_CTRL | 28.6 | 46 | 0.10-0.66 | 15-84 | ปลุกพลังงาน → ขาและอุ้งเท้า | 47.8 |
| Armor_Pig_Side_Panel_R | Armor_Side_R | Chest_CTRL | 28.6 | 46 | 0.10-0.66 | 15-84 | ปลุกพลังงาน → ขาและอุ้งเท้า | 47.8 |
| Armor_Rump_Cap_Plate | Armor_Rump_Cap | Pelvis_CTRL | 5.3 | 5 | 0.30-0.75 | 42-95 | ขยายลำตัว → ขาและอุ้งเท้า | 35.2 |
| Armor_Rump_Rear_Plate | Armor_Rump_Rear | Pelvis_CTRL | 17.7 | 13 | 0.42-0.86 | 54-113 | ขยายลำตัว → หัวและหาง | 42.1 |
| Armor_Rump_Top_Plate | Armor_Rump_Top | Pelvis_CTRL | 10.9 | 4 | 0.40-0.86 | 52-113 | ขยายลำตัว → หัวและหาง | 48.6 |
| Armor_Waist_Band_1 | Spine_05 | Spine_04 | 10.4 | 0 | 0.38-0.76 | 50-98 | ขยายลำตัว → หัวและหาง | 34.8 |
| Armor_Waist_Band_2 | Spine_04 | Spine_03 | 10.3 | 2 | 0.36-0.74 | 48-93 | ขยายลำตัว → ขาและอุ้งเท้า | 31.8 |
| Armor_Waist_Band_3 | Spine_03 | Spine_02 | 10.4 | 1 | 0.34-0.72 | 46-90 | ขยายลำตัว → ขาและอุ้งเท้า | 31.4 |
| Armor_Waist_Band_4 | Spine_02 | Spine_01 | 10.5 | 6 | 0.32-0.70 | 44-88 | ขยายลำตัว → ขาและอุ้งเท้า | 33.7 |
| Armor_Withers_Plate | Armor_Withers | Chest_CTRL | 17.9 | 10 | 0.40-0.86 | 52-113 | ขยายลำตัว → หัวและหาง | 58.8 |
| FX_Pig_Back_Light_Strip | Spine_03 | Spine_02 | 13.5 | 1 | 0.15-0.72 | 22-91 | ปลดล็อกเกราะ → ขาและอุ้งเท้า | 22.0 |

## เกราะไหล่ (Shoulder armor)

| ชิ้นส่วน | กระดูก | เกาะกับ | เลื่อน (ซม.) | หมุน (°) | ช่วง TA | เฟรม | ช่วงการแปลงร่าง | เลื่อนในโลก (ซม.) |
|---|---|---|---:|---:|---|---|---|---:|
| Armor_Shoulder_Blade_L | Armor_Shoulder_L | Chest_CTRL | 7.4 | 31 | 0.12-0.95 | 18-130 | ปลดล็อกเกราะ → ล็อกเกราะ | 46.1 |
| Armor_Shoulder_Blade_R | Armor_Shoulder_R | Chest_CTRL | 7.4 | 31 | 0.12-0.95 | 18-130 | ปลดล็อกเกราะ → ล็อกเกราะ | 46.1 |

## ขาหน้า (Front legs)

| ชิ้นส่วน | กระดูก | เกาะกับ | เลื่อน (ซม.) | หมุน (°) | ช่วง TA | เฟรม | ช่วงการแปลงร่าง | เลื่อนในโลก (ซม.) |
|---|---|---|---:|---:|---|---|---|---:|
| Armor_FL_Lower_Sleeve | Leg_FL_Lower | Leg_FL_Upper_Stage2 | 10.0 | 90 | 0.40-0.74 | 52-93 | ขยายลำตัว → ขาและอุ้งเท้า | 32.3 |
| Armor_FL_Lower_Stage2 | Leg_FL_Lower_Stage2 | Leg_FL_Lower | 9.9 | 0 | 0.43-0.76 | 55-98 | ขยายลำตัว → หัวและหาง | 34.6 |
| Armor_FL_Lower_Stage3 | Leg_FL_Lower_Stage3 | Leg_FL_Lower_Stage2 | 9.9 | 0 | 0.46-0.76 | 58-98 | ขยายลำตัว → หัวและหาง | 39.7 |
| Armor_FL_Upper_Sleeve | Leg_FL_Upper | Leg_FL_Shoulder | 15.9 | 48 | 0.38-0.72 | 50-90 | ขยายลำตัว → ขาและอุ้งเท้า | 39.5 |
| Armor_FL_Upper_Stage2 | Leg_FL_Upper_Stage2 | Leg_FL_Upper | 10.6 | 0 | 0.41-0.74 | 53-93 | ขยายลำตัว → ขาและอุ้งเท้า | 30.7 |
| Armor_FL_Wrist_Sleeve | Leg_FL_Wrist | Leg_FL_Lower_Stage3 | 0.6 | 14 | 0.57-0.82 | 75-108 | ขาและอุ้งเท้า → หัวและหาง (ข้อพับตาม IK) | 47.2 |
| Armor_FL_Wrist_Stage2 | Leg_FL_Wrist_Stage2 | Leg_FL_Wrist | 3.9 | 0 | 0.58-0.86 | 75-113 | ขาและอุ้งเท้า → หัวและหาง | 48.6 |
| Armor_FR_Lower_Sleeve | Leg_FR_Lower | Leg_FR_Upper_Stage2 | 10.0 | 90 | 0.40-0.74 | 52-93 | ขยายลำตัว → ขาและอุ้งเท้า | 32.3 |
| Armor_FR_Lower_Stage2 | Leg_FR_Lower_Stage2 | Leg_FR_Lower | 9.9 | 0 | 0.43-0.76 | 55-98 | ขยายลำตัว → หัวและหาง | 34.6 |
| Armor_FR_Lower_Stage3 | Leg_FR_Lower_Stage3 | Leg_FR_Lower_Stage2 | 9.9 | 0 | 0.46-0.76 | 58-98 | ขยายลำตัว → หัวและหาง | 39.7 |
| Armor_FR_Upper_Sleeve | Leg_FR_Upper | Leg_FR_Shoulder | 15.9 | 48 | 0.38-0.72 | 50-90 | ขยายลำตัว → ขาและอุ้งเท้า | 39.5 |
| Armor_FR_Upper_Stage2 | Leg_FR_Upper_Stage2 | Leg_FR_Upper | 10.6 | 0 | 0.41-0.74 | 53-93 | ขยายลำตัว → ขาและอุ้งเท้า | 30.7 |
| Armor_FR_Wrist_Sleeve | Leg_FR_Wrist | Leg_FR_Lower_Stage3 | 0.6 | 14 | 0.57-0.82 | 75-108 | ขาและอุ้งเท้า → หัวและหาง (ข้อพับตาม IK) | 47.2 |
| Armor_FR_Wrist_Stage2 | Leg_FR_Wrist_Stage2 | Leg_FR_Wrist | 3.9 | 0 | 0.58-0.86 | 75-113 | ขาและอุ้งเท้า → หัวและหาง | 48.6 |
| Mech_FL_Elbow_Drum | Leg_FL_Lower | Leg_FL_Upper_Stage2 | 0.0 | 90 | 0.40-0.74 | 52-93 | ขยายลำตัว → ขาและอุ้งเท้า | 26.5 |
| Mech_FL_Piston_Cyl | Piston_FL_Cyl | Leg_FL_Upper | 2.5 | 22 | 0.40-0.72 | 52-91 | ขยายลำตัว → ขาและอุ้งเท้า (ลูกสูบเล็งตามขา: Damped Track) | 46.0 |
| Mech_FL_Piston_Rod | Piston_FL_Rod | Leg_FL_Lower | 7.8 | 62 | 0.00-0.78 | 1-101 | ปลุกพลังงาน → หัวและหาง (ลูกสูบเล็งตามขา: Damped Track) | 18.4 |
| Mech_FL_Shoulder_Drum | Leg_FL_Upper | Leg_FL_Shoulder | 15.8 | 48 | 0.38-0.72 | 50-90 | ขยายลำตัว → ขาและอุ้งเท้า | 44.2 |
| Mech_FL_Wrist_Drum | Leg_FL_Wrist | Leg_FL_Lower_Stage3 | 0.0 | 14 | 0.57-0.82 | 75-108 | ขาและอุ้งเท้า → หัวและหาง (ข้อพับตาม IK) | 45.8 |
| Mech_FR_Elbow_Drum | Leg_FR_Lower | Leg_FR_Upper_Stage2 | 0.0 | 90 | 0.40-0.74 | 52-93 | ขยายลำตัว → ขาและอุ้งเท้า | 26.5 |
| Mech_FR_Piston_Cyl | Piston_FR_Cyl | Leg_FR_Upper | 2.5 | 22 | 0.40-0.72 | 52-91 | ขยายลำตัว → ขาและอุ้งเท้า (ลูกสูบเล็งตามขา: Damped Track) | 46.0 |
| Mech_FR_Piston_Rod | Piston_FR_Rod | Leg_FR_Lower | 7.8 | 62 | 0.00-0.78 | 1-101 | ปลุกพลังงาน → หัวและหาง (ลูกสูบเล็งตามขา: Damped Track) | 18.4 |
| Mech_FR_Shoulder_Drum | Leg_FR_Upper | Leg_FR_Shoulder | 15.8 | 48 | 0.38-0.72 | 50-90 | ขยายลำตัว → ขาและอุ้งเท้า | 44.2 |
| Mech_FR_Wrist_Drum | Leg_FR_Wrist | Leg_FR_Lower_Stage3 | 0.0 | 14 | 0.57-0.82 | 75-108 | ขาและอุ้งเท้า → หัวและหาง (ข้อพับตาม IK) | 45.8 |

## ขาหลัง (Rear legs)

| ชิ้นส่วน | กระดูก | เกาะกับ | เลื่อน (ซม.) | หมุน (°) | ช่วง TA | เฟรม | ช่วงการแปลงร่าง | เลื่อนในโลก (ซม.) |
|---|---|---|---:|---:|---|---|---|---:|
| Armor_RL_Hock_Sleeve | Leg_RL_Hock | Leg_RL_Lower_Stage3 | 2.4 | 54 | 0.55-0.85 | 72-111 | ขาและอุ้งเท้า → หัวและหาง (ข้อพับตาม IK) | 31.4 |
| Armor_RL_Hock_Stage2 | Leg_RL_Hock_Stage2 | Leg_RL_Hock | 6.7 | 0 | 0.58-0.86 | 75-113 | ขาและอุ้งเท้า → หัวและหาง | 27.1 |
| Armor_RL_Lower_Sleeve | Leg_RL_Lower | Leg_RL_Upper_Stage2 | 9.9 | 86 | 0.40-0.74 | 52-93 | ขยายลำตัว → ขาและอุ้งเท้า | 25.8 |
| Armor_RL_Lower_Stage2 | Leg_RL_Lower_Stage2 | Leg_RL_Lower | 8.1 | 0 | 0.43-0.76 | 55-98 | ขยายลำตัว → หัวและหาง | 25.1 |
| Armor_RL_Lower_Stage3 | Leg_RL_Lower_Stage3 | Leg_RL_Lower_Stage2 | 8.1 | 0 | 0.46-0.76 | 58-98 | ขยายลำตัว → หัวและหาง | 27.2 |
| Armor_RL_Upper_Sleeve | Leg_RL_Upper | Leg_RL_Hip | 5.5 | 38 | 0.38-0.72 | 50-90 | ขยายลำตัว → ขาและอุ้งเท้า | 35.4 |
| Armor_RL_Upper_Stage2 | Leg_RL_Upper_Stage2 | Leg_RL_Upper | 9.3 | 0 | 0.41-0.74 | 53-93 | ขยายลำตัว → ขาและอุ้งเท้า | 26.3 |
| Armor_RR_Hock_Sleeve | Leg_RR_Hock | Leg_RR_Lower_Stage3 | 2.4 | 54 | 0.55-0.85 | 72-111 | ขาและอุ้งเท้า → หัวและหาง (ข้อพับตาม IK) | 31.4 |
| Armor_RR_Hock_Stage2 | Leg_RR_Hock_Stage2 | Leg_RR_Hock | 6.7 | 0 | 0.58-0.86 | 75-113 | ขาและอุ้งเท้า → หัวและหาง | 27.1 |
| Armor_RR_Lower_Sleeve | Leg_RR_Lower | Leg_RR_Upper_Stage2 | 9.9 | 86 | 0.40-0.74 | 52-93 | ขยายลำตัว → ขาและอุ้งเท้า | 25.8 |
| Armor_RR_Lower_Stage2 | Leg_RR_Lower_Stage2 | Leg_RR_Lower | 8.1 | 0 | 0.43-0.76 | 55-98 | ขยายลำตัว → หัวและหาง | 25.1 |
| Armor_RR_Lower_Stage3 | Leg_RR_Lower_Stage3 | Leg_RR_Lower_Stage2 | 8.1 | 0 | 0.46-0.76 | 58-98 | ขยายลำตัว → หัวและหาง | 27.2 |
| Armor_RR_Upper_Sleeve | Leg_RR_Upper | Leg_RR_Hip | 5.5 | 38 | 0.38-0.72 | 50-90 | ขยายลำตัว → ขาและอุ้งเท้า | 35.4 |
| Armor_RR_Upper_Stage2 | Leg_RR_Upper_Stage2 | Leg_RR_Upper | 9.3 | 0 | 0.41-0.74 | 53-93 | ขยายลำตัว → ขาและอุ้งเท้า | 26.3 |
| Mech_RL_Hip_Drum | Leg_RL_Upper | Leg_RL_Hip | 2.6 | 38 | 0.38-0.72 | 50-90 | ขยายลำตัว → ขาและอุ้งเท้า | 38.5 |
| Mech_RL_Hock_Drum | Leg_RL_Hock | Leg_RL_Lower_Stage3 | 0.0 | 54 | 0.55-0.85 | 72-111 | ขาและอุ้งเท้า → หัวและหาง (ข้อพับตาม IK) | 31.8 |
| Mech_RL_Knee_Drum | Leg_RL_Lower | Leg_RL_Upper_Stage2 | 0.0 | 86 | 0.40-0.74 | 52-93 | ขยายลำตัว → ขาและอุ้งเท้า | 22.4 |
| Mech_RL_Piston_Cyl | Piston_RL_Cyl | Leg_RL_Upper | 2.2 | 19 | 0.42-0.72 | 54-91 | ขยายลำตัว → ขาและอุ้งเท้า (ลูกสูบเล็งตามขา: Damped Track) | 42.7 |
| Mech_RL_Piston_Rod | Piston_RL_Rod | Leg_RL_Lower | 8.7 | 70 | 0.00-0.82 | 1-108 | ปลุกพลังงาน → หัวและหาง (ลูกสูบเล็งตามขา: Damped Track) | 12.6 |
| Mech_RR_Hip_Drum | Leg_RR_Upper | Leg_RR_Hip | 2.6 | 38 | 0.38-0.72 | 50-90 | ขยายลำตัว → ขาและอุ้งเท้า | 38.5 |
| Mech_RR_Hock_Drum | Leg_RR_Hock | Leg_RR_Lower_Stage3 | 0.0 | 54 | 0.55-0.85 | 72-111 | ขาและอุ้งเท้า → หัวและหาง (ข้อพับตาม IK) | 31.8 |
| Mech_RR_Knee_Drum | Leg_RR_Lower | Leg_RR_Upper_Stage2 | 0.0 | 86 | 0.40-0.74 | 52-93 | ขยายลำตัว → ขาและอุ้งเท้า | 22.4 |
| Mech_RR_Piston_Cyl | Piston_RR_Cyl | Leg_RR_Upper | 2.2 | 19 | 0.42-0.72 | 54-91 | ขยายลำตัว → ขาและอุ้งเท้า (ลูกสูบเล็งตามขา: Damped Track) | 42.7 |
| Mech_RR_Piston_Rod | Piston_RR_Rod | Leg_RR_Lower | 8.7 | 70 | 0.00-0.82 | 1-108 | ปลุกพลังงาน → หัวและหาง (ลูกสูบเล็งตามขา: Damped Track) | 12.6 |

## กีบ/อุ้งเท้า/กรงเล็บ (Hooves, paws, claws)

| ชิ้นส่วน | กระดูก | เกาะกับ | เลื่อน (ซม.) | หมุน (°) | ช่วง TA | เฟรม | ช่วงการแปลงร่าง | เลื่อนในโลก (ซม.) |
|---|---|---|---:|---:|---|---|---|---:|
| Armor_FL_Hoof_Inner | Hoof_FL_Inner | Leg_FL_Paw | 11.4 | 119 | 0.58-0.86 | 75-113 | ขาและอุ้งเท้า → หัวและหาง | 43.6 |
| Armor_FL_Hoof_Outer | Hoof_FL_Outer | Leg_FL_Paw | 11.4 | 119 | 0.58-0.86 | 75-113 | ขาและอุ้งเท้า → หัวและหาง | 44.5 |
| Armor_FR_Hoof_Inner | Hoof_FR_Inner | Leg_FR_Paw | 11.4 | 119 | 0.58-0.86 | 75-113 | ขาและอุ้งเท้า → หัวและหาง | 43.6 |
| Armor_FR_Hoof_Outer | Hoof_FR_Outer | Leg_FR_Paw | 11.4 | 119 | 0.58-0.86 | 75-113 | ขาและอุ้งเท้า → หัวและหาง | 44.5 |
| Armor_RL_Hoof_Inner | Hoof_RL_Inner | Leg_RL_Paw | 11.4 | 119 | 0.58-0.86 | 75-113 | ขาและอุ้งเท้า → หัวและหาง | 36.2 |
| Armor_RL_Hoof_Outer | Hoof_RL_Outer | Leg_RL_Paw | 11.4 | 119 | 0.58-0.86 | 75-113 | ขาและอุ้งเท้า → หัวและหาง | 36.9 |
| Armor_RR_Hoof_Inner | Hoof_RR_Inner | Leg_RR_Paw | 11.4 | 119 | 0.58-0.86 | 75-113 | ขาและอุ้งเท้า → หัวและหาง | 36.2 |
| Armor_RR_Hoof_Outer | Hoof_RR_Outer | Leg_RR_Paw | 11.4 | 119 | 0.58-0.86 | 75-113 | ขาและอุ้งเท้า → หัวและหาง | 36.9 |
| Mech_FL_Claw_1 | Leg_FL_Claw_1 | Leg_FL_Toe_1 | 5.0 | 0 | 0.84-0.97 | 109-134 | หัวและหาง → ล็อกเกราะ | 62.7 |
| Mech_FL_Claw_2 | Leg_FL_Claw_2 | Leg_FL_Toe_2 | 5.0 | 0 | 0.84-0.97 | 109-134 | หัวและหาง → ล็อกเกราะ | 63.1 |
| Mech_FL_Claw_3 | Leg_FL_Claw_3 | Leg_FL_Toe_3 | 5.0 | 0 | 0.84-0.97 | 109-134 | หัวและหาง → ล็อกเกราะ | 63.3 |
| Mech_FL_Claw_4 | Leg_FL_Claw_4 | Leg_FL_Toe_4 | 5.0 | 0 | 0.84-0.97 | 109-134 | หัวและหาง → ล็อกเกราะ | 63.4 |
| Mech_FL_Paw_Palm | Leg_FL_Paw | Leg_FL_Wrist_Stage2 | 1.1 | 45 | 0.62-0.88 | 79-116 | ขาและอุ้งเท้า → หัวและหาง | 50.1 |
| Mech_FL_Toe_1 | Leg_FL_Toe_1 | Leg_FL_Paw | 11.2 | 106 | 0.66-0.88 | 83-116 | ขาและอุ้งเท้า → หัวและหาง | 56.4 |
| Mech_FL_Toe_2 | Leg_FL_Toe_2 | Leg_FL_Paw | 10.3 | 105 | 0.68-0.89 | 84-118 | ขาและอุ้งเท้า → หัวและหาง | 56.7 |
| Mech_FL_Toe_3 | Leg_FL_Toe_3 | Leg_FL_Paw | 10.3 | 105 | 0.69-0.90 | 86-120 | ขาและอุ้งเท้า → หัวและหาง | 57.1 |
| Mech_FL_Toe_4 | Leg_FL_Toe_4 | Leg_FL_Paw | 11.2 | 106 | 0.70-0.91 | 88-123 | ขาและอุ้งเท้า → ล็อกเกราะ | 57.7 |
| Mech_FR_Claw_1 | Leg_FR_Claw_1 | Leg_FR_Toe_1 | 5.0 | 0 | 0.84-0.97 | 109-134 | หัวและหาง → ล็อกเกราะ | 64.2 |
| Mech_FR_Claw_2 | Leg_FR_Claw_2 | Leg_FR_Toe_2 | 5.0 | 0 | 0.84-0.97 | 109-134 | หัวและหาง → ล็อกเกราะ | 63.5 |
| Mech_FR_Claw_3 | Leg_FR_Claw_3 | Leg_FR_Toe_3 | 5.0 | 0 | 0.84-0.97 | 109-134 | หัวและหาง → ล็อกเกราะ | 62.9 |
| Mech_FR_Claw_4 | Leg_FR_Claw_4 | Leg_FR_Toe_4 | 5.0 | 0 | 0.84-0.97 | 109-134 | หัวและหาง → ล็อกเกราะ | 62.5 |
| Mech_FR_Paw_Palm | Leg_FR_Paw | Leg_FR_Wrist_Stage2 | 1.1 | 45 | 0.62-0.88 | 79-116 | ขาและอุ้งเท้า → หัวและหาง | 50.1 |
| Mech_FR_Toe_1 | Leg_FR_Toe_1 | Leg_FR_Paw | 11.6 | 106 | 0.66-0.88 | 83-116 | ขาและอุ้งเท้า → หัวและหาง | 57.9 |
| Mech_FR_Toe_2 | Leg_FR_Toe_2 | Leg_FR_Paw | 10.4 | 105 | 0.68-0.89 | 84-118 | ขาและอุ้งเท้า → หัวและหาง | 57.2 |
| Mech_FR_Toe_3 | Leg_FR_Toe_3 | Leg_FR_Paw | 10.4 | 105 | 0.69-0.90 | 86-120 | ขาและอุ้งเท้า → หัวและหาง | 56.7 |
| Mech_FR_Toe_4 | Leg_FR_Toe_4 | Leg_FR_Paw | 11.6 | 106 | 0.70-0.91 | 88-123 | ขาและอุ้งเท้า → ล็อกเกราะ | 56.4 |
| Mech_RL_Claw_1 | Leg_RL_Claw_1 | Leg_RL_Toe_1 | 4.5 | 0 | 0.84-0.97 | 109-134 | หัวและหาง → ล็อกเกราะ | 13.1 |
| Mech_RL_Claw_2 | Leg_RL_Claw_2 | Leg_RL_Toe_2 | 4.5 | 0 | 0.84-0.97 | 109-134 | หัวและหาง → ล็อกเกราะ | 13.3 |
| Mech_RL_Claw_3 | Leg_RL_Claw_3 | Leg_RL_Toe_3 | 4.5 | 0 | 0.84-0.97 | 109-134 | หัวและหาง → ล็อกเกราะ | 13.9 |
| Mech_RL_Claw_4 | Leg_RL_Claw_4 | Leg_RL_Toe_4 | 4.5 | 0 | 0.84-0.97 | 109-134 | หัวและหาง → ล็อกเกราะ | 14.9 |
| Mech_RL_Paw_Palm | Leg_RL_Paw | Leg_RL_Hock_Stage2 | 0.7 | 25 | 0.62-0.88 | 79-116 | ขาและอุ้งเท้า → หัวและหาง | 26.3 |
| Mech_RL_Toe_1 | Leg_RL_Toe_1 | Leg_RL_Paw | 10.5 | 106 | 0.66-0.88 | 83-116 | ขาและอุ้งเท้า → หัวและหาง | 17.8 |
| Mech_RL_Toe_2 | Leg_RL_Toe_2 | Leg_RL_Paw | 9.7 | 105 | 0.68-0.89 | 84-118 | ขาและอุ้งเท้า → หัวและหาง | 18.1 |
| Mech_RL_Toe_3 | Leg_RL_Toe_3 | Leg_RL_Paw | 9.7 | 105 | 0.69-0.90 | 86-120 | ขาและอุ้งเท้า → หัวและหาง | 18.8 |
| Mech_RL_Toe_4 | Leg_RL_Toe_4 | Leg_RL_Paw | 10.5 | 106 | 0.70-0.91 | 88-123 | ขาและอุ้งเท้า → ล็อกเกราะ | 19.9 |
| Mech_RR_Claw_1 | Leg_RR_Claw_1 | Leg_RR_Toe_1 | 4.5 | 0 | 0.84-0.97 | 109-134 | หัวและหาง → ล็อกเกราะ | 17.2 |
| Mech_RR_Claw_2 | Leg_RR_Claw_2 | Leg_RR_Toe_2 | 4.5 | 0 | 0.84-0.97 | 109-134 | หัวและหาง → ล็อกเกราะ | 14.5 |
| Mech_RR_Claw_3 | Leg_RR_Claw_3 | Leg_RR_Toe_3 | 4.5 | 0 | 0.84-0.97 | 109-134 | หัวและหาง → ล็อกเกราะ | 13.0 |
| Mech_RR_Claw_4 | Leg_RR_Claw_4 | Leg_RR_Toe_4 | 4.5 | 0 | 0.84-0.97 | 109-134 | หัวและหาง → ล็อกเกราะ | 13.2 |
| Mech_RR_Paw_Palm | Leg_RR_Paw | Leg_RR_Hock_Stage2 | 0.7 | 25 | 0.62-0.88 | 79-116 | ขาและอุ้งเท้า → หัวและหาง | 26.3 |
| Mech_RR_Toe_1 | Leg_RR_Toe_1 | Leg_RR_Paw | 10.9 | 106 | 0.66-0.88 | 83-116 | ขาและอุ้งเท้า → หัวและหาง | 20.3 |
| Mech_RR_Toe_2 | Leg_RR_Toe_2 | Leg_RR_Paw | 9.8 | 105 | 0.68-0.89 | 84-118 | ขาและอุ้งเท้า → หัวและหาง | 18.9 |
| Mech_RR_Toe_3 | Leg_RR_Toe_3 | Leg_RR_Paw | 9.8 | 105 | 0.69-0.90 | 86-120 | ขาและอุ้งเท้า → หัวและหาง | 18.0 |
| Mech_RR_Toe_4 | Leg_RR_Toe_4 | Leg_RR_Paw | 10.9 | 106 | 0.70-0.91 | 88-123 | ขาและอุ้งเท้า → ล็อกเกราะ | 17.9 |

## หาง (Tail)

| ชิ้นส่วน | กระดูก | เกาะกับ | เลื่อน (ซม.) | หมุน (°) | ช่วง TA | เฟรม | ช่วงการแปลงร่าง | เลื่อนในโลก (ซม.) |
|---|---|---|---:|---:|---|---|---|---:|
| Mech_Tail_Housing | Tail_01 | Pelvis_CTRL | 7.2 | 7 | 0.58-0.80 | 75-105 | ขาและอุ้งเท้า → หัวและหาง | 38.0 |
| Tail_Segment_01 | Tail_01 | Pelvis_CTRL | 6.6 | 7 | 0.58-0.80 | 75-105 | ขาและอุ้งเท้า → หัวและหาง | 38.0 |
| Tail_Segment_02 | Tail_02 | Tail_01 | 7.5 | 6 | 0.59-0.81 | 76-106 | ขาและอุ้งเท้า → หัวและหาง | 45.5 |
| Tail_Segment_03 | Tail_03 | Tail_02 | 7.4 | 8 | 0.60-0.82 | 77-108 | ขาและอุ้งเท้า → หัวและหาง | 52.9 |
| Tail_Segment_04 | Tail_04 | Tail_03 | 7.2 | 10 | 0.61-0.83 | 79-109 | ขาและอุ้งเท้า → หัวและหาง | 60.0 |
| Tail_Segment_05 | Tail_05 | Tail_04 | 7.1 | 10 | 0.63-0.84 | 80-111 | ขาและอุ้งเท้า → หัวและหาง | 66.7 |
| Tail_Segment_06 | Tail_06 | Tail_05 | 6.9 | 10 | 0.64-0.85 | 81-112 | ขาและอุ้งเท้า → หัวและหาง | 73.0 |
| Tail_Segment_07 | Tail_07 | Tail_06 | 6.8 | 10 | 0.65-0.87 | 82-114 | ขาและอุ้งเท้า → หัวและหาง | 78.7 |
| Tail_Segment_08 | Tail_08 | Tail_07 | 6.6 | 8 | 0.66-0.88 | 83-115 | ขาและอุ้งเท้า → หัวและหาง | 83.9 |
| Tail_Segment_09 | Tail_09 | Tail_08 | 6.5 | 8 | 0.68-0.89 | 84-118 | ขาและอุ้งเท้า → หัวและหาง | 88.6 |
| Tail_Segment_10 | Tail_10 | Tail_09 | 6.3 | 10 | 0.69-0.90 | 86-120 | ขาและอุ้งเท้า → หัวและหาง | 92.6 |
| Tail_Segment_11 | Tail_11 | Tail_10 | 4.5 | 48 | 0.70-0.91 | 87-123 | ขาและอุ้งเท้า → ล็อกเกราะ | 92.0 |
| Tail_Segment_12 | Tail_12 | Tail_11 | 3.2 | 54 | 0.71-0.92 | 88-126 | ขาและอุ้งเท้า → ล็อกเกราะ | 92.0 |
| Tail_Segment_13 | Tail_13 | Tail_12 | 2.9 | 52 | 0.72-0.93 | 90-128 | ขาและอุ้งเท้า → ล็อกเกราะ | 96.2 |
| Tail_Segment_14 | Tail_14 | Tail_13 | 3.6 | 52 | 0.73-0.94 | 92-130 | ขาและอุ้งเท้า → ล็อกเกราะ | 99.0 |
