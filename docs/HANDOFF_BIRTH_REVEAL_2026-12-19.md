# Hand-off: การ์ดเปิดตัวลูกหมูเกิดใหม่ตามความหายาก `[BirthReveal 2026-12-19]`

Studio: Raise a Piggy! [BETA] (TeamCreate) บันทึกแล้ว **version 873** (ยังไม่ publish)

## สิ่งที่เปลี่ยน

| ที่ | อะไร |
|---|---|
| `ReplicatedStorage.Shared.Modules.PigBirthRevealUI` (ใหม่) | การ์ดเปิดตัวลูกหมู = repo `src/Shared/Modules/PigBirthRevealUI.lua` (ตรงกับ Studio ทุกไบต์, เช็ค hash แล้ว) |
| `StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController` | ใน handler `Remotes.PigBirth.OnClientEvent` เพิ่มบล็อก `[BirthReveal 2026-12-19]` หลัง `if not info then return end` เรียก `PigBirthRevealUI.Show({BreedId, Gender, Generation, PigId, Language})` (pcall require) — toast เดิมยังอยู่ |
| `ReplicatedStorage.Shared.Config.Localization` | key ใหม่ `BirthRevealRarityCommon/Uncommon/Rare/Epic/Legendary/Special/Secret`, `BirthRevealOk` (= "รับ"/"OK") — แก้ใน repo `src/Shared/Config/Localization.lua` ด้วย |

ไม่ได้แก้ server: ชื่อ remote `PigBirth` และ payload เหมือนเดิม (อีก thread กำลังเปลี่ยนการคลอดเป็นกดที่แม่หมู -> `Breeding.Deliver` -> `grant()` -> notify เดิม จึงได้การ์ดนี้อัตโนมัติ)

> PigInspectController ใน repo ไม่มีไฟล์นี้ (อยู่แค่ใน Studio) — patch ที่ใส่:
> ```lua
> 		-- [BirthReveal 2026-12-19] per-rarity reveal card (queued; payload of PigBirth unchanged)
> 		task.spawn(function()
> 			local okReveal, Reveal = pcall(require, Shared.Modules.PigBirthRevealUI)
> 			if okReveal and Reveal then
> 				(Reveal :: any).Show({ BreedId = id, Gender = sex, Generation = generation, PigId = _pigId, Language = language })
> 			end
> 		end)
> ```

## เส้นทางการคลอดที่โชว์การ์ด
ทุกทางที่ server ยิง `Remotes.PigBirth`:
- คลอดตามเวลา: `PigBreedingService.Step` -> `notify` ใน `PigService.advanceBreeding` (รวม Labor Potion / admin "เร่งคลอดทันที" ที่ผ่าน Step เหมือนกัน) และคลอดออฟไลน์ตอนเข้าเกม (การ์ดรอจนหน้าโหลด `HappyPigLoadingScreen` ปิด, สูงสุด 90 วิ)
- Co-op Booth: `PigService.SpawnBornChild`
- ทางใหม่ของอีก thread (กดแม่หมู) ถ้ายังยิง `PigBirth` เดิม ก็ได้การ์ดเหมือนกัน

## Rarity -> กรอบ
Common->Common, Uncommon->Uncommon, Rare->Rare, Epic->Epic, Legendary->Legend, Special->Spacial, Secret->Secret.
**Limited ไม่มีการ์ด** (owner สั่ง "Limited ไม่เอา") — Limited และ rarity ที่ไม่รู้จัก ถูกข้าม เหลือแค่ toast `PigBirthNotice` เดิม

## แอนิเมชัน
- พื้นหลังมืด, การ์ด pop 0.6 -> 1.05 -> 1 (Back), แสงหมุน (LightRays) + glow นุ่มหลังแท่น ย้อมสีตามระดับ
- หมู 3D (ใช้ `PigPortrait3D.CloneVisualPig` แบบเดียวกับ PigBreedingAnimationUI; ใช้โมเดลลูกหมูตัวจริงจาก `workspace.World.FarmPlots` ด้วย attribute `PigId` ถ้าเจอ ไม่งั้นใช้ `Shared.PigPreviews[BreedId]`) หล่นลงแท่น + squash bounce + หายใจ/ส่ายตัว
- ชื่อหมู (`PigDisplayName` หรือชื่อสายพันธุ์ TH/EN) พิมพ์ทีละตัวบนป้าย, ป้าย banner = ชื่อระดับ TH/EN ตามภาษาผู้เล่น
- ระดับ: Common/Uncommon ~1.5 วิ เรียบๆ; Rare/Epic ~2 วิ + sparkle burst; Legend/Spacial/Secret ~3 วิ มี build-up สั่น + ประกายถูกดูดเข้าแท่น + แฟลช (Secret แฟลชม่วงเข้มแบบจักรวาล) + ประกายลอยต่อเนื่อง
- ปิด: ปุ่ม "รับ" (กดได้เมื่อแอนิเมชันจบ), คลิกนอกการ์ด (หลังจบ), Esc/Enter/ปุ่มจอย, และปิดเองที่ 8 วิ (failsafe ทำลายที่ 10 วิ) — ไม่บล็อกอินพุตค้าง
- หลายตัวพร้อมกัน = เข้าคิวเล่นทีละใบ (สูงสุด 12)
- ขนาด: การ์ด 4:3 (UIAspectRatioConstraint) สเกลให้ส่วนที่เป็นภาพการ์ดสูงไม่เกิน 90% / กว้างไม่เกิน 92% ของจอ

