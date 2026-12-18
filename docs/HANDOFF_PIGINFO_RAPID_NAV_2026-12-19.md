# Hand-off: หน้าข้อมูลหมู กดปุ่ม < / > รัวๆ แล้วหมูไม่เปลี่ยนตัว (2026-12-19) `[PigInfoRapidNav 2026-12-19]`

## สถานะ
- Place: `Raise a Piggy! [BETA]` (placeId 117448148254928, universeId 10780225925)
- Studio: บันทึก TeamCreate **v863** (ยังไม่ publish)
- Branch: `DrNeet-DEV`

## อาการ
หน้า PigInfo (ปุ่มลูกศร `<` / `>` ข้างหน้าต่าง) เมื่อกดรัวๆ หมูไม่เปลี่ยน / ค้างตัวเดิม / วนสลับไปมาเองหลายตัว

## สาเหตุที่เจอ (3 อย่างรวมกัน)
1. **โมเดลพรีวิว 3D ใน ViewportFrame ถูกนับเป็นหมูในฟาร์ม** — `PigPortrait3D.Mount` clone หมูไปไว้ใน `PlayerGui.PigInformation.Journal.Pages.Body.Portrait.Model.World.PigPortrait` และ clone ยังมี CollectionService tag + `PigId` + `OwnerUserId` + `FarmId` อยู่ `getFarmPigs()` เช็คแค่ `m.Parent` จึงได้รายชื่อหมูซ้ำ (เช่น 6 ตัวกลายเป็น 7 ตัว มี PigId ซ้ำกัน) พอกด `>` ไปโดน clone -> `open(clone)` -> `makePreview` ทำลาย clone ตัวเอง -> `AncestryChanged` ปิด/รีเซ็ต -> index หาไม่เจอ (`table.find` = nil -> 1) ทำให้วนกลับตัวแรก/ค้าง
2. **Server cooldown ของ Inspect** — `PigService` รับ `"Inspect"` ได้ทุก `PigConfig.InspectCooldown = 0.35s` กดเร็วกว่านั้น server คืน `nil` -> `open()` ล้มเหลว -> การกดนั้นหายไป
3. **ลูปของการกดเก่าแย่งงานการกดใหม่** — `stepPig` เดิมเรียก `open()` แบบ yield (InvokeServer) แล้วถ้าได้ `false` (ไม่ว่าเพราะถูกกดใหม่แทนที่ หรือโดน cooldown) จะวนลอง "ตัวถัดไป" ต่อเอง ทำให้ thread ของการกดเก่าๆ หลายอันยิงเปิดหมูทับการกดล่าสุด

## สิ่งที่แก้ (`StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController`, แก้เฉพาะจุด 5 จุด)
- `getFarmPigs()`: เปลี่ยน `m.Parent` เป็น `m:IsDescendantOf(workspace)` -> ตัด clone พรีวิวออก
- เพิ่ม state ก่อน `close()`: `navTarget` (หมูตัวล่าสุดที่ผู้เล่นขอ), `navDir`, `navRunning`, `lastInspectAt`; `close()` ล้าง `navTarget`
- `open()`: ถ้าไม่ได้มาจากปุ่มลูกศร (`options.FromNav ~= true`) -> ล้าง `navTarget` (คลิกหมูในโลก/เปิดจากกระเป๋า ยกเลิกการเลื่อนที่ค้างอยู่); บันทึก `lastInspectAt = os.clock()` ก่อน `InvokeServer`
- `stepPig()` เขียนใหม่:
  - ทุกครั้งที่กด `navTarget` ขยับทันที 1 ตัว (นับจาก `navTarget or current` ไม่ทิ้งการกด)
  - มีลูปเดียว (`navRunning`) ที่ coalesce การกด: รอให้พ้น cooldown (`InspectCooldown + 0.05`) แล้ว `open(navTarget, {ForceSwitch, FromNav})`; ถ้าระหว่างรอ/ระหว่างโหลดมีการกดใหม่ ผลเก่าถูกทิ้งด้วย `ticket` เดิม แล้วลูปโหลดตัวใหม่ล่าสุดแทน
  - ถ้าเปิดตัวเดียวกันพลาด 3 ครั้งติด (หมูหาย/ข้อมูลไม่ถูก) ข้ามไปตัวถัดไปทิศเดิม
