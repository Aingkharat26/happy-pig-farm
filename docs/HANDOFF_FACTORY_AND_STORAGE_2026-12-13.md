# Hand-off Log — Factory Processing Balance, Limited Block & Pig Storage Expansion (5→30) — 2026-12-13

## 1. Roblox Studio & TeamCreate Status
- **Place ID:** `117448148254928` (`[BETA TEST] Raise a Piggy!`)
- **TeamCreate Saved Version:** **604**

## 2. สรุปการตรวจสอบราคาแปรรูปหมู & การบล็อกระดับ `Limited`
- **สูตรคำนวณแปรรูป (`computeFactoryPayout` ใน `FarmUpgradeAndFactoryService`):**
  `base * 1.25 * rarityMult * weightMult * (1 + factoryBonusPct/100)`
- **ราคาอ้างอิงตามระดับ (ที่น้ำหนักเป้าหมาย & โรงงาน Lv.1):**
  - `Common` (`P001`, `P003`–`P006`, base `200–300`, `×1.00`): **250 – 375 เหรียญ**
  - `Uncommon` (`P002`, `P007`–`P010`, base `450–550`, `×1.35`): **759 – 928 เหรียญ**
  - `Rare` (`P011`–`P014`, base `1,200–1,600`, `×1.85`): **2,775 – 3,700 เหรียญ**
  - `Epic` (`P015`–`P018`, base `3,500–4,500`, `×2.60`): **11,375 – 14,625 เหรียญ**
  - `Legendary` (`P019`, `P020`, `P022`, base `8,000–10,000`, `×3.80`): **38,000 – 47,500 เหรียญ**
  - `Special` (`P021`, เดิมตกหล่นไม่มีใน `PigPrices` ทำให้ได้แค่ `5,520` ต่ำกว่า Epic!): **เพิ่ม `P021 = 18,000` (`×4.60`) → 103,500 เหรียญ** (สูงกว่า Legendary อย่างเหมาะสม)
  - `Limited` (`P023`, `P025`, `P030`): **บล็อกไม่ให้นำไปแปรรูปแล้ว** ทั้งฝั่ง List และฝั่ง Process (`LimitedNotAllowed`)

## 3. ระบบจำกัดคลังเก็บหมู (เริ่มต้น 5 ตัว → ขยายได้ถึง 30 ตัวด้วยเหรียญปกติ)
- **`ReplicatedStorage.Shared.Config.PigEconomyConfig` (`StorageUpgrades`):**
  - Lv.1: `5` ตัว (`0` เหรียญ)
  - Lv.2: `10` ตัว (`2,500` เหรียญ)
  - Lv.3: `15` ตัว (`10,000` เหรียญ)
  - Lv.4: `20` ตัว (`35,000` เหรียญ)
  - Lv.5: `25` ตัว (`100,000` เหรียญ)
  - Lv.6: `30` ตัว (`250,000` เหรียญ)
- **`ServerScriptService.Data.PigDataStore`:** บันทึก `economy.StorageLevel` (`1..6`, default `1`) และ sync `player:SetAttribute("StorageCapacity", cap)`
- **`ServerScriptService.Services.PigService`:**
  - `StorePig`: ตรวจสอบจำนวนหมูในคลังไม่ให้เกิน `StorageCapacity` (คืน `"StorageFull"` เมื่อเต็ม)
  - `PigStorageAction`: `"List"` ส่งข้อมูล `StorageCapacity`, `NextStorageCost`, `NextStorageCapacity`, `MaxStorageCapacity` และเพิ่ม action `"ExpandStorage"` ตัดเหรียญผ่าน `EconomyService.RemoveCoins`
- **`StarterPlayer.StarterPlayerScripts.UI.GameHUD`:** แสดงจำนวน `คลังเก็บหมู (X/Y)` บนแท็บและกล่องสรุป พร้อมปุ่ม **ขยายคลัง (+5 ช่อง • ราคา)** ในแท็บคลังเก็บหมู
- **`ReplicatedStorage.Shared.Config.Localization`:** เพิ่ม key `StorageFull` และ `LimitedNotAllowed` (TH/EN)

