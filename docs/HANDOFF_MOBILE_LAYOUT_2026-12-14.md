# Hand-off: จัด UI ฝั่งมือถือ — ไอคอนไม่ซ้อน GUI (2026-12-14)

Studio TeamCreate **v620** (save แล้ว, ยังไม่ publish). Owner สั่ง: "แก้ Icon ไปซ้อน GUI แก้และจัดระบบฝั่ง โทรสับให้ด้วยให้ไม่รก"

## ไอคอน/GUI ที่ซ้อนกัน (ก่อนแก้)
วัดจาก AbsolutePosition จริงใน Play + Device Simulator (iPhone 14 844x390 → viewport 749x388, top bar 58px)

| # | อะไรซ้อนอะไร | เกิดที่ |
|---|---|---|
| 1 | การ์ดเวลาอีเว้นท์ซานต้า (`ChristmasEventUI.TimerCard`) ทับป้ายสอนเล่น Farmer Ben (`FarmerBenTutorial.TutorialBanner`) | ทุกจอ (desktop ด้วย) |
| 2 | ป้ายสอนเล่นกว้าง 600px ทับปุ่มเมนูซ้าย (`LeftIconMenu`) และแถบเหรียญ/ลูกกวาด/เลเวล (`RightResourceBars`) | มือถือ |
| 3 | แถวปุ่มขวาล่าง (อันดับ/กระเป๋า/น้องหมู/เพื่อน) อยู่ใต้ปุ่มกระโดด (Jump) ของ Roblox | มือถือ + แท็บเล็ต |
| 4 | ปุ่มตั้งค่า ⚙ ซ้ายล่าง และแถวจดหมาย/ล็อกอิน อยู่ในจอยสติ๊ก (Thumbstick) | มือถือ + 1334x750 |
| 5 | การ์ดเวลาซานต้า DisplayOrder 50 วาด **ทับหน้าต่าง** ทุกอัน (ร้าน Robux, ผจญภัย, ฯลฯ) | ทุกจอ |
| 6 | เปิดร้านค้า (Robux shop, PigMarket, Candy Cane, Gift, ถาดอาหาร, จดหมาย, ฯลฯ) แล้วปุ่มเมนูซ้าย/แถบเหรียญ/ปุ่มขวาล่าง ยังโผล่ **ทับหน้าต่าง** (มีแค่ Modal กลางที่ซ่อน HUD) | ทุกจอ เห็นชัดบนมือถือ |
| 7 | หน้าต่างล้นจอ/ไปอยู่ใต้ปุ่ม Roblox มุมซ้ายบน: ถาดอาหาร (FarmCareStation) สูงเกินจอ, Gift Shop/Candy Cane Shop/Admin Console ทับแถบ top bar, MailModal MinSize 360 > จอ 330, AdminModal 440, บทสนทนา NPC สูง 342 | มือถือ |
| 8 | แถบเยี่ยมฟาร์ม (`VisitBar`) กว้าง 94% ทับแถวปุ่มขวาล่าง | มือถือ |

