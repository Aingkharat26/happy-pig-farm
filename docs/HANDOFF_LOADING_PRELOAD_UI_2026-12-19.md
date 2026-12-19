# Hand-off: หน้าโหลดรอรูปภาพ/UI ให้ครบก่อนเข้าเกม (2026-12-19)

Studio TeamCreate **v868** (ยังไม่ publish) · place 117448148254928

## ปัญหา
เดิมหน้าโหลด (`ReplicatedFirst.LoadingScreen`) แค่รอ `game.Loaded` แล้วเลื่อนแถบปลอม ~1.4 วิ ก็ให้กดเข้าเกม
ไอคอน/รูป UI (HUD, ร้าน, กระเป๋า ฯลฯ) จึงยังดาวน์โหลดไม่เสร็จ เห็นรูปโผล่ทีหลังตอนเข้าเกม

## สิ่งที่เปลี่ยน
1. **ใหม่** `ReplicatedStorage.Shared.Modules.UIAssetPreloader` (ModuleScript) = `src/Shared/Modules/UIAssetPreloader.lua`
   - รอ `game:IsLoaded()` (สูงสุด 20 วิ) -> รอ PlayerGui นิ่ง (ไม่มี ScreenGui ใหม่ 1.25 วิ, สูงสุด 6 วิ) ให้ HUD ที่สร้างตอนรัน (HappyPigGameHUD ฯลฯ) มีครบ
   - เก็บ asset id: (ก) รูปใน PlayerGui (Image/HoverImage/PressedImage, Decal/Texture) ยกเว้นหน้าโหลดเอง — ตัวที่มองเห็นอยู่ก่อน (ข) ทุก `rbxassetid://` / `rbxthumb://` ใน `Shared.Config` ทุกโมดูล (GameIcons, ItemRegistry, MaterialRegistry, FarmLevelConfig, PigCareConfig ก่อน) + `Shared.Modules.ItemEffectInfo` เดินตารางแบบ recursive; ข้าม key ที่เป็น sound/music/audio/anim/mesh; dedupe
   - `ContentProvider:PreloadAsync` ทีละ 30 ตัว ผ่าน ImageLabel ชั่วคราว (ไม่ parent) — **ข้อควรรู้:** ส่ง id เป็น string ตรง ๆ รูปจะได้ `AssetFetchStatus.Failure` ทุกตัว ต้องห่อด้วย ImageLabel
   - นับ failed แต่ไม่หยุด; **hard timeout 25 วิ** หลังเริ่มเก็บ id -> ปล่อยผู้เล่นเข้าเกมได้ + `warn` จำนวนที่ค้าง
   - คืนค่า `{ total, loaded, failed, timedOut, elapsed }`
2. **แก้** `ReplicatedFirst.LoadingScreen` (export ครั้งแรกเป็น `src/ReplicatedFirst/LoadingScreen.client.lua`, ตรงกับ Studio byte-for-byte)
   - แถบโหลด + ข้อความสถานะขับจาก preloader: TH `กำลังโหลดรูปภาพและ UI... 45/263`, EN `Loading images & UI... 45/263` (อัปเดตทุก 0.15 วิ, สลับ TH/EN ได้ระหว่างโหลด)
   - ปุ่ม `EnterButton` "เข้าสู่ฟาร์มเลย!" + กดปุ่มใดก็ได้ จะทำงานเฉพาะหลังโหลดเสร็จหรือ timeout
   - ถ้าหาโมดูลไม่เจอ/require พัง -> กลับไปใช้แถบปลอมแบบเดิม (ไม่ค้าง)
   - ตั้ง attribute บน LocalPlayer: `UIPreloadTotal/Loaded/Failed/TimedOut/Seconds` (ไว้ดีบัก)
   - ชื่อ ScreenGui `HappyPigLoadingScreen`, DisplayOrder 100 และการซ่อน/Destroy คงเดิม (FarmLevelUI, OfflineProgressToast ที่รอหน้าโหลดยังทำงาน)

