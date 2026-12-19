# Hand-off: แก้ขอบดำจางๆ รอบ UI ทุกอัน (alpha bleed) — 2026-12-19 `[UIAlphaBleed 2026-12-19]`

Owner: "แก้ UI Interface ทุกอันให้ข้างหลังโปร่งใส เพราะตอนนี้เห็นขอบสีดำจางๆทุกอัน"

Studio TeamCreate **v879** (ยังไม่ publish)

## สาเหตุที่พบ

1. **รูป UI (สาเหตุหลัก):** พิกเซลที่โปร่งใส 100% (alpha 0) ในรูปเก็บสี RGB เป็นสีดำ (0,0,0)
   Roblox ย่อ/กรองรูป (bilinear + mipmap) โดยไม่ premultiply alpha สีดำใต้ส่วนโปร่งใสจึงซึมเข้าขอบรูปที่ถูกย่อ
   ทำให้เห็นขอบดำจางๆ ตรวจจากไฟล์ที่ Roblox ส่งกลับมาจริง (asset-delivery) และยืนยันว่าเป็นแบบนี้แทบทุกรูป
2. **ขอบ default ของ GuiObject:** UI ส่วนใหญ่สร้างด้วย `Instance.new()` ในสคริปต์ ซึ่งได้ขอบ default
   `BorderSizePixel = 1`, `BorderColor3 = (27,42,53)` (เส้นสีเข้ม 1px) พบ **63 จุด** ใน PlayerGui
   (กล่อง toast, การ์ด login รายวัน, ปุ่ม VillageDialogue, badge ในหน้าให้อาหาร, ช่องตั้งชื่อหมู, Tutorial banner ฯลฯ)
3. ตรวจแล้ว **ไม่ใช่สาเหตุ:** ImageLabel ที่มีพื้นหลังทึบมีแค่ 2 อัน (`ChristmasEventUI.WarningBanner` แผงสีแดง,
   `AdminConsoleUI...TargetCard.ImageLabel` กรอบรูป avatar) = ตั้งใจออกแบบ คงไว้;
   UIStroke บนรูปมีอันเดียว (WarningBanner ขอบทอง) = ตั้งใจ คงไว้

## สิ่งที่เปลี่ยน

### 1) รูปทั้งหมดที่ใช้ในเกม แก้ alpha-bleed แล้วอัปโหลดใหม่
- สแกน id รูปจากทุกสคริปต์ (`rbxassetid://`) + ImageLabel/ImageButton/Decal/Texture ทั้ง place (ไม่รวม `ServerStorage.Backups`)
  แล้วเช็คชนิดด้วย `MarketplaceService:GetProductInfo` -> **รูป 367 id** (+ เสียง 5 id ไม่เกี่ยว)
- **330 รูปแก้แล้วอัปโหลดใหม่**, 37 รูปไม่ต้องแก้ (ขอบไม่มีความต่าง / ไม่มีส่วนโปร่งใส)
  - 313 รูป: แก้ใน Studio โดยตรง (`tools/pixelfix_studio.luau`: EditableImage อ่านพิกเซล -> เติมสีจากพิกเซลที่มองเห็นทีละชั้นออกไป -> `AssetService:CreateAssetAsync`)
  - 17 รูป (สร้างโดยบัญชีอื่น อ่าน EditableImage ไม่ได้): ดาวน์โหลดผ่าน Open Cloud asset-delivery (`tools/fetch_roblox_image_originals.py`) -> `tools/pixelfix_alpha_bleed.py` -> อัปโหลดด้วย Studio MCP `upload_image`
- alpha และพิกเซลที่มองเห็นไม่เปลี่ยนเลย (ตรวจแล้ว: ดาวน์โหลดรูปใหม่กลับมาเทียบ ภาพที่มองเห็นเหมือนเดิม 100%, เปลี่ยนแค่สีใต้ส่วนโปร่งใส)
- ทดสอบก่อนว่า Roblox เก็บสีใต้ส่วนโปร่งใสไว้จริงตอนอัปโหลด (round-trip ตรงกันทุก byte)
- **ตาราง id เก่า -> ใหม่ทั้ง 330 รายการ:** `docs/UI_ALPHA_BLEED_ID_MAP_2026-12-19.json`

### 2) เปลี่ยน id ใหม่ในเกม (Studio)
32 สคริปต์ (425 จุดใน repo / ทุกจุดใน Studio) + 6 property ของ instance:
`Shared.Config`: NPCConfig, PigCareConfig, ItemRegistry, AdventureConfig, MaterialRegistry, DailyQuestConfig, LeaderboardConfig,
CoopConfig, LiveOpsConfig, GameIcons, GiftConfig, CoopBoothConfig, FarmLevelConfig, ExpeditionConfig;
`Shared.Modules`: PigBreedingAnimationUI, ItemEffectInfo, PigBirthRevealUI; `ReplicatedFirst.LoadingScreen`;
`ServerScriptService.Services.PlayerService`; `StarterPlayerScripts`: ChristmasEventClient, PigInspectController,
CareAnimationController, PigCareHUD, PigMarketUI, GameHUD, RewardsAndAdminUI, CandyCaneShopUI, AdminConsoleUI,
AdminAnnouncementUI, GiftShopUI, OfflineProgressToast, FarmLevelUI.
ตรวจซ้ำแล้ว: ไม่เหลือ id เก่าในเกม (นอก Backups)