## สิ่งที่เปลี่ยน
| สคริปต์ (Studio) | ไฟล์ใน repo | เปลี่ยนอะไร |
|---|---|---|
| `StarterPlayerScripts.UI.GameHUD` | `src/Client/UI/GameHUD.client.lua` | เพิ่ม `getTouchZones()` อ่านตำแหน่ง JumpButton/ThumbstickStart จริง (มี fallback). บนจอสัมผัส: ปุ่มตั้งค่าย้ายขึ้นไปอยู่ในแถบ top bar ข้างปุ่ม Roblox (`GuiService.TopbarInset`); แถวปุ่มขวาล่างเลื่อนไปอยู่ **ซ้ายของปุ่มกระโดด**; เมนูซ้ายย่อ (UIScale) ให้จบเหนือจอยสติ๊ก; แท็บเล็ตยกเมนูซ้ายขึ้น; re-layout เมื่อ viewport/TopbarInset/TouchEnabled/ปุ่มกระโดดเปลี่ยน. Desktop เหมือนเดิมทุกพิกเซล |
| `StarterPlayerScripts.ChristmasEventClient` | `src/Client/Events/ChristmasEventClient.client.luau` (ทั้งไฟล์, hash ตรงกับ Studio) | DisplayOrder 50 → 21 (ใต้ HUD/หน้าต่าง); UIScale ย่อการ์ดบนมือถือ (≤34% ความกว้างจอ); WarningBanner อยู่ใต้การ์ดที่ย่อแล้ว |
| **ใหม่** `StarterPlayerScripts.UI.HudLayoutGuard` (LocalScript) | `src/Client/UI/HudLayoutGuard.client.lua` (hash ตรง) | (1) วางป้ายสอนเล่นใต้การ์ดเวลา และอยู่ระหว่างเมนูซ้ายกับแถบเหรียญ (ย่อ 0.8 บนมือถือ) (2) **เปิดหน้าต่างใดก็ตาม → ซ่อนไอคอน HUD ทั้งหมด + การ์ดเวลา + ป้ายสอน แล้วคืนเมื่อปิดหน้าต่างสุดท้าย** (3) VisitBar ย่อ/วางระหว่างจอยสติ๊กกับปุ่มขวาล่าง |
| `StarterPlayerScripts.UI.PigCareHUD` | `src/Client/UI/PigCareHUD.client.lua` | ถาดอาหาร 10 ช่อง fit กับพื้นที่ใต้ top bar (`screen.AbsoluteSize`), ขั้นต่ำ 0.4, จัดกลาง 0.5 |
| `StarterPlayerScripts.UI.GiftShopUI` | `src/Client/UI/GiftShopUI.client.lua` (hash ตรง) | IgnoreGuiInset=false + fit ใต้ top bar |
| `StarterPlayerScripts.UI.AdminConsoleUI` | `src/Client/UI/AdminConsoleUI.client.lua` | fit ด้วย (vp.Y − inset) และเลื่อนลงครึ่ง inset |
| `StarterPlayerScripts.UI.CandyCaneShopUI` | *(ไม่มีใน repo — ดู patch ด้านล่าง)* | IgnoreGuiInset=false, ScreenInsets=CoreUISafeInsets |
| `StarterPlayerScripts.UI.RewardsAndAdminUI` | *(ไม่มีใน repo — patch)* | MailModal MinSize 340x360 → 320x240; AdminModal MinSize 380x440 → 360x260 |
| `StarterPlayerScripts.Controllers.NPCInteractionController` | *(ไม่มีใน repo — patch)* | การ์ดบทสนทนา (VillageDialogue) มี UIScale `FitScale` = clamp((0.94·H−8)/342, 0.5, 1) |

หมายเหตุ repo: `GameHUD.client.lua` ใน repo **เก่ากว่า Studio อยู่แล้วก่อนงานนี้** (338 KB vs 404 KB) — ผมแก้เฉพาะบล็อก applyHUDLayout ซึ่งเหมือนกันทั้งสองฝั่ง; AdminConsoleUI/PigCareHUD ใน repo ต่างจาก Studio อยู่ 1–14 bytes เดิม (ไม่เกี่ยวกับงานนี้)

### Patch สำหรับสคริปต์ที่ยังไม่มีใน repo
```lua
-- CandyCaneShopUI (บรรทัด ~68)
gui.IgnoreGuiInset = false
gui.ScreenInsets = Enum.ScreenInsets.CoreUISafeInsets

-- RewardsAndAdminUI (บรรทัด ~578 และ ~951)
mMax.MinSize = Vector2.new(320, 240); mMax.MaxSize = Vector2.new(740, 560); mMax.Parent = mailModal
aMax.MinSize = Vector2.new(360, 260)

-- NPCInteractionController.Start() หลัง limit.Parent=panel
local fit=Instance.new("UIScale"); fit.Name="FitScale"; fit.Parent=panel
local function refit()
    local h=screen.AbsoluteSize.Y
    if h<40 then local cam=workspace.CurrentCamera if not cam then return end
        h=cam.ViewportSize.Y-game:GetService("GuiService"):GetGuiInset().Y end
    fit.Scale=math.clamp((0.94*h-8)/342,0.5,1)
end
screen:GetPropertyChangedSignal("AbsoluteSize"):Connect(refit)
screen:GetPropertyChangedSignal("Enabled"):Connect(refit)
refit()
```

## ตำแหน่งในเกม
- HUD หลัก `PlayerGui.HappyPigGameHUD` (เมนูซ้าย, แถบเหรียญขวาบน, ปุ่มขวาล่าง, ⚙)
- การ์ดเวลาซานต้า `PlayerGui.ChristmasEventUI.TimerCard` (บนกลาง)
- ป้ายสอนเล่น `PlayerGui.FarmerBenTutorial.TutorialBanner`
- หน้าต่าง: Robux shop, PigMarket, ถาดอาหาร FarmCareStation, Gift shop, Candy Cane shop, Mail/Rewards/Admin modal, PiggyCollection, NewSystems window, PigInformation, VillageDialogue