## Asset ID
ไม่มีรูปใหม่ (ไม่มีไอคอนใหม่ในเกม, ไม่ใช้ emoji)

## สำรอง
ไม่ได้ทำ backup ใน ServerStorage — ซอร์สเดิมของ LoadingScreen ดูได้จาก Studio version history (v867 หรือก่อนหน้า); ส่วนที่เปลี่ยนเฉพาะ: ตาราง TEXT (+Assets), ตัวแปร assetLoaded/assetTotal, applyLanguage (step 3), และบล็อก progress ท้ายไฟล์

## ทดสอบแล้ว (Play Mode)
- ปกติ: 263 รูป, failed 0, timedOut false, ~6.3 วิ (รวมรอ game load + HUD), แถบวิ่ง 150/265 -> 240/265 -> พร้อม; ปุ่มเข้าเกมซ่อนจนโหลดเสร็จ
- กดปุ่มเข้าเกม -> หน้าโหลดหาย, Daily Login + Offline toast ขึ้นพร้อมไอคอนครบทันที
- Timeout บังคับ (`PreloadTimeoutOverride=0.3` บนโมดูล): loaded 1/263, timedOut true, ปุ่มเข้าเกมขึ้น -> เข้าเกมได้ (ลบ attribute แล้วก่อนเซฟ)
- Console ไม่มี error (มีแค่ `[ChristmasEvent] Waiting until ...`)
- ภาพมือถือ 667x375: ยังไม่ได้ทดสอบ (layout ของหน้าโหลดไม่ได้แก้)

## Hook ทดสอบ (Studio เท่านั้น)
ตั้ง attribute `PreloadTimeoutOverride` (วินาที) บน `ReplicatedStorage.Shared.Modules.UIAssetPreloader` ใน Edit ก่อนกด Play (หรือบน LocalPlayer) เพื่อจำลอง timeout; ในเซิร์ฟเวอร์จริงไม่สนใจ

## รอบ 2 (owner: "หลอดโหลดให้เป็นหลอดโหลด access เกมจริง") — Studio v871
- ช่วงแรกของหลอดไม่ใช่ค่าปลอมแล้ว: `UIAssetPreloader` เฟส "game" วัดคิวดาวน์โหลดของเกมจริง (`ContentProvider.RequestQueueSize` = mesh/texture/sound ของแมพ) รอจน `game:IsLoaded()` และคิวเป็น 0 (สูงสุด 20 วิ) แล้วรายงาน (โหลดเสร็จ / จำนวนสูงสุดที่เคยเข้าคิว)
- LoadingScreen: ข้อความ TH `กำลังโหลดเกม... x/y` / EN `Loading game... x/y`; หลอด 5-50% = โหลดเกมจริง, 52% = รอ HUD, 52-98% = รูป UI จริง, 100% = พร้อม (ไม่มีขั้นที่ใช้ task.wait หลอกแล้ว ยกเว้นทางสำรองตอนหาโมดูลไม่เจอ)
- attribute ดีบักเพิ่ม: `UIPreloadGameAssets`, `UIPreloadGameSeconds`
- ทดสอบ: Studio วัดได้ 124 asset ของเกมใน 1.3 วิ แล้วรูป UI 265 รูป (failed 0) แถบวิ่งต่อเนื่องจนปุ่มขึ้น รวม ~7.4 วิ; Console ไม่มี error (ในเครื่องจริง/มือถือเฟสเกมจะนานกว่าใน Studio)

## ค้าง / ทำต่อ
- Publish place เมื่อพร้อม
- ถ้าเพิ่มโมดูล config ที่มีรูปไว้นอก `Shared.Config` ให้เพิ่มชื่อใน `EXTRA_MODULES` ของ UIAssetPreloader
- ปรับเวลา: `DEFAULTS.preloadTimeout` (25), `settleMax` (6), `batchSize` (30)
