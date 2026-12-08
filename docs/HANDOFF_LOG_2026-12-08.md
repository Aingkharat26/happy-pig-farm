# Hand-off log 2026-12-08

## Claude: Mecha Pig ↔ White Tiger Transformer V2 (Blender)
- ทำใหม่ทั้งตัวตาม master prompt V2 ใน Blender ที่เปิดอยู่: หมูแปลงร่างเป็นเสือขาวด้วยกลไกจริง (ไม่มีการซ่อน/สลับร่าง) `TransformAmount` บน `Root_CTRL` ขับทุกชิ้น
- 160 ชิ้นส่วน 182,908 tris, rig 304 bones, 508 drivers, VFX 58 ชิ้น, 13 actions 30 FPS
- ภาพ 20 ภาพ, ชีต A–D, วิดีโอ MP4 5 คลิป, แผนที่การแปลงร่างทีละชิ้น (`TRANSFORMATION_MAP.md`)
- เวอร์ชันเกม 24,159 tris + atlas 2048 (5 texture) + FBX (ตรวจ import กลับแล้ว) + QA
- ไฟล์ local `D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\V2\Mecha_Pig_White_Tiger_Transformer_V2.blend` (V1 ต้นฉบับไม่ถูกเขียนทับ)
- สคริปต์/ภาพ/texture/วิดีโอใน `assets/pigs/MechaPigWhiteTiger/V2/` รายละเอียด `docs/HANDOFF_MECHA_PIG_WHITE_TIGER_V2_2026-12-08.md`
- ยังไม่ได้นำเข้า Roblox Studio และไม่ได้แตะ P026 (V1) ใน Studio

## Claude: Mecha Pig ↔ White Tiger V2 รอบ 2 (แก้ตามภาพอ้างอิงทุกมุม)
- หมู: ตัวกลมขึ้น จมูกยาวขึ้น หน้าขาวแถบดำพาดตา หางม้วนเห็นชัด กีบใหญ่ขึ้น หูกว้างปลายแหลม
- เสือ: ลำตัวกว้าง ท้องคอด ลายหนาและเฉียง ลายโผล่ตามการแปลงร่าง (StripeReveal) พุงไม่เป็นแผ่นดำ (แผ่นอานหด 0.75) ลายหน้าหนาขึ้น หางโค้ง S อกขาว
- ทำใหม่ทั้งหมด: VFX 58, 13 actions, ภาพ 20, ชีต A–D, วิดีโอ 5 คลิป, แผนที่การแปลงร่าง
- เวอร์ชันเกมลดเหลือ 19,827 tris (ต่ำกว่า 20k ต่อ mesh), bake atlas ใหม่ (แก้บั๊ก UV และบั๊ก bake ที่ทำให้ texture ไม่ตรง UV), FBX ตรวจ import กลับแล้ว, QA ใหม่
- ภาพเทียบกับภาพอ้างอิงใน `assets/pigs/MechaPigWhiteTiger/V2/review_round2/` รายละเอียดหัวข้อ 0 ใน `docs/HANDOFF_MECHA_PIG_WHITE_TIGER_V2_2026-12-08.md`
- ยังต่างจากภาพ: ขาหมูสั้นกว่า, แก้มหมูเหลี่ยม, หลังเสือแบนไม่มีโหนกไหล่ และไม่ได้ย่อตัว

## Claude: Mecha Pig ↔ White Tiger V2 รอบ 3 (เทียบภาพ turnaround Ref03 ครบ 5 มุม)
- เพิ่มเครื่องมือเทียบ: `v2_turnaround.py` + `turnaround_cmp.py` (หน้า ข้าง หลัง บน 3/4 ทั้งสองร่าง วางคู่กับภาพอ้างอิง)
- หมู: ขายาวขึ้น หัวใหญ่ขึ้น ลำตัวแคบลง สีเข้ม/ขาวตามภาพ หูใหญ่ขึ้นและด้านในหูสีเข้ม
- เสือ: ขาหน้าย่อหมอบ หัวต่ำลง ลายหนาขึ้น มีลายบนขาทุกท่อนและข้างหัว แผ่นก้นขาวมีลายปิดโครงสะโพก หางโค้ง S ต่ำลง
- ทำใหม่ทั้งหมด: VFX, 13 actions, ภาพ 20, ชีต A–D, วิดีโอ, เวอร์ชันเกม 19,867 tris + atlas ใหม่, FBX ตรวจ import กลับแล้ว (290 bones, 13 actions), QA ใหม่
- ภาพเทียบอยู่ใน `assets/pigs/MechaPigWhiteTiger/V2/review_round3/` รายละเอียดหัวข้อ 0 ใน `docs/HANDOFF_MECHA_PIG_WHITE_TIGER_V2_2026-12-08.md`
- ยังต่างจากภาพ: หลังเสือยังตรงไม่มีโหนกไหล่, หัวหมูยังกว้างแบน
- ตามที่ผู้ใช้ทัก: ยกคอและหัวเสือขึ้น 0.10 m (หัวสูงเกือบเท่าแนวหลังเหมือนภาพข้าง) แล้วทำภาพ วิดีโอ โมเดลเกม FBX ใหม่ทั้งชุด
- ตามที่ผู้ใช้ทักว่ามุมข้างเสือไม่ตรง: ขาหน้ายื่นไปข้างหน้า เท้าอยู่ใต้หัว ไหล่เป็นโหนกแล้วลาดไปก้น อ้าปากกว้างขึ้น ทำของใหม่ทั้งชุด (เกม 19,856 tris)
- เพิ่มเอฟเฟ็ค 10 ชิ้น (VFX รวม 68): เสาแสง, โดมโล่ตาข่าย, วงเวทย์บนพื้น, ละอองแสงลอย, ทรงกลมพลังงานระเบิด, วงคลื่นเสียงจากปากตอนคำราม, แสงประกายที่ตา ทำภาพ 20 ภาพ ชีต และวิดีโอใหม่