## 4. แก้ไขบั๊กคลังเก็บหมู & ปรับปรุง HUD/Settings (Version 574)
- **`ServerScriptService.Services.PigService`:** แก้ `Config.StorageUpgrades` → `Market.StorageUpgrades` ใน `getStorageTierInfo` (บรรทัด 368) และ `ExpandStorage` (บรรทัด 982) แก้อาการ `attempt to get length of a nil value`
- **`StarterPlayer.StarterPlayerScripts.UI.RewardsAndAdminUI`:** นำปุ่มไอคอน `กรอกโค้ด` ออกจากแถบ HUD ด้านซ้าย เลื่อน `จดหมาย` มาที่ตำแหน่ง `x=0` และผูก `HudLeftCollapsed` ให้เลื่อนซ่อนตามแถบหลัก
- **`StarterPlayer.StarterPlayerScripts.UI.GameHUD`:** เพิ่มส่วน **กรอกโค้ดรับของรางวัล (Redeem Code)** ไว้ล่างสุดของหน้าต่างตั้งค่า (`openSettings()`) เรียก `Remotes.RewardsAction:InvokeServer("RedeemCode", ...)`
- **`StarterPlayer.StarterPlayerScripts.UI.NewSystemsUI`:** นำปุ่ม `ออร์เดอร์` (`OrdersTile`) ออกจาก HUD (ผู้เล่นกดดูจากบอร์ดในพลาซ่าผ่าน `NPCOrderBoardPrompt` แทน), ย้ายปุ่ม `ล็อกอิน` (`LoginTile`) ไปอยู่ข้าง `จดหมาย` (`x=88`), ผูก `UIScale` และ `Position` กับ `LeftIconMenu` ตรงกับ `CodesAndMailRow`, เพิ่ม `UIGradient` + `Sheen` และปรับฟอนต์ `ล็อกอิน` ให้ใช้ `TextScaled = true` + `UITextSizeConstraint` (`13..22` ในภาษาไทย, `12..18` ในภาษาอังกฤษ) + ขอบขาว `Thickness = 2.6` ตรงกับปุ่ม `จดหมาย` และไอคอนอื่น ๆ 100% (ตรวจสอบผ่าน Playtest + `screen_capture`)

## 5. ปรับโฉมหน้า `PIGGY DETAILS` ในสมุดหมู (Version 578)
- **Asset ใหม่:** [showcase_glass_front_overlay.png](../assets/ui/showcase_glass_front_overlay.png) (`rbxassetid://120413881543015`) — เลเยอร์กระจกด้านหน้า + แสงสะท้อนทแยงแบบโปร่งใสตรงพิกัดตู้กระจกสีฟ้าเดิมใน `t_ui_piggy_collection.png`
- **`StarterPlayer.StarterPlayerScripts.UI.GameHUD` (`openPigdex` / Section 6):**
  - คงพื้นหลังตู้กระจกสีฟ้าเดิมไว้ และจัดวาง `ViewportFrame` ให้อยู่ด้านในตู้กระจกเหนือฐาน (`Position = (0.16, 0.27)`, `Size = (0.68, 0.50)`, `FillFactor = 1.38`) พร้อมวาง `GlassFrontOverlay` (`ZIndex = 27`) ทับด้านหน้าให้หมูดูอยู่ **ข้างในตู้กระจกจริง** + ประกายดาวสำหรับระดับสูง/โหมดดูออร่า
  - ป้าย Rarity (`RarityPill`) แบบไล่สีตามระดับความแรร์ + ขอบทอง/สีประจำระดับ + ไฮไลต์เงา + ดาว `★` และขอบตัวอักษร
  - ชื่อหมู + เลข `No. XXX` จัดชิดซ้าย และการ์ดรายละเอียดครีม (`DetailCard`) แสดงข้อมูลจริงแบบ `RichText` ครบทั้ง `ที่มี/พลัง/Gen`, `ระดับ`, `มูลค่าพื้นฐาน` (`EconomyConfig.PigPrices`), `จุดเด่น` (รวมเวลาโต & ตัวคูณโรงงาน / ความสามารถพิเศษเฉพาะตัว), `เอฟเฟกต์พิเศษ`, และ `วิธีหา`
  - ปุ่มล่าง 3 ปุ่ม (`สูตรลับหมู` เขียว, `ดูออร่า FX` ฟ้า/ทอง, `ถูกใจ` ครีม/ชมพู) ปรับเป็นปุ่ม 3 มิติเงางามพร้อมไอคอนตรงตามดีไซน์ใหม่