- การเคลียร์ viewport เดิมใช้ของเดิม (`dispose()` + `makePreview()` ทำลาย `portraitHandle` เก่าก่อน mount ใหม่) — ไม่มีโมเดลซ้อน
- ไม่ได้แตะ server (cooldown 0.35s ยังเป็นกันสแปมเหมือนเดิม)

## ตำแหน่งในเกม
เดินไปหาหมูในฟาร์ม -> กดดูข้อมูลหมู -> ปุ่มกลมสีส้ม `<` / `>` ซ้าย/ขวาของหน้าต่าง (`PlayerGui.PigInformation.Journal.PrevPigBtn / NextPigBtn`)

## Asset ID
ไม่มี (ไม่มีไอคอนใหม่)

## สิ่งที่สำรองไว้
- `ServerStorage.Backups.PigInfoRapidNav_2026-12-19.PigInspectController` (ต้นฉบับก่อนแก้)

## สิ่งที่ทดสอบแล้ว (Play Mode, ผู้เล่นมีหมู 6 ตัว)
- ก่อนแก้ clone: รายการหมูได้ 7 ตัว (PigId `30ef48` ซ้ำ ตัวหนึ่งอยู่ใน PlayerGui) กด `>` ครั้งเดียวจาก `30ef48` -> หน้าต่างสลับหมูเองวนไป ~20 ครั้ง
- หลังแก้: รายการ 6 ตัวถูกต้อง
- คลิก `>` จริง 15 ครั้ง ห่าง 40ms จากตัวที่ 1 -> จบที่ตัวที่ 4 (`96214d` Honey Cream Pig C007) ตรงตามคำนวณ; ชื่อหัว, Breed, SelectedPigId, โมเดลใน viewport (1 ตัว, PigId ตรง) ตรงกันหมด
- คลิก `<` จริง 13 ครั้ง ห่าง 30ms -> จบที่ `30ef48` Nine-Tail Fox Pig SC002 ตรงตามคำนวณ; viewport มีโมเดล 1 ตัว
- Console Client + Server: ไม่มี Script Error (มีแค่ log ปกติของ ChristmasEvent/PigDataStore)

## สิ่งที่ค้าง
- ยังไม่ publish
- ระหว่างกดรัวๆ หน้าต่างจะโชว์หมูตัวกลางทางทุก ~0.4s (ตาม cooldown server) แล้วไปจบที่ตัวสุดท้าย ถ้าอยากให้ชื่อเปลี่ยนทันทีทุกการกดต้องลด/ย้าย cooldown ฝั่ง server (ยังไม่ทำ)

## วิธีทำต่อ / ย้อนกลับ
- ย้อนกลับ: ลบ `PigInspectController` ปัจจุบัน แล้ว clone ตัวใน `ServerStorage.Backups.PigInfoRapidNav_2026-12-19` กลับไปที่ `StarterPlayer.StarterPlayerScripts.Controllers`
- Patch ด้านล่าง replay ได้ใน Command Bar ของ Studio (Edit mode): ตรวจว่าทุกจุดเจอ **พอดี 1 ครั้ง** ก่อน ถ้าไม่ครบจะไม่เขียนอะไรเลย

