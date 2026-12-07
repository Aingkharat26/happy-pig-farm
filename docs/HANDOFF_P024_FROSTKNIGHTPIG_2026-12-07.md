# Hand-off: P024 Frost Knight Pig (หมูอัศวินน้ำแข็ง) — ดีไซน์ Limited รอบ 2

**วันที่:** 2026-12-07
**สถานะ:** ปั้นสดใน Blender ที่ผู้ใช้เปิดอยู่ + rig + export เสร็จ รอผู้ใช้อนุมัติดีไซน์ ยังไม่ทำแอนิเมชัน ยังไม่ติดตั้งใน Studio
แทนดีไซน์รอบแรก `P024_AuroraFrostPig` (ผู้ใช้ไม่ชอบ ดู HANDOFF_P024_AURORAFROSTPIG)

## วิธีต่อ Blender ที่เปิดอยู่
ตัวเชื่อม Blender MCP ของ Claude ใช้โปรโตคอลคนละแบบกับ add-on `MCP for Blender` (`blender_mcp.py`, พอร์ต 9876) จึง timeout
ใช้ `scripts/blender_live.py` ส่งโค้ดตรงเข้า socket แทน (`{"type":"execute_code"}`): `python blender_live.py build_p024_knight.py`
add-on ห้าม `read_factory_settings` สคริปต์จึงลบเฉพาะ collection/ข้อมูล P024 ของตัวเองก่อนสร้างใหม่

## ดีไซน์
หมูชมพูตัวกลมตาโต ใส่ชุดเกราะคริสตัลน้ำแข็งขอบทอง:
- หมวกเกราะคริสตัล ขอบคิ้วทอง สันกลางทอง มงกุฎคริสตัลน้ำแข็ง 5 แท่ง อัญมณีออโรร่าที่หน้าผาก หูทะลุช่องหมวกและมีห่วงทอง
- เกราะหลัง 3 ชั้นซ้อนกันแบบเกล็ด เกราะไหล่ 2 ข้างพร้อมหมุดคริสตัล เกราะอกพร้อมอัญมณีออโรร่า
- คริสตัลออโรร่าเรืองแสง 7 แท่งงอกจากร่องระหว่างเกราะหลัง
- ผ้าคลุมกำมะหยี่สีน้ำเงิน ปกขนสีขาว ขอบทอง เข็มกลัดทอง และลายเกล็ดหิมะทอง
- สนับแข้งคริสตัลพร้อมแถบทอง กีบสีเหล็กเข้ม หางขดสีชมพูปลายคริสตัล

## ไฟล์ (local `D:\ModelPigHappyPigFarm\P024_FrostKnightPig`)
- `P024_FrostKnightPig.blend` (ไฟล์ที่เปิดอยู่ใน Blender ของผู้ใช้, pack textures แล้ว)
- `exports/P024_FrostKnightPig_BaseMesh.fbx` (1,077 KB) และ `exports/P024_FrostKnightPig.glb` (1,322 KB)
- `textures/` ColorMap, MetalnessMap, RoughnessMap, EmissiveMask (Roblox), EmissiveColor (Blender)
- `renders/` Hero, Front, Side, Back, FaceClose
- repo: `assets/pigs/FrostKnightPig/{scripts,renders,textures}`

## สเปก
- Z ขึ้น, หน้าหัน -Y, ยืนที่ Z = 0, หน่วยเมตร (เหมือน P023) สูง 2.16 m
- `P024_HeadAssembly` 7,596 tris, `P024_Body` 18,616 tris (ทั้งคู่ต่ำกว่าเพดาน 20k ต่อ MeshPart ของ Roblox)
- วัสดุ 1 ชิ้น `M_P024_Atlas` (atlas 1024² 4x2 ช่อง: SKIN, ARMOR, GOLD, ICE, AURORA, CAPE, FUR, DARK)
- Rig `P024_Rig` 23 bones: Root, BodyCore, Head, Snout, Ear_L/R, Crown, Cape, BackCrystals, Tail1, Tail2 และขา 4 ข้าง (LegUpper/LegLower/Hoof)
- Asset QA (roblox): ผ่าน ไม่มี z-fighting/หน้าซ้อนกลับด้าน (แก้เกราะอกทับเกราะไหล่ และสนับแข้งทับขาแล้ว) warning: UV ซ้อน 28% (แถบสีไล่ระดับ ไม่ได้ bake) และ duplicate verts 4 จุดระหว่างชิ้นที่ชนกัน
- Export ตรวจด้วยการ import กลับ: 23 bones, 2 meshes, 1 material

## ขั้นต่อไป
1. รอผู้ใช้อนุมัติหรือขอแก้ (ผ้าคลุมยังแข็งเป็นทรงกล่อง ปรับให้พลิ้วได้ถ้าต้องการ)
2. แอนิเมชันมาตรฐาน + ท่าพิเศษ (คริสตัลเรืองแสง ผ้าคลุมพลิ้ว)
3. ติดตั้งใน `ServerStorage.AssetTemplates.Pigs.Limited.P024_FrostKnightPig` + แถวใน `PigBreedRegistry`
