# Hand-off: เสียง + VFX ตอนโชว์ของหมู Limited (P023 / P025 / P030)

**วันที่:** 2026-12-09
**คำขอ:** เพิ่ม VFX ให้ P023 และเสียงแปลงร่างให้สวยงาม, เพิ่มเสียงตอนแอนิเมชันคำรามของ P030, แล้วขยายให้ครอบคลุมหมู Limited ทุกตัว
**สถานะ:** ติดตั้งใน Studio แล้ว และทดสอบใน Play แล้ว **แต่ยังไม่ได้ Save/Publish place**

## หมู Limited ที่มีอยู่ (จาก PigBreedRegistry)
| BreedId | ชื่อ | AnimationProfile | VFX เดิมใน template | เสียงเดิม |
|---|---|---|---|---|
| P023 | AeroPig Mk-II | AeroJetTransformer | 0 | 0 |
| P025 | Christmas Magic Sleigh Pig | SleighTransformer | 11 | 0 |
| P030 | Mecha White Tiger Pig V2 | MechaTigerTransformer | 11 | 0 |

P024 และ P026 ไม่อยู่ใน registry จึงไม่ได้ทำ แต่ path V1 (P026) ต่อ hook ไว้แล้ว ถ้าเพิ่ม config ภายหลังก็ใช้ได้ทันที

## โครงสร้างที่เพิ่ม (data-driven ใช้ร่วมกัน)
- **ใหม่ `ReplicatedStorage.Shared.Config.PigShowFXConfig`** (`src/Shared/Config/PigShowFXConfig.lua`)
  - config แยกตาม BreedId
  - `Sounds`: Id / Volume / Speed / Looped
  - `Emitters`: Preset Ring / Sparks / Burst / Smoke / Ignite / Dust / GroundRing / Light ติดที่ bone หรือ Attachment
  - `Events`: {Clip, At หรือ AtAttr, Sound/Emit}
  - `Windows`: เปิด emitter/ไฟ ตามช่วงเวลาของคลิป
  - `Loops`: เสียงวนตามคลิป พร้อมเฟด
  - คอมเมนต์ภาษาไทยทุกค่า
  - ปรับเสียง ระยะ และเวลาได้ที่ไฟล์นี้ไฟล์เดียว
- **ใหม่ `ReplicatedStorage.Shared.Modules.PigShowFX`** (`src/Shared/Modules/PigShowFX.lua`) ตัวเล่นฝั่ง client
  - อ่าน `skin.currentName` และ `skin.currentTrack.TimePosition` แล้วยิง event ตามเวลาในคลิป
  - แต่ละ event ยิงครั้งเดียวต่อการเข้าคลิป
  - สร้าง Sound ไว้ล่วงหน้าตอนหมูโผล่ เป็น pool: one-shot 2 ตัวต่อเสียง, เสียงวน 1 ตัว
    - ถ้าสร้าง Sound ตอนจะเล่น ต้องรอโหลด ~0.3–0.5 วิ ทำให้เสียงช้ากว่าภาพ
  - เสียงเป็น 3D
    - ติดที่ `RootPart` ของโมเดล หรือที่ bone ตาม `SoundBone` (P025 ใช้ `Root` เพราะเลื่อนบินขึ้นฟ้า)
    - RollOff แบบ InverseTapered 14 → 120 stud
  - เล่นเสียงเฉพาะหมูที่อยู่ใน Workspace (หน้าต่าง Inspect / ViewportFrame จะไม่มีเสียง)
- **แก้ `ImportedPigSkin`** (เพิ่มอย่างเดียว ไม่ได้ลบอะไร)
  - require PigShowFX
  - เรียก `ShowFX.Step(skin, dt)` ต่อท้าย stepSleigh, stepMechaTigerV2, stepMechaTiger (V1) และ path คีย์เฟรมทั่วไป (P023)
  - เรียก `ShowFX.Reset(skin)` ใน `Skin.Reset` เพื่อหยุดเสียงและปิด emitter
- **สวิตช์**
  - `Workspace.PigShowSounds = false` ปิดเสียงโชว์ทั้งหมด (สวิตช์ใหม่)
  - `Workspace.PigSpecialEffects = false` ปิด VFX ใหม่ด้วย (สวิตช์เดิม)