```lua
-- PigInfoRapidNav 2026-12-19 patch (validate-then-write)
local s = game.StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController
local src = s.Source
local edits = {
	{ [==[		for _, m in Collection:GetTagged(config.Tag) do
			if m:IsA("Model") and m.Parent and m:GetAttribute("OwnerUserId") == myUserId]==],
	  [==[		for _, m in Collection:GetTagged(config.Tag) do
			-- IsDescendantOf(workspace): skip the PigPortrait3D clone inside the ViewportFrame (it keeps the tag + PigId)
			if m:IsA("Model") and m:IsDescendantOf(workspace) and m:GetAttribute("OwnerUserId") == myUserId]==] },
	{ [==[	local function close()
		ticket += 1
		opening = false]==],
	  [==[	-- Rapid prev/next navigation (2026-12-19): the latest press always wins.
	-- navTarget = pig the player last asked for; one nav loop coalesces presses and
	-- paces Inspect calls past the server InspectCooldown (PigConfig, 0.35s).
	local navTarget: Model? = nil
	local navDir = 1
	local navRunning = false
	local lastInspectAt = -math.huge

	local function close()
		ticket += 1
		navTarget = nil
		opening = false]==] },
	{ [==[		local forceSwitch = type(options) == "table" and options.ForceSwitch == true
]==],
	  [==[		local forceSwitch = type(options) == "table" and options.ForceSwitch == true
		if not (type(options) == "table" and options.FromNav == true) then
			navTarget = nil -- a direct open (world click, bag, etc.) cancels pending arrow navigation
		end
]==] },
	{ [==[		local request = ticket
		local ok, data = pcall(function()
			return remote:InvokeServer("Inspect", id, farm)]==],
	  [==[		local request = ticket
		lastInspectAt = os.clock()
		local ok, data = pcall(function()
			return remote:InvokeServer("Inspect", id, farm)]==] },
	{ [==[		local anchor = pendingModel or current
		local idx = table.find(list, anchor) or 1
		for step = 1, #list - 1 do
			local nextIdx = ((idx - 1 + delta * step) % #list) + 1
			local target = list[nextIdx]
			if target and open(target, { AllowRemote = true, Tab = tab, ForceSwitch = true }) then
				return
			end
		end
	end]==],
	  [==[		-- Advance from the pig the player last asked for (not from whatever is still loading),
		-- so every press counts immediately.
		local anchor = navTarget or current
		local idx = table.find(list, anchor) or table.find(list, current) or 1
		navDir = if delta < 0 then -1 else 1
		navTarget = list[((idx - 1 + delta) % #list) + 1]
		if navRunning then return end -- the running loop will pick up the new navTarget
		navRunning = true
		task.spawn(function()
			local failures = 0
			while navTarget and screen.Enabled and not closing do
				local target = navTarget
				local waitFor = (lastInspectAt + (config.InspectCooldown or 0.35) + 0.05) - os.clock()
				if waitFor > 0 then task.wait(waitFor) end
				if navTarget ~= target then continue end -- player pressed again while we waited
				if not navTarget or not screen.Enabled or closing then break end
				local okOpen = open(target, { AllowRemote = true, Tab = tab, ForceSwitch = true, FromNav = true })
				if navTarget ~= target then
					failures = 0 -- superseded: result was discarded by the ticket check, go for the newest
				elseif okOpen then
					navTarget = nil
				else
					failures += 1
					if failures >= 3 then
						-- this pig cannot be inspected (gone / invalid): skip to the next one in the same direction
						failures = 0
						local fresh = getFarmPigs()
						if #fresh < 2 then navTarget = nil break end
						local i = table.find(fresh, target) or table.find(fresh, current) or 1
						local skip = fresh[((i - 1 + navDir) % #fresh) + 1]
						navTarget = if skip ~= current then skip else nil
					end
				end
			end
			navRunning = false
		end)
	end]==] },
}
local function count(h, n) local c, i = 0, 1 while true do local a, b = string.find(h, n, i, true) if not a then return c end c += 1 i = b + 1 end end
for i, e in edits do
	local c = count(src, e[1])
	if c ~= 1 then warn(("PigInfoRapidNav: anchor %d found %d times - nothing written"):format(i, c)) return end
end
for _, e in edits do
	local a, b = string.find(src, e[1], 1, true)
	src = string.sub(src, 1, a - 1) .. e[2] .. string.sub(src, b + 1)
end
s.Source = src
print("PigInfoRapidNav patch applied")
```