## Asset (ไม่มี emoji)
`assets/ui/birth_reveal/asset_ids.json`
| ชื่อ | id |
|---|---|
| Common | rbxassetid://128970485774537 |
| Uncommon | rbxassetid://92560734677375 |
| Rare | rbxassetid://94883645469439 |
| Epic | rbxassetid://118055231017478 |
| Legend | rbxassetid://85378770919643 |
| Spacial | rbxassetid://82295784558006 |
| Secret | rbxassetid://116579831741049 |
| SoftGlow (เจนใหม่) | rbxassetid://116370561677268 |
| LightRays (เจนใหม่) | rbxassetid://82607100245665 |
| Sparkle (ใช้ซ้ำจาก breed popup) | rbxassetid://107963303382546 |

ไฟล์: ต้นฉบับ 2336x1752 `assets/ui/birth_reveal/BirthReveal_<Rarity>.png`, ตัวอัปโหลด 1024x768 `assets/ui/birth_reveal/upload1024/`. สคริปต์ `tools/make_birth_reveal_1024.py` (ย่อ), `tools/gen_birth_reveal_fx.py` (glow/rays). อัปโหลดผ่าน Studio MCP `upload_image` จาก `python -m http.server`.
Layout (สัดส่วนของรูปเต็ม, ตรวจกับทั้ง 7 รูปแล้ว): Banner {0.283,0.131,0.428,0.097}, Stage {0.24,0.29,0.52,0.40}, ขาหมูที่ y 0.64, ป้ายชื่อ {0.308,0.731,0.385,0.068}, ปุ่ม {0.377,0.839,0.252,0.074}, ขอบการ์ดจริง {0.10,0.045,0.80,0.885}

## Backup
`ServerStorage.Backups.BirthReveal_2026-12-19` — `PigInspectController`, `Localization` (ก่อนแก้)

## ทดสอบแล้ว (Play Mode)
- ยิง `Remotes.PigBirth:FireClient` จาก Server (เส้นทาง client จริง) ด้วย C001, U001, R001, E001, L001/L002, SP001, SC001/SC002: การ์ดถูกกรอบ/ข้อความ/หมู ทั้ง 7 ระดับ
- LM001 (Limited) ถูกข้าม ไม่มีการ์ด
- คิว 2 ใบ: กด "รับ" ใบแรก -> ใบที่สองขึ้นต่อ; คลิกนอกการ์ดปิดได้; คลิกในการ์ดไม่ปิด; ปิดเองหลัง 8 วิ
- ยิงตอนหน้าโหลดยังเปิด: การ์ดรอ แล้วขึ้นหลังกดเข้าฟาร์ม
- มือถือ: Device Simulator iPhone 14 (749x388) การ์ดสูง 90% ของจอ ไม่ล้น
- LogService Client + Server: error/warning 0
- ไม่ได้ใส่คำสั่งทดสอบถาวรในเกม (ทดสอบผ่าน execute_luau เท่านั้น ไม่มีอะไรต้องลบ)
- Screenshots: `docs/screenshots/birth_reveal_2026-12-19/` (desktop_*.jpg 7 ระดับ, phone_iphone14_Legendary.jpg)

## ยังค้าง
- ยังไม่ได้ทดสอบการคลอดจริงจากแม่หมูที่ตั้งท้อง end-to-end (ทดสอบผ่าน remote เดิมแทน) — ควรลองตอน flow "กดแม่หมู" ของอีก thread เสร็จ
- ขนาด 800x360 / 667x375 ยังไม่ได้เปิดใน simulator จริง (คำนวณแล้วการ์ด ~90% ความสูง)
- ยังไม่มีเสียง
- ยังไม่ publish

## ทำต่อยังไง
- ปรับเวลา/ความแรง: ตาราง `STYLE` (Level 1-3) และตัวแปร `buildUp/fallTime/doneT` ใน `play()`; `AUTO_CLOSE`
- เปลี่ยนรูปกรอบ: วางไฟล์ใหม่ใน `assets/ui/birth_reveal/` -> `python -I tools/make_birth_reveal_1024.py` -> อัปโหลด -> แก้ `FRAMES` + `asset_ids.json`
- อยากให้ Limited มีการ์ด: เพิ่ม `Limited = "<frame>"` ใน `RARITY_FRAME` + key `BirthRevealRarityLimited`
- ทดสอบเร็ว: ใน Play (Server) `game.ReplicatedStorage.Remotes.PigBirth:FireClient(player, "L001", "Female", 2, "x", {})`