## รายละเอียดต่อตัว (asset ID ทั้งหมดเป็น Audio ฟรีจาก Creator Store; ส่วนใหญ่เป็นของ ProSoundEffects)

### P023 AeroPig Mk-II: VFX ใหม่ + เสียง
ลำดับโชว์ AeroJetShow:
1. 10_TransformToJet 4s
2. 11_JetIdle 2s
3. 12_JetFly 2s
4. 13_JetBoost 2s
5. 15_JetLanding 2s
6. 14_TransformToPig 4s

| จังหวะ | เสียง (ID) | VFX |
|---|---|---|
| 10 t0.0 | PowerUp 9120732643 (Whoosh Phased electric hum) | วงแหวนพลังงาน ChargeRing ที่ BodyCore ×4 (0 / 0.45 / 0.9 / 1.35 s) |
| 10 t0.15, t2.2 | Servo 9118981164 (Servo Motor Bursts) | ประกายไฟ PanelSparks ที่ ArmorPanel_L/R ช่วง 0.5–3.3 s, ไฟ CoreGlow เรืองแสงช่วง 0–3.8 s |
| 10 t3.5 | Lock 9113469138 (Metal thunk) | แสงวาบ TransformBurst + ประกายกระจาย 40 ชิ้นที่ 3.55 s |
| 11–15 | JetLoop 82496091617037 (jet-engine-loop) วน, ความดัง ×0.5 / ×1.0 / ×1.35 / ×0.55 ตามคลิป | — |
| 12 t0 | Ignition 9119414209 (Spaceship Blast Off) | ไฟจุดเครื่อง IgnitePuff ที่หัวฉีด + ควัน SmokeTrail ตลอด 12–13 |
| 13 t0 | Boost 9114376837 (Fast Whoosh By) | IgnitePuff อีกรอบ |
| 15 t1.3 | Land 9113469138 | ฝุ่น LandDust 30 ชิ้น + คลื่นกระแทกพื้น LandRing |
| 14 t0 / t2.0 / t3.45 | ServoBack 9118377325 (Robot Servo 4) / Servo / Lock | ChargeRing, PanelSparks 0.3–3.0 s, CoreGlow, แสงวาบ 3.5 s |

### P025 Sleigh Pig: เพิ่มเสียง (VFX เดิมใน template ครบแล้ว)
| จังหวะ | เสียง (ID) |
|---|---|
| Transform_ToSleigh t0 | MagicIn 9119447936 (Sparkle Bell Tree Wind Chimes 1) |
| Transform_ToSleigh t0.4 | Whoosh 9113840530 (Cloth Whoosh Light Air Wind 1) |
| Sleigh_Fly t0 | TakeOff 9113840624 (Cloth Whoosh Air Wind 3) |
| Sleigh_Fly (วน) | Bells 9114826038 (Horse Bells Sleigh 15.5 s) ดัง 0.42 เฟดเข้า/ออก |
| Transform_ToPig t0 | MagicOut 9119448154 (Sparkle Bell Tree Wind Chimes 2) + Land 9113469138 เบา ๆ |

### P030 Mecha White Tiger V2: เสียงคำราม + แปลงร่าง (VFX เดิมใน template ครบแล้ว)
ตั้งเวลาตาม event VFX เดิมใน `stepMechaTigerV2`

| จังหวะ | เสียง (ID) |
|---|---|
| Transform_Pig_To_Tiger t0 (sigil/โล่) | PowerUp 9120732643 |
| t0.3, t3.0 | Servo 9118981164 |
| t = SwapToTiger − 0.05 (≈2.08, แสงวาบเปลี่ยนร่าง) | Swap 9118201688 (Robot Debris Metal Parts) |
| t4.45 (ล็อก) | Lock 9113469138 |
| **Tiger_Roar t0.45** (วงแหวนคำรามเริ่ม 0.55) | **Roar 9120048710 (Tiger Roars 11)** |
| Tiger_Roar t0.5 | Rumble 9126100173 (Thunder + Lion roar low rumble) |
| Tiger_Jump t0.95 (ลงพื้น) | Land 9113469138 |
| Transform_Tiger_To_Pig t0 / t0.2 / SwapToPig − 0.05 (≈2.82) / t4.4 | PowerUp / ServoBack 9118377325 / Swap / Lock |