## 6. แก้ปัญหาโมเดลหมูโดนตัดขอบใน `ViewportFrame` ทุกสายพันธุ์ (Version 580)
- **สาเหตุ:** เดิม `PigPortrait3D.Mount` คำนวณระยะกล้องด้วย `maxDim * fillFactor * aspectBoost` โดยไม่คำนึงถึงค่า `FieldOfView`, `Pitch` และมุมลึกของ Bounding Box ด้านหน้า ร่วมกับกรอบ `ViewportFrame` ของ `GlassShowcase` ที่เล็กเกินไป (`0.68 × 0.50`, `FillFactor = 1.38`) ทำให้เท้า หัว ยอดต้นไม้/มงกุฎ/หนวด/ปีกของหมูถูกตัดที่ขอบกรอบ
- **`ReplicatedStorage.Shared.Modules.PigPortrait3D`:**
  - เพิ่ม `computeExactFitDistance` คำนวณระยะกล้องพอดีเฟรมจากมุม AABB ทั้ง 8 มุม ตลอด 16 มุมหมุนรอบแกน (`SpinSafe = true`) โดยอิง `FOV`, `Pitch`, `targetY`, และสัดส่วน `AbsoluteSize` จริง
  - รองรับ `Occupancy`, `SpinSafe`, `RotateSpeed` (`RunService.RenderStepped`), และคืนค่า `math.max(safeDist, legacyDist)` พร้อม `viewport.Destroying` cleanup — ช่วยป้องกันการตัดขอบทุกจุดที่เรียก `PigPortrait3D` ทั้งเกม (รวมทั้งการ์ดร้านค้า/กระเป๋า/สมุดหมู)
- **`StarterPlayer.StarterPlayerScripts.UI.GameHUD` (`openPigdex`):**
  - ขยาย `GlassShowcase` `ViewportFrame` เป็น `Position = (0.08, 0.14)`, `Size = (0.84, 0.67)` (ยังคงอยู่ด้านหลัง `GlassFrontOverlay` `ZIndex = 27`) ใช้ `Occupancy = 0.86`, `SpinSafe = true` ให้หมูทุกสายพันธุ์ยืนเต็มตัวเหนือแท่นภายในตู้กระจก
  - ปรับ `artBox` ของการ์ดสมุดหมูฝั่งซ้ายเป็น `Position = (0.5, 0.195)`, `Size = (0.84, 0.51)`
- **ผลตรวจ Playtest QA (`portrait-qa`):** ผ่านทั้ง `P001` และ `P012` (`HoneybeePig` ที่มียอดหนวดและปีก) แสดงเต็มตัวไม่โดนตัดขอบ และ Console ฝั่ง Client/Server ไม่มี Lua Error

## 7. ปรับขนาด `P021` (`CelestialStarPrincessPig`) ใน UI Portrait ให้เท่าหมูตัวอื่น (Version 584)
- **สาเหตุ:** ตัวหมู `P021_Body/Collar/Cuffs/Glow/Tiara` มีขนาดจริง ~`2.34 × 3.43 × 3.96` (เท่ากับ `P002..P020`) แต่ชิ้นส่วนออร่าวงแหวนภายนอก (`P021_AuraGold/Halo/Lav/Glass/Ground`, กว้างถึง `7.37` studs) ขยาย Bounding Box จนกล้องถอยออกไป ~`20.6` ทำให้ตัวหมูดูเล็กกว่าตัวอื่นมาก
- **`ReplicatedStorage.Shared.Modules.PigPortrait3D` (`cloneVisualPig`):**
  - แยกชิ้นส่วนออร่าภายนอกออกจาก `coreParts` (คง `P021_Glow` ไว้ใน `coreParts`) และคำนวณศูนย์กลาง/ขนาดตัวจาก `coreParts`
  - ย่อกลุ่ม `PortraitOrbitalAura` (`Model:ScaleTo` ≈ `0.537`) และ `PortraitGroundAura` (`≈ 0.566` รอบจุดกึ่งกลางเท้า) พร้อมโคลนและแยก `Aura_*` `Bone` เพื่อไม่ให้ MeshPart ที่มี Bone บิดเบี้ยว ส่งผลให้ระยะกล้อง `P021` ลดลงเหลือ `11.55` (ใกล้เคียง `P012 = 10.73`, `P020 = 10.91`) และตัวหมูโตเท่าตัวอื่นทั้งในการ์ดและใน `GlassShowcase`