## Claude: นำ V2 เข้าเกมเป็น P030 (Mecha White Tiger Pig V2)
- Studio place [BETA TEST] HAPPY PIG FARM บันทึกแล้ว **TeamCreate v436** (ยังไม่ได้ publish)
- template `ServerStorage.AssetTemplates.Pigs.Limited.P030_MechaTigerV2`: 3 MeshPart (Shared 16,988 / PigOnly 1,538 / TigerOnly 2,652 tris), 148 bones, 12 ท่า, SurfaceAppearance + emissive, VFX ในเอนจิน
- ต่อสคริปต์: PigBreedRegistry, PigAI, PigCareService, PigAnimationController, RewardsAndAdminUI, PigInformationText, ImportedPigSkin (บล็อก V2 ใหม่ แยกจาก P026)
- ทดสอบใน Play: หมูเดิน, ลูบ → TigerShow, โล่, ระเบิดตอนสลับร่าง, เสือ, คำราม ภาพใน `assets/pigs/MechaPigWhiteTiger/V2/roblox/screens/`
- ผลข้างเคียงจากการทดสอบ: บัญชีแอดมินได้หมู P030 จริง 1 ตัว (ทางจดหมาย) และหมูในฟาร์ม 1 ถูก GrowAllAdult เป็นตัวโต
- P026 (V1) ไม่ได้แตะ รายละเอียดหัวข้อ 11 ใน `docs/HANDOFF_MECHA_PIG_WHITE_TIGER_V2_2026-12-08.md`
- แก้ตามผู้ใช้ทัก "ร่างเสือวิ่งอยู่ที่เดิม": server ขยับ P030 ช่วงวิ่ง/กระโดดของ TigerShow (7.0–10.2 s) ที่ 12.4 studs/s ตามจังหวะเท้า หลบรั้วและหมูตัวอื่น (`PigAI` `SHOW_RUN`, `PigService`) ทดสอบแล้ววิ่งไป 31 studs บันทึก **TeamCreate v437**

## Antigravity: แก้ Badge แจ้งเตือนปุ่มจดหมายจม/โดนตัดในกรอบ (`MailBadge`)
- Place: `[BETA TEST] HAPPY PIG FARM` (`placeId: 117448148254928`, `universeId: 10780225925`) — แก้ไขใน Edit mode (ยังไม่ได้ save/publish ขึ้น Cloud)
- สคริปต์ที่แก้: `StarterPlayer.StarterPlayerScripts.UI.RewardsAndAdminUI`
- สาเหตุ:
  1. `makeHudSquareTile` ตั้ง `wrap.ClipsDescendants = true` (บรรทัด 235) ทำให้ `MailBadge` ที่เป็นลูกของ `MailWrap` (`AnchorPoint = (1, 0)`, `Position = UDim2.new(1, 5, 0, -5)`) ถูกตัดขอบบนและขวาจมเข้าไปในกรอบปุ่ม
  2. `stroke(mailBadge, Color3.new(1, 1, 1), 2.2)` (บรรทัด 371) ไม่ได้ระบุ `Enum.ApplyStrokeMode.Border` จึงกลายเป็นเส้นขอบตัวอักษร (`Contextual`) ทำให้เลขสีขาวหนาขึ้นแทนที่จะเป็นขอบวงกลมสีขาวรอบ badge สีแดง
- การแก้ไข:
  - เปลี่ยน `wrap.ClipsDescendants = false` (ตัว `btn` ด้านในยังคง `btn.ClipsDescendants = true` เพื่อคงมุมโค้งและ sheen)
  - เพิ่ม `Enum.ApplyStrokeMode.Border` ให้ `stroke(mailBadge, Color3.new(1, 1, 1), 2.2, Enum.ApplyStrokeMode.Border)`
- ผลทดสอบ: ทดสอบใน Studio Play mode (`Client` DataModel) ยืนยัน `MailWrap.ClipsDescendants == false` และตรวจภาพจริงด้วย `screen_capture` แล้วพบว่าวงกลมสีแดงขอบขาวลอยพ้นมุมขวาบนของปุ่ม "จดหมาย" สวยงาม ไม่โดนตัดขอบและไม่ทับปุ่ม "ร้านค้า" ด้านบน