**เสียงสำรองที่เช็กแล้วว่าโหลดได้ (ยังไม่ได้ใช้)**
- 9118377325 Robot Servo 4
- 9120048719 Tiger Roars 10
- 9120047949 Tiger Roars 6
- 9126100301, 9116300504 Lion roar rumble
- 81983731621096, 101335403180775 jet loop
- 9126232748 Whoosh Phased
- 9114826043 Sleigh bells 5 s

## สำรองไว้
`ServerStorage.Backups.LimitedFX_2026-12-09.ImportedPigSkin` คือ ImportedPigSkin ก่อนแก้

## ทดสอบแล้ว (Play ใน Studio)
- เช็กเสียงทั้ง 15 ID ด้วย `ContentProvider` / `Sound.IsLoaded` ทั้งใน Edit และ Play client: โหลดได้ทุกตัว (Success)
- โคลน template ทั้ง 3 ตัว (ขนาด BodyScale จริง) มาวางใน Workspace แล้วรัน `Skin.Bind` / `Skin.Step` บน client ตามเวลาจริงของโชว์
- **P023** AeroJetShow 16.5 s
  - เสียงเล่นตรงเวลาครบ 11 จังหวะ ทุกตัว IsLoaded=true
  - JetLoop ดังสูงสุด 0.57 ตอน Boost แล้วเฟดหายหลังแปลงกลับ
  - VFX ถูกสร้างครบ: ChargeRing, CoreGlow, PanelSparks ×2, TransformBurst, BurstSparks, SmokeTrail และ IgnitePuff ที่หัวฉีด L/R, LandDust, LandRing
  - จุดติดหันขึ้นฟ้า (UpVector 0,1,0)
  - ฝุ่นอยู่ระดับพื้น (−1.8 stud จาก pivot ที่ขนาด ×2)
- **P025** SleighShow 11.5 s: MagicIn 0.0, Whoosh 0.4, TakeOff + Bells 1.2, MagicOut + Land 9.93 ตรงกับการเปลี่ยนคลิป
- **P030** TigerShow 17 s
  - Swap ตรงแสงวาบ 2.09 / 14.32
  - Roar 5.45 (Tiger_Roar t0.45), Rumble 5.50, Land 9.94
- หลัง `Skin.Reset` ไม่มีเสียงค้าง (playingAfterReset=0) ทั้ง 3 ตัว
- P025 ตัวจริงในฟาร์ม (Farm 1) ผ่าน PigAnimationController: pool เสียง 11 ตัวถูกสร้างที่ตัวหมู
- console ไม่มี error ใหม่
  - รอบแรกมีเตือน "Asset type does not match" จาก PreloadAsync ที่ส่ง string ไป แก้แล้ว (เปลี่ยนเป็นส่ง Sound instance)
  - เตือน TexturePack ที่เห็นมีมาก่อนแล้ว

## ค้าง / ข้อควรรู้
- **ยังไม่ได้ฟังเสียงจริงด้วยหู และยังไม่ได้ดู VFX ด้วยตา** (screenshot ใน Play ติดหน้าโหลด) ที่ยืนยันได้คือเวลา สถานะโหลด และ instance ที่ถูกสร้าง
  - ควรเปิด Play แล้วลูบหมู (AeroJet/Tiger show) หรือรอ SleighShow เพื่อฟังความดังและดูขนาด VFX
  - ปรับได้ใน PigShowFXConfig
- ยังไม่ได้ทดสอบ P023/P030 ตัวจริงในฟาร์ม (ไม่มีในคอกทดสอบ และไม่อยากสร้างหมูลง DataStore) แต่ใช้ path โค้ดเดียวกับที่ทดสอบ
- เสียงทั้งหมดเป็นเสียงฝั่ง client ของผู้เล่นแต่ละคน (ไม่ต้อง replicate)
- **ยังไม่ได้ Save/Publish place**

## วิธีทำต่อ
- เปลี่ยนเสียงหรือความดัง: แก้ `Sounds` ใน `PigShowFXConfig`
- เลื่อนเวลา: แก้ `At` ใน `Events`
- เพิ่มหมู Limited ตัวใหม่: เพิ่ม `Breeds.<BreedId>` ใหม่ ใช้ชื่อคลิปใน AnimSaves ของตัวนั้นได้เลย ไม่ต้องแก้โค้ด
