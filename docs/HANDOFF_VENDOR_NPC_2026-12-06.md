# เอกสาร Handoff: PinkPigGirl Shopkeeper Vendor NPC (`Vendor_Wave_Loop`)

- **วันที่**: 2026-12-06
- **Roblox Place**: `[BETA TEST] HAPPY PIG FARM` (`Place ID: 117448148254928`, `Universe ID: 10780225925`)
- **Asset Workspace**: `D:\ModelPigHappyPigFarm\VendorNPC_PinkPigGirl\`

---

## 1. Deliverables (สร้างใหม่ทั้งหมดจากศูนย์ใน Blender 5.3)
- **Blender Project**: `D:\ModelPigHappyPigFarm\VendorNPC_PinkPigGirl\PinkPigGirl_Vendor.blend` (packed textures, 52-bone rig, `Blink` shape key, ONLY `Vendor_Wave_Loop`)
- **GLB Export**: `D:\ModelPigHappyPigFarm\VendorNPC_PinkPigGirl\PinkPigGirl_Vendor.glb` (embedded textures, skinning, `Blink` morph target, `Vendor_Wave_Loop`)
- **FBX Full Character (Roblox-ready)**: `D:\ModelPigHappyPigFarm\VendorNPC_PinkPigGirl\PinkPigGirl_Vendor.fbx` (`FBX_SCALE_UNITS`, embedded textures, triangulated, no leaf bones, `Vendor_Wave_Loop`)
- **FBX Standalone Animation Clip**: `D:\ModelPigHappyPigFarm\VendorNPC_PinkPigGirl\Vendor_Wave_Loop.fbx` (armature-only clip สำหรับนำเข้าเล่นแยกใน Roblox Animation Editor)
- **Builder Scripts & Textures & Renders (synced to repo)**:
  - `assets/characters/VendorNPC_PinkPigGirl/scripts/generate_vendor_textures.py`
  - `assets/characters/VendorNPC_PinkPigGirl/scripts/build_vendor_npc.py`
  - `assets/characters/VendorNPC_PinkPigGirl/textures/T_Vendor_*.png` (11 PNGs)
  - `assets/characters/VendorNPC_PinkPigGirl/renders/Vendor_Wave_Front.png`, `Vendor_Wave_Back.png`

---

## 2. Character, Rig & Animation Specs
- **Proportions & Design**: สัดส่วน Chibi (~2.5 หัวสูง, ~1.22 m), ตากลมโตสีน้ำตาลประกาย + คิ้วโค้ง + ยิ้มกว้าง + แก้มชมพู, ผมชมพูหน้าม้าโค้ง + เปียคู่ยาวผูกโบว์แดง, หมวกบอนเน็ตสีขาวประดับดอกไม้ชมพู/แดง, เสื้อแขนพองขาว + โบว์คอแดง, ชุดกระโปรงชมพูขอบลูกไม้ขาว + ผ้ากันเปื้อนขาวลายหมู, เข็มขัดหนังสีน้ำตาลหัวทองพร้อมกระเป๋าเอว 2 ข้าง, รองเท้าบูทสีน้ำตาล, และ **มือ 5 นิ้วครบทั้งซ้าย-ขวา**
- **Skeleton (`VendorNPC_Rig`, 52 bones)**: `Root` (unweighted at origin), `Hips`, `Spine`, `Chest`, `Neck`, `Head`, `Shoulder/UpperArm/Forearm/Hand.L/R`, **20 finger bones** (`Thumb/Index/Middle/Ring/Pinky_01/02.L/R`), **6 braid bones** (`Braid_01..03.L/R`), **4 skirt bones** (`Skirt_F/B/L/R`), และ `Thigh/Shin/Foot/Toe.L/R`
- **Animation (ONLY ONE CLIP)**: **`Vendor_Wave_Loop`**
  - `3.0 seconds` @ `30 FPS` (`frames 1..91`, seamless loop)
  - `loop_check.py`: **`loops: true, pops: [], hitches: []`**
  - ยกมือขวาโบกทักทายลูกค้าอย่างเป็นธรรมชาติ, มือซ้ายพักข้างลำตัว, เอียงหัวเบาๆ, กะพริบตาธรรมชาติ (`Blink` shape key), หายใจ/โยกลำตัวเบาๆ, ผมเปียและกระโปรงแกว่งตาม, เท้าติดพื้น `Z = 0` ไม่เลื่อน

---

## 3. Cleanup & Next Steps
- ลบโฟลเดอร์ `D:\ModelPigHappyPigFarm\chibi_characters` ออกเรียบร้อยแล้วตามคำขอ
- เปิด `PinkPigGirl_Vendor.blend` ใน Blender หรือนำเข้า `PinkPigGirl_Vendor.fbx` / `PinkPigGirl_Vendor.glb` + `Vendor_Wave_Loop.fbx` เข้า Roblox Studio ได้ทันที
- กด **Push** ใน **Fork** เพื่อส่ง branch `DrNeet-DEV` ขึ้น `origin/DrNeet-DEV`
