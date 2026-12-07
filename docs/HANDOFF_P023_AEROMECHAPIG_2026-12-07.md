# Hand-off: P023_AeroMechaPig Model & Animation Installation

**วันที่:** 2026-12-07  
**สถานะ:** เสร็จสมบูรณ์ & ผ่านการ Playtest ในฟาร์มจริงแล้ว (Edit mode)

## สรุปการติดตั้งแม่แบบ `P023_AeroMechaPig`
- **ตำแหน่งแม่แบบใน Studio:** `ServerStorage.AssetTemplates.Pigs.Limited.P023_AeroMechaPig`
- **โครงสร้างกระดูก (Skeleton):** ย้ายโมเดลจาก `Workspace.Scene` พร้อมโครงกระดูกครบทั้ง **37 Bones** (รวม `Root` และ `BodyCore` ครบถ้วน) ไปแทนที่แม่แบบเดิม และเคลียร์ `Workspace.Scene` ออกแล้ว
- **การตั้งค่า RootPart & Attributes:**
  - `RootPart.Anchored = true`
  - `RootPart.CanCollide = false`
  - `BreedId = "P023"`
  - `GroundOffsetFromMesh = (0, 0, 0)`
  - `Rarity = "Limited"`
  - `Species = "AeroMechaPig"`

## คลิปแอนิเมชันทั้งหมด 15 คลิป (`P023_AeroMechaPig.AnimSaves`)
ย้ายจาก `ServerStorage.RBX_ANIMSAVES.Scene` เข้ามาไว้ใน `P023_AeroMechaPig.AnimSaves` พร้อมตั้งค่า `Loop`:

- **One-shot (`Loop = false`) — 5 คลิป:**
  - `07_BodyShake`
  - `09_HappyJump`
  - `10_TransformToJet`
  - `14_TransformToPig`
  - `15_JetLanding`
- **Loop (`Loop = true`) — 10 คลิป:**
  - `01_Idle`
  - `02_Walk`
  - `03_Run`
  - `04_Eat`
  - `05_Drink`
  - `06_Bathing`
  - `08_Sleep`
  - `11_JetIdle`
  - `12_JetFly`
  - `13_JetBoost`

## การตรวจสอบ (QA / Playtest)
- ตรวจสอบแล้วใน Studio (`Edit` mode): คลิปทั้ง 15 ตัวมีค่า `Loop` และ Attributes ครบตรงตามสเปก (`RootPart.Anchored = true`, `CanCollide = false`, `BreedId = "P023"`, `GroundOffsetFromMesh = (0, 0, 0)`, `Rarity = "Limited"`, `Species = "AeroMechaPig"`)
- ทดสอบ Playtest ในฟาร์มจริงเรียบร้อย: `P023` สปอว์นและเล่นแอนิเมชัน (รวมถึงแปลงร่างเจ็ต `AeroJetShow`) ในฟาร์มได้สมบูรณ์ ไม่พบ error จาก `P023`