## asset ID
ไม่มี asset ใหม่ (ใช้ภาพเดิม `rbxassetid://70854152402978`, `77446970502865` ของการ์ดซานต้า)

## สิ่งที่สำรองไว้
`ServerStorage.Backups.MobileLayout_2026-12-14` — สำเนาทุกอย่างใน StarterPlayerScripts (UI/, Controllers/, ChristmasEventClient ฯลฯ, ปิด Disabled ไว้) + StarterGui

## สิ่งที่ทดสอบแล้ว (Studio Play + Device Simulator)
ตรวจอัตโนมัติ: สี่เหลี่ยมของ HUD ทุกชิ้น + JumpButton + ThumbstickStart ห้ามทับกัน/ห้ามล้นจอ และเปิดหน้าต่าง 12 อันทีละอันต้องอยู่ในพื้นที่ใต้ top bar

| จอ | viewport | HUD ซ้อน | หน้าต่างล้น |
|---|---|---|---|
| iPhone 7 (667x375) | 666x374 | 0 | 0 |
| iPhone 14 (844x390) | 749x388 | 0 | 0 |
| Galaxy A06 (800x360) | 705x338 | 0 | 0 |
| iPad 6 (1024x768) | 1023x768 | 0 | 0 |
| 1334x750 (custom) | 1333x729 | 0 (ก่อนแก้รอบ 2 แถวจดหมายชนจอยสติ๊ก → แก้แล้ว) | 0 |
| Desktop (ไม่สัมผัส) | 1621x653 | 0 — layout เหมือนเดิม | 0 |

- เปิดหน้าต่าง → เมนูซ้าย/แถบเหรียญ/ปุ่มขวาล่าง/⚙/การ์ดเวลา/ป้ายสอน ซ่อน, ปิด → กลับมาครบ (ทดสอบ Robux shop, Adventure modal, Candy shop)
- VisitBar (บังคับแสดง) บน iPhone 14 อยู่ x 110–399 ไม่ชนจอยสติ๊ก (≤103) และปุ่มขวาล่าง (≥408)
- Output: ไม่มี error ใหม่ (มีแค่ TexturePack upload warning เดิมของ Studio)
- ภาพก่อน/หลัง: `assets/ui/mobile_layout_2026-12-14/` (before_01..04, after_01..09)

## สิ่งที่ยังค้าง
- ยังไม่ publish (owner ทำเอง)
- ถาดอาหาร (FarmCareStation.Trough) ตรวจขนาดแล้วพอดีจอ แต่การซ่อน HUD ตอนเปิดถาดทดสอบผ่านโค้ด (เปิดจริงต้องเดินไปที่ถาด) — ควรลองเดินไปเปิดบนมือถือจริงอีกที
- บนมือถือหน้าต่างใหญ่ถูกย่อ (เช่น ถาดอาหาร ~0.58) ตัวหนังสือเล็กลง ถ้าอยากใหญ่กว่านี้ต้องออกแบบ layout มือถือแยก (เลื่อนแนวตั้ง)
- Toast/แจ้งเตือนชั่วคราวกลางบน (GiftToast, MailToast, PigBirthNotice) ยังอาจขึ้นทับการ์ดเวลาชั่วคราวไม่กี่วินาที — ไม่ได้แก้
- สคริปต์ CandyCaneShopUI / RewardsAndAdminUI / NPCInteractionController / TutorialController ยังไม่มีไฟล์เต็มใน repo

## วิธีทำต่อ / ย้อนกลับ
- ย้อนทั้งหมด: ลบ `UI.HudLayoutGuard` แล้ว copy สคริปต์จาก `ServerStorage.Backups.MobileLayout_2026-12-14.StarterPlayerScripts` กลับ (เปิด Disabled=false)
- จะเพิ่มหน้าต่างใหม่ให้ซ่อน HUD อัตโนมัติ: เพิ่ม path ใน `PANELS` (Frame) หรือชื่อ ScreenGui ใน `PANEL_GUIS` ของ HudLayoutGuard
- จะเพิ่มไอคอน HUD ใหม่ที่ต้องซ่อนตอนเปิดหน้าต่าง: เพิ่มใน `CHROME`
- ทดสอบมือถือ: ตั้ง device ก่อน Play หรือสลับใน Client ด้วย `StudioDeviceSimulatorService:SetDeviceAsync("iphone_14")`
