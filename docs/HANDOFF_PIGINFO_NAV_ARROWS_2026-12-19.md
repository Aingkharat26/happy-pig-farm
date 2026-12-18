# Hand-off: ปุ่ม < / > หน้าข้อมูลหมู เปลี่ยนเป็นรูปที่เจนใหม่ (2026-12-19) `[PigInfoNavArrows 2026-12-19]`

ต่อจาก `docs/HANDOFF_PIGINFO_RAPID_NAV_2026-12-19.md` (แก้กดรัวๆ)

## สถานะ
- Place: `Raise a Piggy! [BETA]` (placeId 117448148254928)
- Studio: บันทึก TeamCreate **v864** (ยังไม่ publish)
- Branch: `DrNeet-DEV`

## สิ่งที่เปลี่ยน
- เจนรูปปุ่มใหม่ 2 รูป สไตล์สติกเกอร์ Cozy Valley เดียวกับไอคอนอื่น: ปุ่มกลมสีส้มเงา ขอบครีม เส้นขอบน้ำตาลเข้ม แถบล่างสีเข้มให้ดูนูน ลูกศรครีมหนาๆ + จมูกหมูสีชมพูที่หางลูกศร (ไม่มี emoji/ตัวอักษร `<` `>` แล้ว)
  - generator: `tools/gen_pig_nav_arrow_icons.py` (ใช้ renderer ของ `gen_coop_booth_icons.py`)
  - รูป: `assets/ui/pig_nav_arrows/icon_pig_nav_prev.png`, `icon_pig_nav_next.png`, `contact_sheet.png`, `asset_ids.json`
- `ReplicatedStorage.Shared.Config.GameIcons`: เพิ่ม `PigNavPrev`, `PigNavNext`
- `StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController`: ปุ่ม `PrevPigBtn` / `NextPigBtn` เปลี่ยนจาก TextButton (`styleGlossyButton` + ข้อความ `<` `>`) เป็น `ImageButton` 68x68 พื้นใส ผ่าน `makePigNavButton()`:
  - hover = ไล่สีอ่อน, กด = สีเข้มขึ้น, ใช้ `addBounce` เดิม (เด้งตอนกด)
  - ตำแหน่งขยับออกด้านข้างอีกนิด (`x -10` / `+10`) ให้ไม่บังกรอบ
  - preload รูปแบบไม่ block (`task.spawn` + `pcall`)
  - ชื่อ instance เหมือนเดิม -> ระบบ `.Visible`/`Activated`/การแก้กดรัวๆ เดิมทำงานเหมือนเดิม

## Asset ID
| ชื่อ | Asset |
|---|---|
| PigNavPrev | `rbxassetid://85841453613208` |
| PigNavNext | `rbxassetid://116609129785102` |

## ตำแหน่งในเกม
เปิดข้อมูลหมูตัวไหนก็ได้ (ต้องมีหมู 2 ตัวขึ้นไป) -> ปุ่มกลมซ้าย/ขวาของหน้าต่าง (`PlayerGui.PigInformation.Journal.PrevPigBtn / NextPigBtn`)

## สิ่งที่สำรองไว้
- `ServerStorage.Backups.PigInfoNavArrows_2026-12-19.PigInspectController` (หลังแก้กดรัวๆ ก่อนเปลี่ยนปุ่ม)
- `ServerStorage.Backups.PigInfoNavArrows_2026-12-19.GameIcons`

## สิ่งที่ทดสอบแล้ว (Play Mode)
- ปุ่มเป็น `ImageButton`, รูปโหลดได้ (`IsLoaded = true`), แสดงผลสวยทั้ง 2 ข้าง ภาพ: `docs/screenshots/piginfo_nav_arrows_2026-12-19/piginfo_nav_arrows_ingame.jpg`
- คลิกจริง `>` 7 ครั้งห่าง 40ms จากตัวที่ 1 -> จบที่ตัวที่ 2 (`9c54ed`) ตรงตามคำนวณ viewport มีโมเดล 1 ตัว
- Console: ไม่มี Script Error. ครั้งแรกหลังอัปโหลดมี warning `ContentId ... No asset content representation found` ตอน preload (รูปเพิ่งอัปโหลดยังประมวลผลไม่เสร็จ) รอบทดสอบถัดไปไม่มีแล้ว

- Patch ด้านล่างตรวจแล้ว: apply กับ backup `GameIcons` ได้ผลตรงกับสคริปต์จริงทุกตัวอักษร; `PigInspectController` ต่างกันเฉพาะส่วนที่ session อื่นแก้พร้อมกัน (แท็บข้อมูลทั่วไป เอา emoji ออกจาก rarity) — บล็อกปุ่มของงานนี้อยู่ในสคริปต์จริงครบ 1 ครั้ง และไม่มีปุ่มข้อความ `<` `>` เหลือ

## สิ่งที่ค้าง
- ยังไม่ publish
- มี session อื่นแก้ `PigInspectController` พร้อมกัน (แท็บ General) — save v864 รวมงานนั้นด้วย; ถ้าจะย้อนกลับด้วย backup ระวังทับงานนั้น ให้ใช้ patch ย้อนเฉพาะจุดแทน

