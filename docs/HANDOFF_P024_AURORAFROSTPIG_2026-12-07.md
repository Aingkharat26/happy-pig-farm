# Hand-off: P024 Aurora Frost Pig (หมูเทพน้ำแข็งออโรร่า) — ดีไซน์ + โมเดล Limited

**วันที่:** 2026-12-07
**สถานะ:** ปั้นโมเดล + rig + export เสร็จแล้ว รอผู้ใช้อนุมัติดีไซน์ ยังไม่ทำแอนิเมชันและยังไม่ได้ติดตั้งใน Studio

## คอนเซ็ปต์
หมู Limited ธีมคริสต์มาส/ฤดูหนาว เข้าชุดกับฟาร์มคริสต์มาส
- ตัวกลมอ้วนสีขาวหิมะ ไล่สีฟ้าน้ำแข็งด้านล่าง ตาโตเงา 2 จุดไฮไลต์ แก้มชมพู
- มงกุฎน้ำแข็ง (ห่วงเงิน + คริสตัล 5 แท่ง + อัญมณีทอง)
- รัศมีเกล็ดหิมะลอยเหนือหัว (แหวนน้ำแข็ง + หนาม 6 แฉก) มี bone `Halo` แยกไว้หมุนหรือลอยขึ้นลงได้
- คริสตัลออโรร่าเรืองแสงตามแนวสันหลัง 9 แท่ง (ไล่สีเขียวมิ้นต์ไปม่วง) และหางขดคริสตัลออโรร่า
- ผ้าพันคอถักลายแดงขาว ชายผ้าห้อยพร้อมปอมปอมและกระดิ่งทอง
- ลายเกล็ดหิมะน้ำแข็งนูนที่สีข้างทั้งสองด้าน กีบคริสตัลน้ำแข็ง และกำไลเงินที่ขา

## ไฟล์ (เครื่อง local: `D:\ModelPigHappyPigFarm\P024_AuroraFrostPig`)
- `P024_AuroraFrostPig.blend` (pack textures แล้ว)
- `exports/P024_AuroraFrostPig_BaseMesh.fbx` (621 KB, preset roblox) และ `exports/P024_AuroraFrostPig.glb` (735 KB)
- `textures/T_P024_ColorMap.png`, `T_P024_MetalnessMap.png`, `T_P024_RoughnessMap.png`, `T_P024_EmissiveMask.png` (grayscale สำหรับ Roblox), `T_P024_EmissiveColor.png` (ใช้ใน Blender)
- `renders/P024_Hero.png`, `P024_Front.png`, `P024_Side.png`, `P024_Back.png`, `P024_FaceClose.png`
- สคริปต์ใน repo: `assets/pigs/AuroraFrostPig/scripts/` (`build_p024_model.py`, `render_p024.py`, `export_p024.py`) สร้างใหม่ได้ทั้งหมดแบบ headless

## สเปก
- แกน: Z ขึ้น, หน้าหมูหัน -Y, ยืนที่ Z = 0, 1 unit = 1 m (เหมือน P023) สูงรวมรัศมี 2.49 m
- Mesh 2 ชิ้น: `P024_HeadAssembly` 5,512 tris และ `P024_Body` 6,876 tris (รวม 12,388 tris)
- วัสดุ 1 ชิ้น `M_P024_Atlas` (atlas 1024² แบ่ง 4x2 ช่องสี) จึงได้ 1 SurfaceAppearance ต่อ MeshPart
- Rig `P024_Rig` 25 bones: `Root`, `BodyCore`, `Head`, `Snout`, `Ear_L/R`, `Crown`, `Halo`, `Scarf`, `ScarfTail`, `BackCrystals`, `Tail1`, `Tail2`, และขา 4 ข้าง (`LegUpper_*`, `LegLower_*`, `Hoof_*` สำหรับ FL/FR/BL/BR) ขาและหางมี weight ไล่ระหว่างข้อต่อ ชิ้นอื่นเป็น rigid
- Asset QA (profile `roblox`): **ผ่าน** ไม่มี n-gon, non-manifold, z-fighting, ชิ้นลอยผิดที่ หรือ normal กลับด้าน มี warning เดียวคือ UV ซ้อนกัน 13% ใน Body (ชิ้นโค้ง เช่น หางขดและผ้าพันคอ) ซึ่งไม่มีผลเพราะ texture เป็นแถบสีไล่ระดับ ไม่ได้ bake
- Export ตรวจแล้วโดย import กลับ: FBX และ GLB มี 25 bones, 2 meshes, 1 material

## ขั้นต่อไป (ยังไม่ได้ทำ)
1. รอผู้ใช้อนุมัติดีไซน์หรือขอแก้
2. ทำแอนิเมชันมาตรฐาน (Idle, Walk, Run, Eat, Drink, Bathing, BodyShake, Sleep, HappyJump) + ท่าพิเศษ (เช่น รัศมีหมุนและคริสตัลเรืองแสง)
3. ติดตั้งใน `ServerStorage.AssetTemplates.Pigs.Limited.P024_AuroraFrostPig` (RootPart Anchored, CanCollide false, Attributes `BreedId = "P024"`, `Rarity = "Limited"`, `Species = "AuroraFrostPig"`) และเพิ่มแถวใน `PigBreedRegistry`