- **ผลตรวจ Playtest QA (`p021-qa`):** ผ่านทั้งด้าน Skinning, ขนาดตัวหมูเท่าตัวอื่น, วงแหวนออร่าโอบพอดีในตู้กระจกไม่ล้นขอบ และไม่มี Lua Error

## 8. แก้วงแหวนออร่า `P021` ไม่ให้มุดเข้าตัวหมู (Version 589)
- **สาเหตุ:** การย่อ `PortraitOrbitalAura` ลงเหลือ `kOrb = 0.537` ทำให้รัศมีของ `AuraGlass` (`1.49`) และ `AuraLav` (`1.83`) เล็กกว่าจมูกและลำตัวหมู (`2.16..2.30`) จนวงแหวนตัดผ่านหน้าและตัวหมู
- **`ReplicatedStorage.Shared.Modules.PigPortrait3D`:**
  - ปรับ `targetOrbMax = bodyMax * 1.60` และคำนวณ `minClearScale = (bodyDiagXZ * 1.04) / minOrbHoriz` (clamp `[0.84, 1.0]`, ได้ `kOrb = 0.859`) ทำให้วงแหวนทุกวงอยู่ห่างนอกจมูก/แก้ม/ลำตัว/มงกุฎ (`>= +0.41` studs ขึ้นไป) ไม่มีจุดมุดลำตัวเลย ส่วน `AuraGround` คง `kGround = 0.566` ใต้เท้า
  - เพิ่ม Attribute `PortraitHasOuterAura`, `PortraitCoreSpanXZ`, `PortraitCoreBottomY` เพื่อให้ฐาน `ShowPedestal = true` (`pedRadius = 2.61`) มีขนาดปกติเท่าตัวอื่น และใช้ `roundedBounds` สำหรับโมเดลออร่าใน `computeExactFitDistance` (`d = 13.37` บนฐาน / `14.23` ในตู้กระจก)
- **ผลตรวจ Playtest QA (`p021-aura-qa`):** ตรวจสอบทั้งคณิตศาสตร์ระยะห่างและภาพ Playtest จริงแล้ว วงแหวนโอบรอบตัวหมูด้านนอกสวยงาม ไม่มุดตัวหมู และไม่มี Lua Error

## 9. เปลี่ยนรูปพื้นหลัง & โลโก้หน้า Loading Screen (Version 603)
- **Assets ใหม่ (แปลงเป็น PNG และทำความสะอาดขอบโปร่งใส):**
  - พื้นหลัง: [loading_bg_christmas_v2.png](../assets/ui/loading/loading_bg_christmas_v2.png) → `rbxassetid://121079830963804` (`1024×576`)
  - โลโก้: [logo_christmas_v2.png](../assets/ui/loading/logo_christmas_v2.png) → `rbxassetid://130620569684857` (`904×838`, ลบจุดฝุ่นโปร่งใสที่ขอบออกทั้งหมดแล้ว)
- **`ReplicatedFirst.LoadingScreen`:** อัปเดต `HERO_ART_ID` และ `LOGO_ART_ID` พร้อมปรับ `logoImg.Rotation = 0` ให้โลโก้ "Raise a PIGGY! CHRISTMAS EVENT" ตั้งตรงสวยงาม