## วิธีทำต่อ / ย้อนกลับ
- ปรับดีไซน์: แก้ `tools/gen_pig_nav_arrow_icons.py` -> `python -I tools/gen_pig_nav_arrow_icons.py` -> อัปโหลดใหม่ (upload_image จาก localhost http server) -> แก้ id ใน `GameIcons` + `asset_ids.json`
- ย้อนกลับ: clone 2 สคริปต์ใน `ServerStorage.Backups.PigInfoNavArrows_2026-12-19` กลับที่เดิม
- Patch replay ใน Command Bar (Edit mode) — ตรวจทุกจุดเจอพอดี 1 ครั้งก่อนเขียน ใช้กับสคริปต์ที่มี patch `PigInfoRapidNav` แล้ว:

```lua
-- PigInfoNavArrows 2026-12-19 patch (validate-then-write)
local function count(h, n) local c, i = 0, 1 while true do local a, b = string.find(h, n, i, true) if not a then return c end c += 1 i = b + 1 end end
local jobs = {
	{ game.ReplicatedStorage.Shared.Config.GameIcons, {
		{ [==[    PigLockBadge  = "rbxassetid://128286212687522",
})]==], [==[    PigLockBadge  = "rbxassetid://128286212687522",

    -- [PigInfoNavArrows 2026-12-19] ปุ่มเลื่อนหมู < > หน้าข้อมูลหมู (tools/gen_pig_nav_arrow_icons.py, assets/ui/pig_nav_arrows)
    PigNavPrev    = "rbxassetid://85841453613208",
    PigNavNext    = "rbxassetid://116609129785102",
})]==] },
	} },
	{ game.StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController, {
		{ [==[	local prevPigBtn = Instance.new("TextButton")
	prevPigBtn.Name = "PrevPigBtn"
	prevPigBtn.AnchorPoint = Vector2.new(0.5, 0.5)
	prevPigBtn.Position = UDim2.new(0, -6, 0.5, 16)
	prevPigBtn.Size = UDim2.fromOffset(44, 44)
	prevPigBtn.Text = "<"
	prevPigBtn.ZIndex = 30
	prevPigBtn.Visible = false
	prevPigBtn.Parent = shell
	styleGlossyButton(prevPigBtn, C(236, 134, 44), C(48, 26, 12), 24, 22)

	local nextPigBtn = Instance.new("TextButton")
	nextPigBtn.Name = "NextPigBtn"
	nextPigBtn.AnchorPoint = Vector2.new(0.5, 0.5)
	nextPigBtn.Position = UDim2.new(1, 6, 0.5, 16)
	nextPigBtn.Size = UDim2.fromOffset(44, 44)
	nextPigBtn.Text = ">"
	nextPigBtn.ZIndex = 30
	nextPigBtn.Visible = false
	nextPigBtn.Parent = shell
	styleGlossyButton(nextPigBtn, C(236, 134, 44), C(48, 26, 12), 24, 22)]==], [==[	-- [PigInfoNavArrows 2026-12-19] generated image buttons (GameIcons.PigNavPrev / PigNavNext), no text glyphs
	local function makePigNavButton(name: string, image: string, xScale: number, xOffset: number): ImageButton
		local b = Instance.new("ImageButton")
		b.Name = name
		b.AnchorPoint = Vector2.new(0.5, 0.5)
		b.Position = UDim2.new(xScale, xOffset, 0.5, 16)
		b.Size = UDim2.fromOffset(68, 68)
		b.BackgroundTransparency = 1
		b.BorderSizePixel = 0
		b.Image = image
		b.ScaleType = Enum.ScaleType.Fit
		b.AutoButtonColor = false
		b.ZIndex = 30
		b.Visible = false
		b.Parent = shell
		local normal, hover, pressed = Color3.new(1, 1, 1), C(255, 244, 222), C(222, 206, 190)
		local over = false
		b.MouseEnter:Connect(function() over = true b.ImageColor3 = hover end)
		b.MouseLeave:Connect(function() over = false b.ImageColor3 = normal end)
		b.MouseButton1Down:Connect(function() b.ImageColor3 = pressed end)
		b.MouseButton1Up:Connect(function() b.ImageColor3 = if over then hover else normal end)
		addBounce(b)
		return b
	end

	local prevPigBtn = makePigNavButton("PrevPigBtn", GameIcons.PigNavPrev, 0, -10)
	local nextPigBtn = makePigNavButton("NextPigBtn", GameIcons.PigNavNext, 1, 10)
	task.spawn(function()
		pcall(function() game:GetService("ContentProvider"):PreloadAsync({ prevPigBtn, nextPigBtn }) end)
	end)]==] },
	} },
}
for _, job in jobs do
	for i, e in job[2] do
		local c = count(job[1].Source, e[1])
		if c ~= 1 then warn(("PigInfoNavArrows: %s anchor %d found %d times - nothing written"):format(job[1].Name, i, c)) return end
	end
end
for _, job in jobs do
	local src = job[1].Source
	for _, e in job[2] do
		local a, b = string.find(src, e[1], 1, true)
		src = string.sub(src, 1, a - 1) .. e[2] .. string.sub(src, b + 1)
	end
	job[1].Source = src
end
print("PigInfoNavArrows patch applied")
```
