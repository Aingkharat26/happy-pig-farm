# กล่องเปลี่ยนชื่อหมู อ่านไม่ออก: แก้แล้ว (2026-12-14)

## ปัญหา
- ช่องพิมพ์ชื่อ (`RenameDialog.Input`) มีพื้นสีกรมท่าเข้ม `C(38,48,78)` แต่ตัวอักษรเป็น `THEME.TextMain` ซึ่งเป็นสีน้ำตาลเข้ม ตัวอักษรเข้มอยู่บนพื้นเข้ม ชื่อที่พิมพ์และ placeholder จึงแทบมองไม่เห็น
- บนมือถือ Journal ถูกย่อด้วย UIScale ประมาณ 0.52 ทำให้กล่องเหลือ 191x87 px และตัวอักษรสูงแค่ประมาณ 9 px

## ตำแหน่ง
- โค้ดอยู่ที่ `StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController` (ModuleScript)
  - สคริปต์นี้ยังไม่มีใน repo จึงบันทึก patch ไว้ที่นี่
  - ขนาดหลังแก้ 116278 bytes, djb2 = `0d13523b`
- UI อยู่ที่ `StarterGui.PigInformation.Journal.Pages.RenameDialog`

## Patch
ฟังก์ชันที่จัดสไตล์ dialog เดิมมีบรรทัดเหล่านี้:
```lua
dialog.Input.BackgroundColor3 = C(38, 48, 78)
dialog.Input.TextColor3 = THEME.TextMain
dialog.Input.PlaceholderColor3 = THEME.TextMuted
dialog.Input.Font = Enum.Font.GothamBold
dialog.Input.TextSize = 18
dialog.Input.ZIndex = 21
setStroke(dialog.Input, "InputBorder", THEME.PanelBorder, 1.8, Enum.ApplyStrokeMode.Border)
dialog.Error.TextColor3 = C(255, 136, 136)
dialog.Error.TextSize = 14
dialog.Error.ZIndex = 21
```
แทนที่ด้วยโค้ดนี้:
```lua
-- [PigRename 2026-12-14] the name box used a dark navy fill (38,48,78) with dark-brown text, so the
-- typed name was unreadable. Now: white-cream box, dark-brown text, clearly lighter placeholder.
dialog.Input.BackgroundColor3 = C(255, 255, 250)
dialog.Input.BackgroundTransparency = 0
dialog.Input.TextColor3 = C(62, 34, 14)
dialog.Input.TextTransparency = 0
dialog.Input.TextStrokeTransparency = 1
dialog.Input.PlaceholderColor3 = C(168, 134, 100)
dialog.Input.ClearTextOnFocus = false
dialog.Input.Font = Enum.Font.GothamBold
dialog.Input.TextSize = 20
dialog.Input.ZIndex = 21
setStroke(dialog.Input, "InputBorder", C(176, 120, 64), 2.2, Enum.ApplyStrokeMode.Border)
dialog.Error.TextColor3 = C(196, 50, 40)
dialog.Error.Font = Enum.Font.GothamBold
dialog.Error.TextSize = 15
dialog.Error.ZIndex = 21

-- [PigRename 2026-12-14] the journal is scaled down on phones (~0.52), which made this dialog
-- ~190px wide with 9px text. Counter-scale it back towards its design size, inside the page area.
local renameScale = Instance.new("UIScale")
renameScale.Name = "ReadableScale"
renameScale.Parent = dialog
local function fitRenameDialog()
	local pagesFrame = dialog.Parent :: GuiObject
	local journalScale = 1
	local j = pagesFrame and pagesFrame.Parent
	local js = j and j:FindFirstChildOfClass("UIScale")
	if js then journalScale = math.max(js.Scale, 0.1) end
	local k0 = renameScale.Scale
	local baseW = dialog.AbsoluteSize.X / k0
	local baseH = dialog.AbsoluteSize.Y / k0
	if baseW < 1 or baseH < 1 then return end
	local k = 1 / journalScale
	k = math.min(k, pagesFrame.AbsoluteSize.X * 0.92 / baseW, pagesFrame.AbsoluteSize.Y * 0.9 / baseH)
	renameScale.Scale = math.clamp(k, 1, 2.2)
end
dialog:GetPropertyChangedSignal("Visible"):Connect(function()
	if dialog.Visible then task.defer(fitRenameDialog) end
end)
local renamePages = dialog.Parent :: GuiObject
renamePages:GetPropertyChangedSignal("AbsoluteSize"):Connect(function()
	if dialog.Visible then fitRenameDialog() end
end)
```

## ผลทดสอบ (Play)
| | ก่อน | หลัง |
|---|---|---|
| PC | ช่องสีกรมท่า ตัวหนังสือเข้ม อ่านไม่ออก | ช่องสีครีม ตัวหนังสือน้ำตาลเข้ม, k=1.15, dialog 366x166 |
| iPhone 14 | dialog 191x87, ตัวหนังสือสูง 9 px | k=1.91, dialog 366x166 (อยู่ใน Pages 448x308), input 336x41, ตัวหนังสือสูง 20 px |

- ขณะเปิด dialog, HudLayoutGuard ซ่อน HUD เพราะ `PigInformation` อยู่ในรายการ `PANEL_GUIS`
- ใน Output ไม่มี error ใหม่ มีแค่คำเตือน TexturePack และ ContentId ที่มีอยู่ก่อนแล้ว
- ภาพหน้าจออยู่ที่ `assets/ui/pig_rename_2026-12-14/`

## สำรอง / ย้อนกลับ
- สำเนาเดิมอยู่ที่ `ServerStorage.Backups.PigRename_2026-12-14` มี `PigInspectController` และ `PigInformation`
- วิธีย้อนกลับ: เอา Source ของสำเนาไปใส่แทนสคริปต์ปัจจุบัน