## 10. ปรับโฉม UI ส่งของขวัญให้เพื่อน (`GiftShopUI`) ด้วย Custom GUI & Icons (Version 604)
- **Assets ใหม่ (PNG โปร่งใส 8 ชิ้นใน `assets/ui/`):**
  - พื้นหลังหน้าต่างหลัก: [gift_friend_bg.png](../assets/ui/gift_friend_bg.png) → `rbxassetid://97821083359670` (`1024×669`, aspect `1.530643`)
  - ไอคอน VIP Pass: [gift_icon_vip_pass.png](../assets/ui/gift_icon_vip_pass.png) → `rbxassetid://75558664476012` (`144×144`)
  - ไอคอน โพชั่นเร่งโต Lv.4 x1: [gift_icon_growth_x1.png](../assets/ui/gift_icon_growth_x1.png) → `rbxassetid://136646937437578` (`148×148`)
  - ไอคอน โพชั่นเร่งโต Lv.4 (แพ็ค 3 ขวด): [gift_icon_growth_x3.png](../assets/ui/gift_icon_growth_x3.png) → `rbxassetid://115933964472598` (`158×158`)
  - ไอคอน โพชั่นเร่งโต Lv.4 (แพ็ค 5 ขวด): [gift_icon_growth_x5.png](../assets/ui/gift_icon_growth_x5.png) → `rbxassetid://124973266195733` (`170×170`)
  - ไอคอน Robux สีเขียว: [gift_icon_robux.png](../assets/ui/gift_icon_robux.png) → `rbxassetid://132301715525457` (`110×110`)
  - ไอคอน Avatar สำรอง (User Placeholder): [gift_icon_user_placeholder.png](../assets/ui/gift_icon_user_placeholder.png) → `rbxassetid://110530300305388` (`96×96`)
  - ไอคอนหมูส่องกล้อง (Searching Piggy): [gift_icon_searching_piggy.png](../assets/ui/gift_icon_searching_piggy.png) → `rbxassetid://137713074249049` (`126×126`)
- **`StarterPlayer.StarterPlayerScripts.UI.GiftShopUI`** ([GiftShopUI.client.lua](../src/Client/UI/GiftShopUI.client.lua)):
  - เปลี่ยน `Panel` เป็น `ImageLabel` ใช้พื้นหลัง `gift_friend_bg.png` (`ScaleType.Stretch` + `UIAspectRatioConstraint 1024/669` + responsive `UIScale`) พร้อม `Backdrop` โปร่งใส (`BackgroundTransparency = 1`, คงฟังก์ชันคลิกนอกกรอบเพื่อปิด)
  - จัดวางคอนโทรลทั้งหมดตามพิกัด normalized rect ของพื้นหลัง (`closeBtn`, `giftList`, `searchBox`, `searchBtn`, `playerList`, `summary`, `buyBtn` พร้อม padding เว้นไอคอนของขวัญด้านซ้ายของปุ่มซื้อ) ไม่มีข้อความซ้อนทับ
  - การ์ดของขวัญฝั่งซ้ายใช้สีครีมอบอุ่น (`#FFFDF5`) และสถานะเลือกไล่สีทอง (`#FFF7CE` → `#F5C860`) แสดงไอคอนเต็มไม่โดนตัดคู่กับไอคอน Robux สีเขียว + ราคา (`#1E8E4A`) และเลือกของขวัญชิ้นแรก (`VIPPass`) อัตโนมัติเมื่อเปิดแบบไม่ระบุรายการ
  - กล่องรายชื่อผู้รับฝั่งขวาแสดงหมูส่องกล้อง (`SearchingPiggy`) เหนือข้อความเมื่อไม่มีผู้เล่นอื่นในเซิร์ฟ และใช้ `UserPlaceholder` เป็นรูปสำรองในแถวผู้เล่น
  - คง logic เดิมของ Remotes, `MarketplaceService`, `L10n`, และ `OpenGiftUI` ครบ 100%
- **ผลตรวจ Playtest QA (`gift-ui-qa`):** ตรวจสอบภาพ Playtest จริงและ Console แล้ว — พื้นหลังโปร่งใสไร้ขอบขาว, ไม่มีข้อความซ้อน, ไอคอนของขวัญ/Robux/หมูส่องกล้องแสดงครบไม่โดนตัด, ปุ่มค้นหาและปุ่มซื้อจัดตำแหน่งตรงเป๊ะ และมี **0 Lua errors**