### 3) ลบขอบ default 1px สีเข้ม
- ใหม่ `StarterPlayer.StarterPlayerScripts.UIBorderGuard` (LocalScript, repo `src/Client/UIBorderGuard.client.lua`):
  ตั้ง `BorderSizePixel = 0` ให้ GuiObject ใน PlayerGui ที่ยังเป็นขอบ default (1px + สี 27,42,53) ทั้งตอนเริ่มและตอนสร้างใหม่
  ขอบสี/ขนาดอื่นถือว่าตั้งใจ ไม่แตะ; ถ้าต้องการขอบ default ให้ใส่ attribute `KeepBorder = true`
- แก้ template แบบ static: `StarterGui.PigInformation.Journal.Pages.RenameDialog.Input` BorderSizePixel 0
- หลังแก้ใน Play Mode: ขอบ default ที่เหลือ = 0

### 4) Repo
- `src/**` + `assets/ui/**/asset_ids.json` + install script 2 ไฟล์: เปลี่ยน id เก่า -> ใหม่ (38 ไฟล์)
- รัน `tools/pixelfix_alpha_bleed.py` กับ PNG ใน `assets/ui` ทั้งหมด (462/536 ไฟล์) เพื่อให้อัปโหลดครั้งหน้าไม่มีขอบดำอีก
- เครื่องมือใหม่: `tools/pixelfix_alpha_bleed.py`, `tools/pixelfix_studio.luau`, `tools/fetch_roblox_image_originals.py`

## สิ่งที่สำรองไว้
- `ServerStorage.Backups.UIAlphaBleed_2026-12-19` — สำเนาก่อนแก้ของทั้ง 32 สคริปต์ (attribute `OriginalPath` บอกที่อยู่เดิม, Script/LocalScript ถูก disable)
- id เก่ายังอยู่บน Roblox ครบ ย้อนกลับได้ด้วยตาราง map (สลับ key/value)

## สิ่งที่ทดสอบแล้ว
- Play Mode desktop: หน้าโหลด, Daily Login, HUD, Leaderboard — รูปโหลดครบ
- ภาพ in-game เปรียบเทียบ id เก่า/ใหม่ + ภาพจำลองการย่อแบบ Roblox (`simulated_before_top_after_bottom.png`: แถวบนเดิมมีขอบเข้ม แถวล่างสะอาด)
- iPhone 14 (StudioDeviceSimulator): HUD + Leaderboard
- PreloadAsync: รูปใน PlayerGui 85 id สำเร็จทั้งหมด; id ใน Shared.Config 224/225 สำเร็จ (ตัวที่ fail คือ `138081500` = **เสียง** SuccessSoundId ของเดิม ถูกดึงมาทดสอบเอง ไม่ใช่ปัญหา)
- Console Client/Server: ไม่มี error (มีแค่ warning ของ 138081500 จากการทดสอบข้างบน)
- ภาพ: `docs/screenshots/ui_alpha_bleed_2026-12-19/`

## สิ่งที่ยังค้าง
- ยังไม่ publish
- ยังไม่ได้เปิดดูทุกหน้า (shop/bag/pig info/birth reveal/admin console) แบบ screenshot ทีละหน้า — ตรวจด้วยการโหลดรูปทุก id และ scan PlayerGui แทน
- รูปที่สร้างโดย Roblox (thumbnail avatar `rbxthumb://`) ไม่ได้แตะ
- 3D Decal/Texture ใน Workspace ที่ใช้ id เดียวกันได้ id ใหม่ไปด้วย; Decal อื่นๆ ที่ไม่ใช่ UI ไม่ได้ตรวจ
- `assets/ui/player_birth/` เป็นไฟล์ที่ยังไม่ได้ commit ของงานอื่น — แก้ id/PNG ให้แล้วแต่ไม่ได้ commit แทน

## วิธีทำต่อ
- **อัปโหลดรูปใหม่ทุกครั้ง** ให้รัน `python tools/pixelfix_alpha_bleed.py <ไฟล์หรือโฟลเดอร์>` ก่อนอัปโหลด
- รูปที่อยู่บน Roblox แล้ว: เปิด Studio, วางโค้ดใน `tools/pixelfix_studio.luau` ใน execute_luau แล้วเรียก `_G.__ALPHA_RUN({"<id>", ...})` -> ผลอยู่ใน `_G.__ALPHA_MAP`
- UI ใหม่ที่สร้างด้วย `Instance.new` ไม่ต้องตั้ง BorderSizePixel เอง UIBorderGuard จัดการให้ (ถ้าอยากได้ขอบให้ตั้งสี/ขนาดเอง หรือใส่ `KeepBorder`)
