--!nonstrict
--[[ [ForageMap 2026-12-19] BuildForageMap_Meadow
  Studio path: ServerScriptService.World.BuildForageMap_Meadow (ModuleScript, รันใน Command Bar ตอน Edit แล้ว Save place)
      require(game.ServerScriptService.World.BuildForageMap_Meadow).Build()

  แมพหาของป่าที่ 1 "ทุ่งหญ้าชนบท" -> workspace.ForageMap_1_Meadow
  - ศูนย์กลาง (8000, 0, 0), พื้นเล่นได้ 550 x 550 studs (ไม่ใช่เกาะลอยฟ้า)
  - ล้อมรอบ 360 องศา: ป่าสนทึบ + ภูเขาเขียวซ้อนชั้น 2 แถว + พื้นฐานยาวออกไปถึง 1100 studs (มองไม่เห็นขอบโลก)
  - InvisibleWall 4 ด้าน (Transparency 1, CanCollide true, Anchored true) ที่ระยะ 252 จากศูนย์กลาง
  - แลนด์มาร์ก: กังหันลมไม้กลางทุ่ง (ใบพัดหมุนฝั่ง client), แปลงเกษตรร้าง, กองฟาง, รั้วไม้, บึงน้ำ + ลำธาร + สะพานไม้, โคมไฟ
  - ทางเดินดินสีทรายขอบหิน: AirshipDock -> วงรอบแมพ -> กังหันลม / แปลงร้าง / บึงน้ำ
  - AirshipDock: ลานจอด + TeleportTarget + ป้าย "กลับฟาร์ม" (ProximityPrompt ForageReturnPrompt) + ซุ้มรับซื้อของป่า (ForageShopPrompt) + เรือบินจอด
  - ForageNodes: Wild Berry Bush x11, Wild Carrot Patch x11, Wild Honey Hive x11 + Golden Berry Bush x2 (จุดลับ)
      ทุกจุด = Model + PrimaryPart, Tag "ForageNode", Attributes NodeType (string) / Cooldown (number) / ZoneId / NodeId
  - ของตกแต่งเล็ก (หญ้า ดอกไม้ เศษหิน พุ่มไม้) CanCollide = false, ทุกชิ้น Anchored = true
  - ป้ายในเกมเป็นข้อความ ไม่มี emoji
]]

local CollectionService = game:GetService("CollectionService")

local M = {}
M.MapName = "ForageMap_1_Meadow"
M.Origin = Vector3.new(8000, 0, 0)
M.Half = 275          -- ครึ่งขนาดพื้นเล่นได้ (550)
M.WallHalf = 252      -- กำแพงล่องหน
M.ZoneId = "Meadow"
M.Seed = 20261219
M.NodeTag = "ForageNode"

local O = M.Origin
local PI = math.pi
local rng: Random
local stats = { parts = 0 }

-- ============================================================ palette
local C = {
	Grass = { Color3.fromRGB(128, 202, 82), Color3.fromRGB(120, 194, 76), Color3.fromRGB(136, 208, 90), Color3.fromRGB(114, 188, 72) },
	GrassFar = Color3.fromRGB(104, 172, 70),
	Hill = { Color3.fromRGB(124, 198, 80), Color3.fromRGB(112, 186, 74), Color3.fromRGB(134, 206, 88), Color3.fromRGB(104, 178, 70) },
	Path = Color3.fromRGB(226, 200, 152),
	PathStone = Color3.fromRGB(214, 208, 196),
	Wood = Color3.fromRGB(150, 98, 56),
	WoodDark = Color3.fromRGB(104, 66, 38),
	WoodLight = Color3.fromRGB(198, 152, 98),
	Cream = Color3.fromRGB(250, 243, 228),
	White = Color3.fromRGB(246, 244, 238),
	Red = Color3.fromRGB(214, 72, 62),
	Pink = Color3.fromRGB(236, 128, 124),
	Gold = Color3.fromRGB(255, 200, 48),
	Rock = { Color3.fromRGB(160, 158, 150), Color3.fromRGB(142, 140, 134), Color3.fromRGB(176, 172, 162) },
	MtnGreen = { Color3.fromRGB(98, 166, 84), Color3.fromRGB(86, 152, 78), Color3.fromRGB(110, 178, 90), Color3.fromRGB(92, 160, 96) },
	MtnRock = { Color3.fromRGB(158, 152, 142), Color3.fromRGB(140, 136, 128), Color3.fromRGB(170, 164, 150) },
	FarGreen = { Color3.fromRGB(118, 170, 140), Color3.fromRGB(106, 160, 136), Color3.fromRGB(128, 178, 150) },
	FarRock = { Color3.fromRGB(160, 178, 178), Color3.fromRGB(148, 168, 172) },
	Pine = { Color3.fromRGB(48, 124, 72), Color3.fromRGB(58, 138, 78), Color3.fromRGB(42, 112, 66), Color3.fromRGB(66, 146, 84) },
	PineEdge = { Color3.fromRGB(34, 128, 106), Color3.fromRGB(40, 136, 112), Color3.fromRGB(30, 118, 98) },
	PineTop = { Color3.fromRGB(128, 202, 96), Color3.fromRGB(118, 194, 90), Color3.fromRGB(140, 210, 104) },
	Curb = Color3.fromRGB(238, 224, 192),
	Trunk = Color3.fromRGB(118, 78, 46),
	Water = Color3.fromRGB(96, 186, 234),
	WaterBed = Color3.fromRGB(64, 132, 150),
	Sand = Color3.fromRGB(236, 214, 164),
	Hay = Color3.fromRGB(234, 198, 100),
	HayDark = Color3.fromRGB(200, 158, 70),
	Dirt = Color3.fromRGB(134, 92, 58),
	DirtDark = Color3.fromRGB(108, 72, 44),
	Berry = Color3.fromRGB(222, 38, 62),
	Carrot = Color3.fromRGB(244, 132, 40),
	Leaf = Color3.fromRGB(88, 170, 62),
	Bush = Color3.fromRGB(72, 152, 66),
	Honey = Color3.fromRGB(242, 184, 46),
	HoneyDark = Color3.fromRGB(214, 150, 34),
	Bark = Color3.fromRGB(112, 76, 46),
	StumpTop = Color3.fromRGB(216, 172, 112),
	Flowers = { Color3.fromRGB(255, 255, 255), Color3.fromRGB(255, 214, 72), Color3.fromRGB(246, 140, 176), Color3.fromRGB(176, 150, 240), Color3.fromRGB(255, 150, 90) },
	LampGlow = Color3.fromRGB(255, 214, 140),
	Iron = Color3.fromRGB(70, 66, 64),
}
local MAT = Enum.Material

-- ============================================================ helpers
local function V(x: number, y: number, z: number): Vector3
	return O + Vector3.new(x, y, z)
end
local function rr(a: number, b: number): number
	return a + (b - a) * rng:NextNumber()
end
local function pick(t)
	return t[rng:NextInteger(1, #t)]
end
local function jitter(c: Color3, amt: number): Color3
	local h, s, v = c:ToHSV()
	return Color3.fromHSV(h, math.clamp(s + (rng:NextNumber() - 0.5) * amt * 0.6, 0, 1), math.clamp(v + (rng:NextNumber() - 0.5) * amt, 0, 1))
end
local function folder(parent: Instance, name: string): Folder
	local f = Instance.new("Folder")
	f.Name = name
	f.Parent = parent
	return f
end
local function model(parent: Instance, name: string): Model
	local m = Instance.new("Model")
	m.Name = name
	m.Parent = parent
	return m
end

-- collide == false -> ของตกแต่ง (CanCollide/CanTouch/CanQuery = false, ไม่ทำเงา)
local function mk(className: string, parent: Instance, name: string, size: Vector3, cf: CFrame, color: Color3, mat: Enum.Material?, collide: boolean?, shape: Enum.PartType?): BasePart
	local p = Instance.new(className) :: any
	p.Name = name
	p.Anchored = true
	if shape then p.Shape = shape end
	p.Size = size
	p.CFrame = cf
	p.Color = color
	p.Material = mat or MAT.SmoothPlastic
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	if collide == false then
		p.CanCollide = false
		p.CanTouch = false
		p.CanQuery = false
		if size.Magnitude < 6 then p.CastShadow = false end
	else
		p.CanCollide = true
	end
	p.Parent = parent
	stats.parts += 1
	return p
end
local function block(parent, name, size, cf, color, mat, collide)
	return mk("Part", parent, name, size, cf, color, mat, collide)
end
local function wedgeRaw(parent, name, size, cf, color, mat, collide)
	return mk("WedgePart", parent, name, size, cf, color, mat, collide)
end
local function cwedgeRaw(parent, name, size, cf, color, mat, collide)
	return mk("CornerWedgePart", parent, name, size, cf, color, mat, collide)
end
-- ทรงกระบอก แกนยาวตามแกน X ของ cf
local function cyl(parent, name, cf: CFrame, length: number, dia: number, color, mat, collide)
	return mk("Part", parent, name, Vector3.new(length, dia, dia), cf, color, mat, collide, Enum.PartType.Cylinder)
end
-- ทรงกระบอกตั้ง (ฐานอยู่ที่ base)
local function vcyl(parent, name, base: Vector3, height: number, dia: number, color, mat, collide)
	return cyl(parent, name, CFrame.new(base + Vector3.new(0, height / 2, 0)) * CFrame.Angles(0, 0, PI / 2), height, dia, color, mat, collide)
end
local function ball(parent, name, pos: Vector3, d: number, color, mat, collide)
	return mk("Part", parent, name, Vector3.new(d, d, d), CFrame.new(pos), color, mat, collide, Enum.PartType.Ball)
end

-- ------------------------------------------------------------ calibrate wedge orientation (ตรวจกับ engine จริง)
local WEDGE_HIGH = 1                  -- +1 = ด้านสูงของ WedgePart อยู่ฝั่ง +Z (local)
local CW = Vector2.new(1, -1)         -- มุมยอดของ CornerWedgePart (สัญญาณ x, z ใน local)
local function calibrate()
	local tmp = Instance.new("Folder")
	tmp.Name = "_ForageMapCalib"
	tmp.Parent = workspace
	local base = Vector3.new(-9000, 9000, -9000)
	local w = Instance.new("WedgePart")
	w.Anchored = true; w.Size = Vector3.new(4, 4, 4); w.CFrame = CFrame.new(base); w.Parent = tmp
	local c = Instance.new("CornerWedgePart")
	c.Anchored = true; c.Size = Vector3.new(4, 4, 4); c.CFrame = CFrame.new(base + Vector3.new(20, 0, 0)); c.Parent = tmp
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	params.FilterDescendantsInstances = { tmp }
	local function top(p: Vector3): number
		local r = workspace:Raycast(p + Vector3.new(0, 10, 0), Vector3.new(0, -20, 0), params)
		return if r then r.Position.Y else -math.huge
	end
	local zp, zn = top(base + Vector3.new(0, 0, 1.5)), top(base + Vector3.new(0, 0, -1.5))
	if zp > -math.huge and zn > -math.huge and math.abs(zp - zn) > 0.5 then
		WEDGE_HIGH = if zp > zn then 1 else -1
	end
	local best, bestY = nil, -math.huge
	for _, sx in ipairs({ 1, -1 }) do
		for _, sz in ipairs({ 1, -1 }) do
			local y = top(base + Vector3.new(20 + sx * 1.6, 0, sz * 1.6))
			if y > bestY then bestY = y; best = Vector2.new(sx, sz) end
		end
	end
	if best and bestY > -math.huge then CW = best end
	tmp:Destroy()
	print(("[ForageMap] calibrate: WedgeHigh=%d CornerPeak=(%d,%d)"):format(WEDGE_HIGH, CW.X, CW.Y))
end

-- wedge ที่ด้านสูงหันไปทาง highDir (แนวราบ); size = (กว้าง, สูง, ระยะลาด)
local function wedgeDir(parent, name, center: Vector3, size: Vector3, highDir: Vector3, color, mat, collide)
	local d = Vector3.new(highDir.X, 0, highDir.Z).Unit
	return wedgeRaw(parent, name, size, CFrame.lookAt(center, center - d * WEDGE_HIGH), color, mat, collide)
end

-- พีระมิดฐานสี่เหลี่ยม จาก CornerWedge 4 ชิ้น (base = จุดกลางฐาน)
local function pyramid(parent, name, base: Vector3, B: number, H: number, yaw: number, color, mat, collide, colorJit: number?)
	local q = B / 2
	for k = 0, 3 do
		local rot = CFrame.Angles(0, yaw + k * PI / 2, 0)
		local off = rot:VectorToWorldSpace(Vector3.new(CW.X * q / 2, 0, CW.Y * q / 2))
		local center = base + Vector3.new(0, H / 2, 0) - off
		cwedgeRaw(parent, name, Vector3.new(q, H, q), CFrame.new(center) * rot, if colorJit then jitter(color, colorJit) else color, mat, collide)
	end
end

-- แผ่นหลายเหลี่ยม (sides คู่) จาก block ไขว้กัน; topCenter = จุดกลางผิวบน
local function polyDisc(parent, name, topCenter: Vector3, apothem: number, thick: number, sides: number, yaw: number, color, mat, collide, colorJit: number?)
	local w = apothem * 2
	local d = w * math.tan(PI / sides) * 1.002
	for k = 0, sides / 2 - 1 do
		block(parent, name, Vector3.new(w, thick, d),
			CFrame.new(topCenter - Vector3.new(0, thick / 2, 0)) * CFrame.Angles(0, yaw + k * 2 * PI / sides, 0),
			if colorJit then jitter(color, colorJit) else color, mat, collide)
	end
end

-- เนินทรงตัด (frustum) หลายเหลี่ยม: แผ่นบน + wedge รอบด้าน (ลาดเดินขึ้นได้)
local function frustum(parent, name, base: Vector3, baseA: number, topA: number, h: number, sides: number, yaw: number, colors, mat, collide)
	polyDisc(parent, name .. "Top", base + Vector3.new(0, h, 0), topA, h, sides, yaw, colors[1], mat, collide, 0.03)
	local run = baseA - topA
	local width = 2 * baseA * math.tan(PI / sides) * 1.04
	for k = 0, sides - 1 do
		local th = yaw + k * 2 * PI / sides
		local o = Vector3.new(math.cos(th), 0, -math.sin(th))
		local center = base + o * (topA + run / 2) + Vector3.new(0, h / 2, 0)
		wedgeDir(parent, name .. "Slope", center, Vector3.new(width, h, run), -o, jitter(colors[(k % #colors) + 1], 0.05), mat, collide)
	end
end
-- ทิศหน้าที่ k ของ frustum
local function faceDir(yaw: number, sides: number, k: number): Vector3
	local th = yaw + k * 2 * PI / sides
	return Vector3.new(math.cos(th), 0, -math.sin(th))
end

-- บันไดไม้ตัน: ปีนจาก bottom (ขอบนอก) เข้าไปตาม inward
local function stairs(parent, bottom: Vector3, inward: Vector3, rise: number, run: number, width: number, steps: number, color)
	local d = Vector3.new(inward.X, 0, inward.Z).Unit
	local stepRun = run / steps
	for i = 1, steps do
		local hgt = rise * i / steps
		local c = bottom + d * (stepRun * (i - 0.5)) + Vector3.new(0, hgt / 2, 0)
		block(parent, "Step", Vector3.new(width, hgt, stepRun + 0.05), CFrame.lookAt(c, c + d), jitter(color, 0.04), MAT.WoodPlanks, true)
	end
	-- ราวข้าง
	for _, s in ipairs({ -1, 1 }) do
		local side = d:Cross(Vector3.yAxis).Unit * s * (width / 2 + 0.3)
		local a = bottom + side + Vector3.new(0, 2.6, 0)
		local b = bottom + side + d * run + Vector3.new(0, rise + 2.6, 0)
		local mid = (a + b) / 2
		block(parent, "Rail", Vector3.new(0.35, 0.35, (b - a).Magnitude), CFrame.lookAt(mid, b), C.WoodDark, MAT.Wood, false)
		for t = 0, 1, 0.5 do
			local p = a:Lerp(b, t)
			block(parent, "RailPost", Vector3.new(0.45, 2.6, 0.45), CFrame.new(p - Vector3.new(0, 1.3, 0)), C.WoodDark, MAT.Wood, false)
		end
	end
end

-- ============================================================ map state (local coords x,z)
local MAP: Model
local F = {} :: { [string]: Instance }
local SEGS = {} -- path segments {a: Vector2, b: Vector2, w: number}
local STREAM = {} -- stream segments
local CIRCLES = {} -- exclusion {c: Vector2, r: number}
local RECTS = {} -- exclusion {x0,x1,z0,z1}
local NODE_SPOTS = {} -- Vector2

local function distSeg(p: Vector2, a: Vector2, b: Vector2): number
	local ab = b - a
	local t = math.clamp((p - a):Dot(ab) / math.max(ab:Dot(ab), 1e-6), 0, 1)
	return (p - (a + ab * t)).Magnitude
end
local function blocked(x: number, z: number, pad: number, hillsToo: boolean?): boolean
	local p = Vector2.new(x, z)
	for _, s in ipairs(SEGS) do
		if distSeg(p, s.a, s.b) < s.w / 2 + 1.5 + pad then return true end
	end
	for _, s in ipairs(STREAM) do
		if distSeg(p, s.a, s.b) < s.w / 2 + 2 + pad then return true end
	end
	for _, c in ipairs(CIRCLES) do
		if (not c.hill or hillsToo) and (p - c.c).Magnitude < c.r + pad then return true end
	end
	for _, r in ipairs(RECTS) do
		if x > r[1] - pad and x < r[2] + pad and z > r[3] - pad and z < r[4] + pad then return true end
	end
	for _, n in ipairs(NODE_SPOTS) do
		if (p - n).Magnitude < 5 + pad then return true end
	end
	return false
end

local groundParams: RaycastParams
local function groundY(x: number, z: number): number
	local r = workspace:Raycast(V(x, 400, z), Vector3.new(0, -600, 0), groundParams)
	return if r then r.Position.Y - O.Y else 0
end
local function G(x: number, z: number, up: number?): Vector3
	return V(x, groundY(x, z) + (up or 0), z)
end

-- ============================================================ ground + boundary
local function buildGround()
	local f = F.Ground
	-- พื้นฐานใหญ่ (ใต้ภูเขา/ขอบ) ยาวถึง 1100 studs
	block(f, "BaseGround", Vector3.new(1100, 12, 1100), CFrame.new(V(0, -6.3, 0)), C.GrassFar, MAT.Grass, true)
	-- พื้นเล่นได้ 550x550 เป็นแผ่น 50x50 สีไล่กัน (ดูมีมิติแบบ low-poly)
	local n = 11
	local s = (M.Half * 2) / n
	for i = 0, n - 1 do
		for j = 0, n - 1 do
			local x = -M.Half + s * (i + 0.5)
			local z = -M.Half + s * (j + 0.5)
			block(f, "GroundTile", Vector3.new(s, 2, s), CFrame.new(V(x, -1, z)), jitter(pick(C.Grass), 0.04), MAT.Grass, true)
		end
	end
end

local function buildWalls()
	local f = F.Walls
	local h, t = 420, 4
	local L = M.WallHalf * 2 + t * 2
	for _, d in ipairs({ { 0, -1 }, { 0, 1 }, { -1, 0 }, { 1, 0 } }) do
		local pos = V(d[1] * (M.WallHalf + t / 2), h / 2 - 20, d[2] * (M.WallHalf + t / 2))
		local size = if d[1] == 0 then Vector3.new(L, h, t) else Vector3.new(t, h, L)
		local p = block(f, "InvisibleWall", size, CFrame.new(pos), C.White, MAT.SmoothPlastic, true)
		p.Transparency = 1
		p.CastShadow = false
		p.CanCollide = true
		p.Anchored = true
	end
end

-- จุดรอบสี่เหลี่ยม (ระยะ metric จากศูนย์กลาง)
local function squareRing(metric: number, spacing: number, jit: number)
	local pts = {}
	local n = math.max(1, math.floor(metric * 2 / spacing))
	for side = 0, 3 do
		for i = 0, n - 1 do
			local t = -metric + (i + 0.5) * (metric * 2 / n) + rr(-jit, jit)
			local m = metric + rr(-jit, jit)
			local x, z
			if side == 0 then x, z = t, -m
			elseif side == 1 then x, z = m, t
			elseif side == 2 then x, z = -t, m
			else x, z = -m, -t end
			table.insert(pts, Vector2.new(x, z))
		end
	end
	return pts
end

local function mountain(parent, x: number, z: number, scale: number, far: boolean)
	local m = model(parent, "Mountain")
	local yaw = rr(0, 2 * PI)
	if far then
		local B = rr(210, 270) * scale
		local H = rr(150, 240) * scale
		pyramid(m, "Peak", V(x, -2, z), B, H, yaw, pick(C.FarGreen), MAT.SmoothPlastic, true, 0.05)
		pyramid(m, "PeakTop", V(x + rr(-15, 15), H * 0.5 - 2, z + rr(-15, 15)), B * 0.42, H * 0.55, yaw + PI / 4, pick(C.FarRock), MAT.SmoothPlastic, true, 0.04)
		return
	end
	local A = rr(72, 96) * scale
	local h = rr(26, 44) * scale
	local topA = A * rr(0.5, 0.6)
	frustum(m, "Foot", V(x, -1, z), A, topA, h, 8, yaw, C.MtnGreen, MAT.Grass, true)
	local B = topA * 2 * rr(0.95, 1.15)
	local H = rr(55, 95) * scale
	pyramid(m, "Peak", V(x, h - 1, z), B, H, yaw + PI / 4, pick(C.MtnGreen), MAT.SmoothPlastic, true, 0.05)
	-- ยอดหินซ้อนชั้น
	pyramid(m, "Crag", V(x + rr(-8, 8), h + H * 0.45 - 1, z + rr(-8, 8)), B * 0.5, H * 0.62, yaw + rr(0, PI / 2), pick(C.MtnRock), MAT.Slate, true, 0.04)
	if rng:NextNumber() < 0.55 then
		local o = Vector3.new(rr(-1, 1), 0, rr(-1, 1)).Unit * topA * 0.7
		pyramid(m, "SubPeak", V(x + o.X, h - 1, z + o.Z), B * 0.6, H * 0.6, rr(0, PI), pick(C.MtnGreen), MAT.SmoothPlastic, true, 0.05)
	end
end

local function buildMountains()
	local f = F.Mountains
	for _, p in ipairs(squareRing(318, 46, 8)) do mountain(f, p.X, p.Y, rr(0.9, 1.15), false) end
	-- มุมสี่มุมเสริม (กันช่องว่างตรงมุม)
	for _, s in ipairs({ { 1, 1 }, { 1, -1 }, { -1, 1 }, { -1, -1 } }) do
		mountain(f, s[1] * 300, s[2] * 300, 1.2, false)
	end
	for _, p in ipairs(squareRing(440, 105, 12)) do mountain(f, p.X, p.Y, rr(0.95, 1.15), true) end
end

-- ============================================================ trees / rocks / bushes
local function pine(parent, pos: Vector3, h: number, trunkCollide: boolean)
	local m = model(parent, "PineTree")
	vcyl(m, "Trunk", pos - Vector3.new(0, 0.5, 0), h * 0.3, math.max(1.2, h * 0.1), C.Trunk, MAT.Wood, trunkCollide)
	local edge = pick(C.PineEdge)
	local topc = pick(C.PineTop)
	local tiers = if h > 26 then 4 else 3
	local step = h * 0.68 / tiers
	for i = 1, tiers do
		local D = h * (0.62 - (i - 1) * (0.42 / tiers))
		local y = h * 0.16 + (i - 1) * step
		local skirt = h * 0.12
		vcyl(m, "NeedlesEdge", pos + Vector3.new(0, y, 0), skirt, D, jitter(edge, 0.04), MAT.SmoothPlastic, false)
		vcyl(m, "NeedlesTop", pos + Vector3.new(0, y + skirt, 0), h * 0.07, D * 0.84, jitter(topc, 0.04), MAT.SmoothPlastic, false)
	end
	local ty = h * 0.16 + tiers * step
	vcyl(m, "TopEdge", pos + Vector3.new(0, ty, 0), h * 0.1, h * 0.16, jitter(edge, 0.04), MAT.SmoothPlastic, false)
	vcyl(m, "TopCap", pos + Vector3.new(0, ty + h * 0.1, 0), h * 0.08, h * 0.1, jitter(topc, 0.04), MAT.SmoothPlastic, false)
	return m
end

local function rock(parent, pos: Vector3, s: number, collide: boolean)
	local m = model(parent, "Rock")
	local n = if s > 3 then 3 else 2
	for i = 1, n do
		local sz = Vector3.new(rr(0.8, 1.2), rr(0.55, 0.85), rr(0.8, 1.2)) * s * (if i == 1 then 1 else rr(0.55, 0.75))
		local off = if i == 1 then Vector3.zero else Vector3.new(rr(-0.5, 0.5), rr(0.1, 0.3), rr(-0.5, 0.5)) * s
		block(m, "Stone", sz, CFrame.new(pos + off + Vector3.new(0, sz.Y * 0.3, 0)) * CFrame.Angles(rr(-0.35, 0.35), rr(0, PI), rr(-0.35, 0.35)),
			jitter(pick(C.Rock), 0.06), MAT.Slate, collide)
	end
	return m
end

local function bush(parent, pos: Vector3, s: number, color: Color3?)
	local m = model(parent, "Bush")
	local col = color or C.Bush
	for i = 1, 3 do
		local sz = Vector3.new(rr(2.2, 3), rr(1.8, 2.4), rr(2.2, 3)) * s * (if i == 1 then 1 else 0.75)
		local off = if i == 1 then Vector3.zero else Vector3.new(rr(-1, 1), rr(0, 0.4), rr(-1, 1)) * s
		block(m, "Leaves", sz, CFrame.new(pos + off + Vector3.new(0, sz.Y * 0.42, 0)) * CFrame.Angles(rr(-0.25, 0.25), rr(0, PI), rr(-0.25, 0.25)),
			jitter(col, 0.08), MAT.SmoothPlastic, false)
	end
	return m
end

local function grassTuft(parent, pos: Vector3)
	local col = jitter(Color3.fromRGB(100, 186, 70), 0.1)
	for i = 1, 3 do
		local a = i * 2 * PI / 3 + rr(-0.3, 0.3)
		local hgt = rr(1.1, 1.9)
		block(parent, "Grass", Vector3.new(0.22, hgt, 0.5),
			CFrame.new(pos + Vector3.new(math.cos(a) * 0.25, hgt / 2 - 0.1, math.sin(a) * 0.25)) * CFrame.Angles(0, -a, 0) * CFrame.Angles(0, 0, rr(0.15, 0.4)),
			col, MAT.SmoothPlastic, false)
	end
end

local function flower(parent, pos: Vector3)
	local hgt = rr(1.1, 1.8)
	block(parent, "Stem", Vector3.new(0.18, hgt, 0.18), CFrame.new(pos + Vector3.new(0, hgt / 2, 0)), C.Leaf, MAT.SmoothPlastic, false)
	local col = pick(C.Flowers)
	local top = pos + Vector3.new(0, hgt, 0)
	local yaw = rr(0, PI)
	block(parent, "Petal", Vector3.new(1.1, 0.18, 0.5), CFrame.new(top) * CFrame.Angles(0, yaw, 0), col, MAT.SmoothPlastic, false)
	block(parent, "Petal", Vector3.new(1.1, 0.18, 0.5), CFrame.new(top) * CFrame.Angles(0, yaw + PI / 2, 0), col, MAT.SmoothPlastic, false)
	block(parent, "Center", Vector3.new(0.38, 0.26, 0.38), CFrame.new(top + Vector3.new(0, 0.06, 0)) * CFrame.Angles(0, yaw + PI / 4, 0), C.Gold, MAT.SmoothPlastic, false)
end

-- ============================================================ paths
local function pathSeg(f, a: Vector2, b: Vector2, w: number, stones: boolean)
	table.insert(SEGS, { a = a, b = b, w = w })
	local pa, pb = V(a.X, 0.13, a.Y), V(b.X, 0.13, b.Y)
	local len = (pb - pa).Magnitude
	local mid = (pa + pb) / 2
	block(f, "Path", Vector3.new(w, 0.3, len), CFrame.lookAt(mid, pb), C.Path, MAT.Slate, true)
	if stones then
		local d = (pb - pa).Unit
		local side = d:Cross(Vector3.yAxis).Unit
		local t = 1.8
		while t < len - 1.5 do
			local L = rr(2.6, 3.1)
			for _, s in ipairs({ -1, 1 }) do
				local p = pa + d * t + side * s * (w / 2 + 0.75)
				cyl(f, "Curb", CFrame.lookAt(p + Vector3.new(0, 0.2, 0), p + Vector3.new(0, 0.2, 0) + d) * CFrame.Angles(0, PI / 2, 0) * CFrame.Angles(rr(-0.05, 0.05), 0, 0),
					L, 1.5, jitter(C.Curb, 0.035), MAT.SmoothPlastic, false)
			end
			t += L + 0.25
		end
	end
end
local function pathJoint(f, p: Vector2, w: number)
	polyDisc(f, "PathJoint", V(p.X, 0.24, p.Y), w / 2, 0.3, 8, rr(0, PI), C.Path, MAT.Slate, true)
end

local RING = {}
local function buildPaths()
	local f = F.Paths
	local W = 12
	-- วงรอบแมพ รัศมี ~125 (จุด 0° = สะพาน, 90° = ทางจาก Dock, 180° = แปลงร้าง)
	local pts = {}
	for i = 0, 11 do
		local th = i * PI / 6
		local r = if i % 3 == 0 then 125 else 125 + rr(-9, 9)
		if i == 0 then
			table.insert(pts, Vector2.new(125, -13))
			table.insert(pts, Vector2.new(125, 13))
		else
			table.insert(pts, Vector2.new(math.cos(th) * r, math.sin(th) * r))
		end
	end
	RING = pts
	for i = 1, #pts do
		local a, b = pts[i], pts[(i % #pts) + 1]
		if not (i == 1) then -- ช่วงสะพาน (125,-13)->(125,13) เว้นไว้ให้สะพาน
			pathSeg(f, a, b, W, true)
		end
		pathJoint(f, a, W)
	end
	-- Dock -> วงรอบ -> กังหันลม
	pathSeg(f, Vector2.new(0, 176), Vector2.new(0, 125), 11, true)
	pathSeg(f, Vector2.new(0, 125), Vector2.new(0, 50), 11, true)
	pathJoint(f, Vector2.new(0, 50), 11)
	-- ทางลาดขึ้นเนินกังหันลม
	wedgeDir(f, "PathRamp", V(0, 2.75, 43), Vector3.new(11, 5.5, 14), Vector3.new(0, 0, -1), C.Path, MAT.Slate, true)
	-- ไปแปลงเกษตรร้าง
	pathSeg(f, Vector2.new(-125, 0), Vector2.new(-151, 0), 10, true)
	-- ไปบึงน้ำ (สะพานท่าน้ำ)
	local pondA = pts[#pts] -- มุม -30°
	pathSeg(f, pondA, Vector2.new(150, -40), 10, true)
	pathJoint(f, Vector2.new(150, -40), 10)
	-- ทางเดินหินแผ่นแบบลานหลัก (หน้า Dock)
	for i = 0, 5 do
		local z = 168 - i * 7.5
		for _, x in ipairs({ -9.5, 9.5 }) do
			local d = rr(2.4, 3.2)
			cyl(f, "SteppingStone", CFrame.new(V(x + rr(-1, 1), 0.12, z)) * CFrame.Angles(0, rr(0, PI), PI / 2), 0.35, d, jitter(C.PathStone, 0.05), MAT.Slate, false)
		end
	end
end

-- ============================================================ hills
local HILLS = {
	{ name = "SecretHill", x = -180, z = -178, yaw = 3 * PI / 4, layers = { { 58, 44, 12 }, { 40, 28, 12 }, { 24, 14, 12 } }, stairs = 0 },
	{ name = "NorthEastHill", x = 175, z = -175, yaw = 5 * PI / 4, layers = { { 50, 36, 9 }, { 32, 20, 9 } }, stairs = 0 },
	{ name = "NorthHill", x = 20, z = -212, yaw = 0.3, layers = { { 34, 24, 6 } } },
	{ name = "SouthWestHill", x = -170, z = 165, yaw = 0.7, layers = { { 44, 30, 8 }, { 26, 16, 6 } } },
	{ name = "SouthEastHill", x = 172, z = 178, yaw = 0.2, layers = { { 40, 28, 6 } } },
	{ name = "WindmillMound", x = 0, z = 0, yaw = 0, layers = { { 48, 36, 5 } } },
	{ name = "Wave", x = -60, z = -158, yaw = 0.4, layers = { { 22, 12, 3 } } },
	{ name = "Wave", x = 70, z = -150, yaw = 1.1, layers = { { 20, 11, 3 } } },
	{ name = "Wave", x = -212, z = -70, yaw = 0.2, layers = { { 18, 10, 3 } } },
	{ name = "Wave", x = -100, z = 212, yaw = 0.9, layers = { { 20, 11, 3 } } },
}
local HILL_TOP = {} :: { [string]: number }

local function buildHills()
	for _, hdef in ipairs(HILLS) do
		local m = model(F.Hills, hdef.name)
		local y = 0
		for li, l in ipairs(hdef.layers) do
			frustum(m, "Layer" .. li, V(hdef.x, y - 0.02, hdef.z), l[1], l[2], l[3] + 0.02, 12, hdef.yaw, C.Hill, MAT.Grass, true)
			if hdef.stairs then
				local o = faceDir(hdef.yaw, 12, hdef.stairs)
				local bottom = V(hdef.x, y, hdef.z) + o * l[1]
				local steps = math.max(4, math.floor(l[3] / 1.1))
				stairs(m, bottom, -o, l[3] + 0.1, l[1] - l[2], 6, steps, C.WoodLight)
			end
			y += l[3]
		end
		HILL_TOP[hdef.name .. "@" .. hdef.x] = y
		table.insert(CIRCLES, { c = Vector2.new(hdef.x, hdef.z), r = hdef.layers[1][1], hill = true })
	end
end

-- ============================================================ landmarks
local function lamp(parent, pos: Vector3, face: Vector3)
	local m = model(parent, "Lamp")
	local d = Vector3.new(face.X, 0, face.Z).Unit
	polyDisc(m, "Base", pos + Vector3.new(0, 0.6, 0), 1, 0.8, 8, 0, C.PathStone, MAT.Slate, true)
	vcyl(m, "Post", pos, 9.5, 0.7, C.WoodDark, MAT.Wood, true)
	local armC = pos + Vector3.new(0, 9.2, 0) + d * 1.1
	block(m, "Arm", Vector3.new(0.35, 0.35, 2.4), CFrame.lookAt(armC, armC + d), C.WoodDark, MAT.Wood, false)
	local lp = pos + Vector3.new(0, 7.9, 0) + d * 2.1
	block(m, "Hook", Vector3.new(0.15, 0.6, 0.15), CFrame.new(lp + Vector3.new(0, 1.05, 0)), C.Iron, MAT.Metal, false)
	local glass = block(m, "Lantern", Vector3.new(1.1, 1.4, 1.1), CFrame.new(lp), C.LampGlow, MAT.Neon, false)
	block(m, "LanternBase", Vector3.new(1.4, 0.25, 1.4), CFrame.new(lp - Vector3.new(0, 0.8, 0)), C.Iron, MAT.Metal, false)
	pyramid(m, "LanternCap", lp + Vector3.new(0, 0.7, 0), 1.6, 0.8, PI / 4, C.Iron, MAT.Metal, false)
	local light = Instance.new("PointLight")
	light.Color = C.LampGlow
	light.Range = 16
	light.Brightness = 1.1
	light.Shadows = false
	light.Parent = glass
end

local function picketFence(parent, a: Vector3, b: Vector3)
	local m = model(parent, "PicketFence")
	local d = (b - a)
	local len = d.Magnitude
	local u = d.Unit
	local mid = (a + b) / 2
	for _, y in ipairs({ 1.0, 2.1 }) do
		block(m, "Rail", Vector3.new(0.3, 0.3, len), CFrame.lookAt(mid + Vector3.new(0, y, 0), b + Vector3.new(0, y, 0)), C.White, MAT.SmoothPlastic, true)
	end
	local n = math.floor(len / 1.25)
	for i = 0, n do
		local p = a + u * (i * len / math.max(n, 1))
		local isPost = i % 5 == 0
		local hgt = if isPost then 3.4 else 2.8
		block(m, if isPost then "Post" else "Picket", Vector3.new(if isPost then 0.55 else 0.3, hgt, 0.55), CFrame.lookAt(p + Vector3.new(0, hgt / 2, 0), p + Vector3.new(0, hgt / 2, 0) + u), C.White, MAT.SmoothPlastic, isPost)
		block(m, "Tip", Vector3.new(0.3, 0.38, 0.38), CFrame.lookAt(p + Vector3.new(0, hgt, 0), p + Vector3.new(0, hgt, 0) + u) * CFrame.Angles(PI / 4, 0, 0), C.White, MAT.SmoothPlastic, false)
	end
end

local function railFence(parent, a: Vector3, b: Vector3, broken: boolean)
	local m = model(parent, "WoodFence")
	local len = (b - a).Magnitude
	local u = (b - a).Unit
	local n = math.max(1, math.floor(len / 7))
	for i = 0, n do
		local p = a + u * (i * len / n)
		local tilt = if broken and rng:NextNumber() < 0.25 then rr(-0.35, 0.35) else rr(-0.04, 0.04)
		block(m, "Post", Vector3.new(0.7, 3.6, 0.7), CFrame.new(p + Vector3.new(0, 1.6, 0)) * CFrame.Angles(tilt, rr(0, PI), tilt * 0.5), jitter(C.Wood, 0.05), MAT.Wood, true)
	end
	for i = 0, n - 1 do
		local p0 = a + u * (i * len / n)
		local p1 = a + u * ((i + 1) * len / n)
		for _, y in ipairs({ 1.2, 2.5 }) do
			if not (broken and rng:NextNumber() < 0.22) then
				local q0, q1 = p0 + Vector3.new(0, y, 0), p1 + Vector3.new(0, y + (if broken and rng:NextNumber() < 0.2 then rr(-1.6, -0.6) else 0), 0)
				block(m, "Rail", Vector3.new(0.4, 0.5, (q1 - q0).Magnitude), CFrame.lookAt((q0 + q1) / 2, q1), jitter(C.Wood, 0.06), MAT.Wood, true)
			end
		end
	end
end

local function roundBale(parent, pos: Vector3, yaw: number)
	local m = model(parent, "HayBale")
	local cf = CFrame.new(pos + Vector3.new(0, 2.2, 0)) * CFrame.Angles(0, yaw, 0)
	cyl(m, "Hay", cf, 4.2, 4.4, jitter(C.Hay, 0.05), MAT.SmoothPlastic, true)
	for _, x in ipairs({ -1.1, 1.1 }) do
		cyl(m, "Band", cf * CFrame.new(x, 0, 0), 0.35, 4.5, C.HayDark, MAT.SmoothPlastic, false)
	end
	return m
end
local function squareBale(parent, cf: CFrame)
	local m = model(parent, "HayBale")
	block(m, "Hay", Vector3.new(4.2, 2.3, 2.6), cf, jitter(C.Hay, 0.05), MAT.SmoothPlastic, true)
	for _, x in ipairs({ -1.1, 1.1 }) do
		block(m, "Twine", Vector3.new(0.2, 2.4, 2.7), cf * CFrame.new(x, 0, 0), C.HayDark, MAT.SmoothPlastic, false)
	end
	return m
end
local function hayStack(parent, base: Vector3, yaw: number)
	local rot = CFrame.Angles(0, yaw, 0)
	for row = 0, 2 do
		for i = 0, 2 - row do
			local x = (i - (2 - row) / 2) * 4.3
			squareBale(parent, CFrame.new(base) * rot * CFrame.new(x, 1.15 + row * 2.3, 0))
		end
	end
end

local function barrel(parent, pos: Vector3)
	local m = model(parent, "Barrel")
	vcyl(m, "Body", pos, 3, 2.4, jitter(C.Wood, 0.05), MAT.Wood, true)
	for _, y in ipairs({ 0.5, 2.5 }) do
		vcyl(m, "Hoop", pos + Vector3.new(0, y - 0.12, 0), 0.25, 2.5, C.Iron, MAT.Metal, false)
	end
	return m
end
local function crate(parent, cf: CFrame, s: number)
	local m = model(parent, "Crate")
	block(m, "Box", Vector3.new(2.6, 2, 2.6) * s, cf, jitter(C.WoodLight, 0.05), MAT.WoodPlanks, true)
	block(m, "Slat", Vector3.new(2.7, 0.3, 2.7) * s, cf * CFrame.new(0, 0.7 * s, 0), C.Wood, MAT.Wood, false)
	return m
end

local function windmill()
	local m = model(F.Landmarks, "Windmill")
	local y0 = 5
	local base = V(0, y0, 0)
	-- ลานหินรอบกังหัน
	polyDisc(m, "Plaza", base + Vector3.new(0, 0.25, 0), 16, 0.5, 12, 0, Color3.fromRGB(224, 216, 200), MAT.Cobblestone, true)
	-- ฐานหิน
	polyDisc(m, "StoneBase", base + Vector3.new(0, 6, 0), 9.5, 6, 8, 0, Color3.fromRGB(196, 186, 170), MAT.Cobblestone, true)
	-- ตัวหอ (ไม้ปูนสีครีม + โครงไม้) 3 ชั้นเรียว
	local y = 6
	for i, a in ipairs({ 8.4, 7.4, 6.4 }) do
		polyDisc(m, "Tower", base + Vector3.new(0, y + 10, 0), a, 10, 8, 0, C.Cream, MAT.SmoothPlastic, true)
		polyDisc(m, "Trim", base + Vector3.new(0, y + 0.6, 0), a + 0.4, 0.8, 8, 0, C.WoodDark, MAT.Wood, true)
		-- เสาโครงไม้ที่มุม
		for k = 0, 7 do
			local th = PI / 8 + k * PI / 4
			local r = a / math.cos(PI / 8) - 0.1
			local p = base + Vector3.new(math.cos(th) * r, y + 5, -math.sin(th) * r)
			block(m, "Timber", Vector3.new(0.5, 10, 0.5), CFrame.new(p) * CFrame.Angles(0, th, 0), C.WoodDark, MAT.Wood, false)
		end
		-- หน้าต่าง (ด้านหน้า +Z)
		if i >= 2 then
			local wp = base + Vector3.new(0, y + 5, a + 0.1)
			block(m, "WindowFrame", Vector3.new(2.6, 3.2, 0.3), CFrame.new(wp), C.WoodDark, MAT.Wood, false)
			block(m, "Window", Vector3.new(2, 2.6, 0.35), CFrame.new(wp + Vector3.new(0, 0, 0.05)), Color3.fromRGB(120, 180, 220), MAT.Glass, false)
			block(m, "FlowerBox", Vector3.new(3, 0.7, 0.8), CFrame.new(wp + Vector3.new(0, -1.9, 0.4)), C.Wood, MAT.Wood, false)
			for fx = -1, 1 do
				block(m, "BoxFlower", Vector3.new(0.6, 0.5, 0.5), CFrame.new(wp + Vector3.new(fx * 0.9, -1.35, 0.45)), pick(C.Flowers), MAT.SmoothPlastic, false)
			end
		end
		y += 10
	end
	polyDisc(m, "Trim", base + Vector3.new(0, y + 0.5, 0), 7.2, 1, 8, 0, C.WoodDark, MAT.Wood, true)
	local by = 26
	polyDisc(m, "Balcony", base + Vector3.new(0, by, 0), 10, 0.6, 8, 0, C.WoodLight, MAT.WoodPlanks, true)
	for k = 0, 7 do
		local th0 = PI / 8 + k * PI / 4
		local th1 = th0 + PI / 4
		local r = 10 / math.cos(PI / 8) - 0.4
		local a = base + Vector3.new(math.cos(th0) * r, by + 2.2, -math.sin(th0) * r)
		local b = base + Vector3.new(math.cos(th1) * r, by + 2.2, -math.sin(th1) * r)
		block(m, "BalconyRail", Vector3.new(0.35, 0.35, (b - a).Magnitude), CFrame.lookAt((a + b) / 2, b), C.WoodDark, MAT.Wood, false)
		block(m, "BalconyPost", Vector3.new(0.4, 2.2, 0.4), CFrame.new(a - Vector3.new(0, 1.1, 0)), C.WoodDark, MAT.Wood, false)
		local mid = (a + b) / 2
		block(m, "BalconyPost", Vector3.new(0.3, 2.2, 0.3), CFrame.new(mid - Vector3.new(0, 1.1, 0)), C.WoodDark, MAT.Wood, false)
	end
	-- หลังคาแดง (พีระมิด 2 ชั้นหมุน 45 = ทรง 8 แฉก)
	pyramid(m, "Roof", base + Vector3.new(0, y + 0.9, 0), 15.5, 11, 0, C.Red, MAT.SmoothPlastic, true)
	pyramid(m, "Roof", base + Vector3.new(0, y + 0.9, 0), 15.5, 11, PI / 4, Color3.fromRGB(200, 62, 54), MAT.SmoothPlastic, true)
	vcyl(m, "Finial", base + Vector3.new(0, y + 11.5, 0), 2.2, 0.5, C.Gold, MAT.SmoothPlastic, false)
	-- ประตู
	local dp = base + Vector3.new(0, 3, 9.6)
	block(m, "Door", Vector3.new(3.6, 5.6, 0.4), CFrame.new(dp + Vector3.new(0, 0.8, 0)), C.Wood, MAT.WoodPlanks, true)
	cyl(m, "DoorArch", CFrame.new(dp + Vector3.new(0, 3.6, 0)) * CFrame.Angles(0, PI / 2, 0), 0.45, 3.6, C.Wood, MAT.WoodPlanks, false)
	block(m, "DoorKnob", Vector3.new(0.35, 0.35, 0.3), CFrame.new(dp + Vector3.new(1.1, 0.6, 0.3)), C.Gold, MAT.Metal, false)
	-- ใบพัด (หมุนฝั่ง client)
	local hubPos = base + Vector3.new(0, y - 3, 11.6)
	-- [fix] แกนเพลาจากตัวหอถึงดุมใบพัด (ไม่ให้ดุมลอย)
	cyl(m, "Axle", CFrame.lookAt(hubPos - Vector3.new(0, 0, 3), hubPos + Vector3.new(0, 0, 1)) * CFrame.Angles(0, PI / 2, 0), 7, 1.3, C.WoodDark, MAT.Wood, false)
	local blades = model(m, "Blades")
	blades.ModelStreamingMode = Enum.ModelStreamingMode.Atomic
	local hub = cyl(blades, "Hub", CFrame.lookAt(hubPos, hubPos + Vector3.new(0, 0, 1)) * CFrame.Angles(0, PI / 2, 0), 2.4, 3, C.WoodDark, MAT.Wood, false)
	hub.Name = "Hub"
	local hubCf = CFrame.lookAt(hubPos + Vector3.new(0, 0, 1), hubPos + Vector3.new(0, 0, 2)) -- LookVector = +Z
	blades.PrimaryPart = hub
	for k = 0, 3 do
		local rot = hubCf * CFrame.Angles(0, 0, k * PI / 2 + PI / 4)
		block(blades, "Spar", Vector3.new(1, 26, 0.8), rot * CFrame.new(0, 13, 0), C.WoodDark, MAT.Wood, false)
		block(blades, "Sail", Vector3.new(5.4, 19, 0.3), rot * CFrame.new(3.2, 15.5, 0.25), C.Cream, MAT.SmoothPlastic, false)
		block(blades, "SailTip", Vector3.new(5.6, 3, 0.4), rot * CFrame.new(3.2, 24, 0.25), C.Red, MAT.SmoothPlastic, false)
		block(blades, "SailRoot", Vector3.new(5.6, 1.6, 0.4), rot * CFrame.new(3.2, 6.6, 0.25), C.Red, MAT.SmoothPlastic, false)
		block(blades, "SailEdge", Vector3.new(0.4, 19.4, 0.5), rot * CFrame.new(6, 15.5, 0.25), C.WoodDark, MAT.Wood, false)
		for s = 0, 3 do
			block(blades, "Slat", Vector3.new(6, 0.35, 0.45), rot * CFrame.new(3, 7 + s * 5.6, 0.3), C.WoodDark, MAT.Wood, false)
		end
	end
	local spin = Instance.new("Script")
	spin.Name = "SpinBlades"
	spin.RunContext = Enum.RunContext.Client
	spin.Source = [[-- [ForageMap 2026-12-19] หมุนใบพัดกังหันลม (ฝั่ง client เท่านั้น ไม่ส่งข้อมูลผ่านเน็ต)
local RunService = game:GetService("RunService")
local blades = script.Parent
local hub = blades:WaitForChild("Hub", 30)
if not hub then return end
local pivot = CFrame.lookAt(hub.Position, hub.Position + Vector3.new(0, 0, 1))
local offsets = {}
for _, d in ipairs(blades:GetDescendants()) do
	if d:IsA("BasePart") then offsets[d] = pivot:ToObjectSpace(d.CFrame) end
end
local angle = 0
RunService.Heartbeat:Connect(function(dt)
	angle = (angle + dt * 0.55) % (math.pi * 2)
	local c = pivot * CFrame.Angles(0, 0, angle)
	for p, off in pairs(offsets) do p.CFrame = c * off end
end)
]]
	spin.Parent = blades
	-- ของประดับรอบกังหัน: กระสอบแป้ง ถัง ลัง ม้านั่ง
	for i = 0, 2 do
		local sp = base + Vector3.new(-5.5 + i * 1.6, 0.5, 12.2)
		block(m, "FlourSack", Vector3.new(1.5, 2, 1.2), CFrame.new(sp + Vector3.new(0, 1, 0)) * CFrame.Angles(0, rr(-0.4, 0.4), rr(-0.1, 0.1)), C.Cream, MAT.SmoothPlastic, false)
	end
	barrel(m, base + Vector3.new(6, 0.5, 11.5))
	crate(m, CFrame.new(base + Vector3.new(8.6, 1.5, 9.5)) * CFrame.Angles(0, 0.3, 0), 1)
	-- ม้านั่ง 2 ตัวหันหน้าออก
	for _, s in ipairs({ -1, 1 }) do
		local bp = base + Vector3.new(s * 12.5, 0.5, 4)
		local bm = model(m, "Bench")
		block(bm, "Seat", Vector3.new(1.6, 0.4, 5), CFrame.new(bp + Vector3.new(0, 1.6, 0)), C.WoodLight, MAT.WoodPlanks, true)
		block(bm, "Back", Vector3.new(0.35, 1.6, 5), CFrame.new(bp + Vector3.new(s * 0.75, 2.6, 0)), C.WoodLight, MAT.WoodPlanks, true)
		for _, z in ipairs({ -2, 2 }) do
			block(bm, "Leg", Vector3.new(1.4, 1.5, 0.35), CFrame.new(bp + Vector3.new(0, 0.75, z)), C.WoodDark, MAT.Wood, true)
		end
	end
	-- รั้วไม้ขาวรอบขอบเนิน (เว้นทางขึ้นด้านใต้)
	for k = 0, 11 do
		local th0, th1 = k * PI / 6, (k + 1) * PI / 6
		local mid = (th0 + th1) / 2
		if not (math.abs(math.sin(mid) - 1) < 0.2) then -- เว้นช่วงหันไป +Z (ทางลาด)
			local r = 34
			local a = V(math.cos(th0) * r, y0, math.sin(th0) * r)
			local b = V(math.cos(th1) * r, y0, math.sin(th1) * r)
			if k % 3 ~= 1 then picketFence(m, a, b) end
		end
	end
	table.insert(CIRCLES, { c = Vector2.new(0, 0), r = 22 })
	-- จุดลับหลังกังหัน: พุ่มไม้บัง
	for _, p in ipairs({ { -6, -29.5 }, { 6.5, -29.5 }, { -1.5, -31 }, { 4, -23 } }) do
		bush(F.Decor, V(p[1], y0, p[2]), 1.2)
	end
	rock(F.Decor, V(-9, y0, -27), 2.6, false)
end

local function farmPlots()
	local m = model(F.Landmarks, "AbandonedFarm")
	local x0, x1, z0, z1 = -222, -152, -22, 22
	table.insert(RECTS, { x0, x1, z0, z1 })
	-- แปลงดิน 3 แปลง
	for i, px in ipairs({ -209, -188, -167 }) do
		block(m, "Soil", Vector3.new(18, 0.6, 26), CFrame.new(V(px, 0.2, 0)) * CFrame.Angles(0, rr(-0.03, 0.03), 0), jitter(C.Dirt, 0.04), MAT.Ground, true)
		for r = -3, 3 do
			local rx = px + r * 2.4
			block(m, "Furrow", Vector3.new(1.3, 0.6, 24), CFrame.new(V(rx, 0.6, 0)), jitter(C.DirtDark, 0.05), MAT.Ground, false)
			-- พืชแห้ง/วัชพืช
			for zz = -10, 10, 5 do
				if rng:NextNumber() < 0.55 then
					local col = if rng:NextNumber() < 0.6 then Color3.fromRGB(196, 168, 92) else Color3.fromRGB(122, 170, 70)
					local hgt = rr(0.8, 1.8)
					block(m, "DryCrop", Vector3.new(0.25, hgt, 0.7), CFrame.new(V(rx + rr(-0.3, 0.3), 0.9 + hgt / 2, zz + rr(-1.5, 1.5))) * CFrame.Angles(rr(-0.4, 0.4), rr(0, PI), rr(-0.4, 0.4)), col, MAT.SmoothPlastic, false)
				end
			end
		end
		local _ = i
	end
	-- รั้วผุรอบแปลง (ประตูเปิดด้านตะวันออก)
	railFence(m, V(x0, 0, z0), V(x1, 0, z0), true)
	railFence(m, V(x0, 0, z1), V(x1, 0, z1), true)
	railFence(m, V(x0, 0, z0), V(x0, 0, z1), true)
	railFence(m, V(x1, 0, z0), V(x1, 0, -5.5), true)
	railFence(m, V(x1, 0, 5.5), V(x1, 0, z1), true)
	-- ประตูไม้พังเอียงพิงรั้ว
	block(m, "BrokenGate", Vector3.new(0.4, 3, 6), CFrame.new(V(x1 + 1.5, 1.4, 9)) * CFrame.Angles(0.3, 0.2, 0.25), C.WoodLight, MAT.WoodPlanks, false)
	-- หุ่นไล่กา
	local sc = model(m, "Scarecrow")
	local sp = V(-188, 0, 7)
	block(sc, "Pole", Vector3.new(0.5, 8, 0.5), CFrame.new(sp + Vector3.new(0, 4, 0)), C.Wood, MAT.Wood, true)
	block(sc, "Arms", Vector3.new(7, 0.45, 0.45), CFrame.new(sp + Vector3.new(0, 5.6, 0)) * CFrame.Angles(0, 0, 0.05), C.Wood, MAT.Wood, false)
	block(sc, "Shirt", Vector3.new(3, 3, 1.6), CFrame.new(sp + Vector3.new(0, 5, 0)), Color3.fromRGB(196, 80, 66), MAT.SmoothPlastic, false)
	block(sc, "Patch", Vector3.new(0.9, 0.9, 0.1), CFrame.new(sp + Vector3.new(0.6, 4.4, 0.82)) * CFrame.Angles(0, 0, 0.3), Color3.fromRGB(90, 130, 200), MAT.SmoothPlastic, false)
	for _, s in ipairs({ -1, 1 }) do
		block(sc, "Sleeve", Vector3.new(2.2, 1.1, 1.1), CFrame.new(sp + Vector3.new(s * 2.4, 5.6, 0)), Color3.fromRGB(176, 66, 56), MAT.SmoothPlastic, false)
		block(sc, "Straw", Vector3.new(0.8, 0.5, 0.8), CFrame.new(sp + Vector3.new(s * 3.7, 5.5, 0)) * CFrame.Angles(0, 0, 0.6), C.Hay, MAT.SmoothPlastic, false)
	end
	block(sc, "Head", Vector3.new(2, 2, 2), CFrame.new(sp + Vector3.new(0, 7.6, 0)) * CFrame.Angles(0, PI / 4, 0.08), Color3.fromRGB(222, 196, 150), MAT.SmoothPlastic, false)
	polyDisc(sc, "HatBrim", sp + Vector3.new(0, 8.8, 0), 2.2, 0.25, 8, 0, C.Hay, MAT.SmoothPlastic, false)
	pyramid(sc, "HatTop", sp + Vector3.new(0, 8.75, 0), 2.4, 1.8, PI / 8, C.HayDark, MAT.SmoothPlastic, false)
	-- ของทิ้งร้าง: รถเข็น ถังคว่ำ กองฟาง
	local wb = model(m, "Wheelbarrow")
	local wp = V(-158, 0, -15)
	block(wb, "Tray", Vector3.new(3, 1.4, 2.2), CFrame.new(wp + Vector3.new(0, 1.6, 0)) * CFrame.Angles(0, 0.4, 0.12), Color3.fromRGB(120, 140, 150), MAT.Metal, false)
	cyl(wb, "Wheel", CFrame.new(wp + Vector3.new(1.5, 0.8, 0.6)) * CFrame.Angles(0, 0.4 + PI / 2, 0), 0.4, 1.6, C.WoodDark, MAT.Wood, false)
	barrel(m, V(-216, 0, 17))
	roundBale(m, V(-214, 0, -18), 0.3)
	roundBale(m, V(-158, 0, 17), 1.2)
end

local function pondAndStream()
	local m = model(F.Landmarks, "Pond")
	local px, pz = 185, -30
	table.insert(CIRCLES, { c = Vector2.new(px, pz), r = 36 })
	polyDisc(m, "Shore", V(px, 0.3, pz), 35, 0.6, 12, 0.1, C.Sand, MAT.Sand, true)
	polyDisc(m, "PondBed", V(px, 0.36, pz), 31, 0.2, 12, 0.1, C.WaterBed, MAT.SmoothPlastic, true)
	local wtmp = model(m, "Water")
	polyDisc(wtmp, "Water", V(px, 0.75, pz), 31, 0.35, 12, 0.1, C.Water, MAT.Glass, false)
	-- ลำธารไหลออกจากบึง ลอดสะพาน ไปบ่อเล็ก
	local spts = { Vector2.new(154, -18), Vector2.new(125, 0), Vector2.new(92, 15), Vector2.new(76, 22) }
	for i = 1, #spts - 1 do
		local a, b = spts[i], spts[i + 1]
		table.insert(STREAM, { a = a, b = b, w = 8 })
		local pa, pb = V(a.X, 0, a.Y), V(b.X, 0, b.Y)
		local mid = (pa + pb) / 2
		local len = (pb - pa).Magnitude + 4
		block(m, "StreamBank", Vector3.new(11, 0.6, len), CFrame.lookAt(mid + Vector3.new(0, 0.0, 0), pb), C.Sand, MAT.Sand, true)
		block(m, "StreamBed", Vector3.new(8, 0.2, len), CFrame.lookAt(mid + Vector3.new(0, 0.36, 0), pb + Vector3.new(0, 0.36, 0)), C.WaterBed, MAT.SmoothPlastic, true)
		block(wtmp, "Stream", Vector3.new(8, 0.35, len), CFrame.lookAt(mid + Vector3.new(0, 0.6, 0), pb + Vector3.new(0, 0.6, 0)), C.Water, MAT.Glass, false)
		-- หินริมลำธาร
		local d = (pb - pa).Unit
		local side = d:Cross(Vector3.yAxis).Unit
		local t = 2
		while t < len - 4 do
			if math.abs((pa + d * t - V(125, 0, 0)).Magnitude) > 9 then
				local s = if rng:NextNumber() < 0.5 then -1 else 1
				rock(F.Decor, pa + d * t + side * s * rr(5, 6.5), rr(0.8, 1.6), false)
			end
			t += rr(4, 7)
		end
	end
	polyDisc(m, "PoolShore", V(76, 0.3, 22), 12, 0.6, 12, 0.3, C.Sand, MAT.Sand, true)
	polyDisc(m, "PoolBed", V(76, 0.36, 22), 9.5, 0.2, 12, 0.3, C.WaterBed, MAT.SmoothPlastic, true)
	polyDisc(wtmp, "Pool", V(76, 0.75, 22), 9.5, 0.35, 12, 0.3, C.Water, MAT.Glass, false)
	table.insert(CIRCLES, { c = Vector2.new(76, 22), r = 13 })
	for _, w in ipairs(wtmp:GetDescendants()) do
		if w:IsA("BasePart") then
			w.Transparency = 0.18
			w.Reflectance = 0.08
			w.CastShadow = false
		end
	end
	-- ใบบัว
	for i = 1, 9 do
		local a, r = rr(0, 2 * PI), rr(6, 26)
		local p = V(px + math.cos(a) * r, 0.95, pz + math.sin(a) * r)
		cyl(m, "LilyPad", CFrame.new(p) * CFrame.Angles(0, rr(0, PI), PI / 2), 0.12, rr(2, 3.2), Color3.fromRGB(86, 170, 76), MAT.SmoothPlastic, false)
		if i % 3 == 0 then
			pyramid(m, "LilyFlower", p + Vector3.new(0, 0.05, 0), 0.9, 0.7, rr(0, PI), Color3.fromRGB(250, 170, 200), MAT.SmoothPlastic, false)
		end
	end
	-- ต้นกก
	for i = 1, 14 do
		local a = rr(0, 2 * PI)
		local base = V(px + math.cos(a) * rr(29, 33), 0.4, pz + math.sin(a) * rr(29, 33))
		if (Vector2.new(base.X - O.X, base.Z - O.Z) - Vector2.new(152, -36)).Magnitude > 7 then
			for j = 1, 4 do
				local hgt = rr(2.5, 4.5)
				block(m, "Reed", Vector3.new(0.2, hgt, 0.2), CFrame.new(base + Vector3.new(rr(-0.7, 0.7), hgt / 2, rr(-0.7, 0.7))) * CFrame.Angles(rr(-0.15, 0.15), 0, rr(-0.15, 0.15)), Color3.fromRGB(110, 160, 70), MAT.SmoothPlastic, false)
				if j == 1 then block(m, "Cattail", Vector3.new(0.45, 0.9, 0.45), CFrame.new(base + Vector3.new(0, hgt + 0.3, 0)), Color3.fromRGB(130, 84, 50), MAT.SmoothPlastic, false) end
			end
		end
	end
	-- ท่าน้ำไม้ยื่นลงบึง (จากทางเดินฝั่งตะวันตก)
	local pier = model(m, "Pier")
	local p0 = Vector3.new(148, 0, -40)
	local dir = (Vector3.new(px, 0, pz) - p0).Unit
	local len = 20
	local mid = V(p0.X, 1.4, p0.Z) + dir * (len / 2)
	block(pier, "Deck", Vector3.new(6, 0.5, len), CFrame.lookAt(mid, mid + dir), C.WoodLight, MAT.WoodPlanks, true)
	for t = 2, len, 6 do
		for _, s in ipairs({ -1, 1 }) do
			local side = dir:Cross(Vector3.yAxis).Unit * s * 2.7
			local pp = V(p0.X, 0, p0.Z) + dir * t + side
			vcyl(pier, "Pile", pp - Vector3.new(0, 0.5, 0), 3.4, 0.7, C.WoodDark, MAT.Wood, true)
		end
	end
	lamp(pier, V(p0.X, 1.65, p0.Z) + dir * (len - 1) + dir:Cross(Vector3.yAxis).Unit * 2.2, -dir:Cross(Vector3.yAxis))
	local boat = model(pier, "RowBoat")
	local bp = V(p0.X, 0.9, p0.Z) + dir * 12 + dir:Cross(Vector3.yAxis).Unit * 6
	block(boat, "Hull", Vector3.new(3, 1.2, 7), CFrame.lookAt(bp, bp + dir) * CFrame.Angles(0, 0, 0.04), C.Wood, MAT.WoodPlanks, false)
	block(boat, "Seat", Vector3.new(3.1, 0.3, 1), CFrame.lookAt(bp + Vector3.new(0, 0.4, 0), bp + Vector3.new(0, 0.4, 0) + dir), C.WoodLight, MAT.WoodPlanks, false)
	wedgeDir(boat, "Bow", bp + dir * 4.5, Vector3.new(3, 1.2, 2), -dir, C.Wood, MAT.WoodPlanks, false)
end

local function bridge()
	local m = model(F.Landmarks, "WoodBridge")
	local cx, cz = 125, 0
	local width = 12.5
	-- ทางลาด 2 ข้าง + พื้นกลาง (แกน Z)
	wedgeDir(m, "RampN", V(cx, 0.9, cz - 10), Vector3.new(width, 1.8, 6.5), Vector3.new(0, 0, 1), C.WoodLight, MAT.WoodPlanks, true)
	wedgeDir(m, "RampS", V(cx, 0.9, cz + 10), Vector3.new(width, 1.8, 6.5), Vector3.new(0, 0, -1), C.WoodLight, MAT.WoodPlanks, true)
	block(m, "Deck", Vector3.new(width, 0.6, 13.6), CFrame.new(V(cx, 1.5, cz)), C.WoodLight, MAT.WoodPlanks, true)
	for z = -6, 6, 1.5 do
		block(m, "Plank", Vector3.new(width + 0.4, 0.15, 1.2), CFrame.new(V(cx, 1.85, cz + z)), jitter(C.WoodLight, 0.06), MAT.WoodPlanks, false)
	end
	for _, s in ipairs({ -1, 1 }) do
		local x = cx + s * (width / 2 + 0.2)
		for _, z in ipairs({ -12.5, -6.6, 0, 6.6, 12.5 }) do
			local base = if math.abs(z) > 7 then 0.2 else 1.8
			block(m, "Post", Vector3.new(0.6, 3.6, 0.6), CFrame.new(V(x, base + 1.8, cz + z)), C.Wood, MAT.Wood, true)
		end
		block(m, "Rail", Vector3.new(0.45, 0.45, 13.6), CFrame.new(V(x, 4.6, cz)), C.WoodDark, MAT.Wood, true)
		for _, sgn in ipairs({ -1, 1 }) do
			local a = V(x, 4.6, cz + sgn * 6.6)
			local b = V(x, 3.2, cz + sgn * 12.5)
			block(m, "Rail", Vector3.new(0.45, 0.45, (b - a).Magnitude), CFrame.lookAt((a + b) / 2, b), C.WoodDark, MAT.Wood, true)
		end
	end
	lamp(m, V(cx + width / 2 + 1.6, 0, cz + 13.5), Vector3.new(-1, 0, 0))
end

local function hayField()
	local f = model(F.Landmarks, "HayField")
	hayStack(f, V(140, 0, 138), 0.5)
	roundBale(f, V(152, 0, 128), 0.2)
	roundBale(f, V(128, 0, 150), 1.4)
	roundBale(f, V(158, 0, 146), 2.2)
	table.insert(CIRCLES, { c = Vector2.new(144, 140), r = 16 })
	-- บนเนินตะวันออกเฉียงใต้
	local top = 6
	hayStack(f, V(172, top, 182), 1.9)
	roundBale(f, V(162, top, 170), 0.9)
	-- เกวียนไม้
	local cart = model(f, "HayCart")
	local cp = V(118, 0, 132)
	local rot = CFrame.Angles(0, 0.8, 0)
	block(cart, "Bed", Vector3.new(5, 0.6, 8), CFrame.new(cp + Vector3.new(0, 2.4, 0)) * rot, C.Wood, MAT.WoodPlanks, true)
	for _, s in ipairs({ -1, 1 }) do
		block(cart, "Side", Vector3.new(0.4, 1.4, 8), CFrame.new(cp) * rot * CFrame.new(s * 2.4, 3.3, 0), C.WoodLight, MAT.WoodPlanks, true)
		cyl(cart, "Wheel", CFrame.new(cp) * rot * CFrame.new(s * 2.9, 1.7, -1.5) * CFrame.Angles(0, 0, 0), 0.5, 3.4, C.WoodDark, MAT.Wood, true)
	end
	block(cart, "HayLoad", Vector3.new(4.4, 1.8, 6.5), CFrame.new(cp) * rot * CFrame.new(0, 3.6, 0) * CFrame.Angles(0.05, 0, 0.04), C.Hay, MAT.SmoothPlastic, false)
	block(cart, "Handle", Vector3.new(0.35, 0.35, 5), CFrame.new(cp) * rot * CFrame.new(0, 2.2, 6) * CFrame.Angles(0.25, 0, 0), C.WoodDark, MAT.Wood, false)
	table.insert(CIRCLES, { c = Vector2.new(118, 132), r = 7 })
end

-- ============================================================ airship dock
local function signBoard(parent, name: string, cf: CFrame, title: string, sub: string?, promptName: string?, actionText: string?)
	local m = model(parent, name)
	for _, x in ipairs({ -4.85, 4.85 }) do -- [fix] เสาอยู่นอกแผ่นป้าย ไม่บังตัวหนังสือ
		block(m, "Post", Vector3.new(0.7, 7.4, 0.7), cf * CFrame.new(x, 3.7, 0), C.WoodDark, MAT.Wood, true)
	end
	local board = block(m, "Board", Vector3.new(9, 4.2, 0.6), cf * CFrame.new(0, 5.4, 0), C.WoodLight, MAT.WoodPlanks, true)
	pyramid(m, "Cap", (cf * CFrame.new(0, 7.5, 0)).Position, 1.2, 0.8, 0, C.Red, MAT.SmoothPlastic, false)
	m.PrimaryPart = board
	for _, face in ipairs({ Enum.NormalId.Front, Enum.NormalId.Back }) do
		local sg = Instance.new("SurfaceGui")
		sg.Face = face
		sg.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
		sg.PixelsPerStud = 50
		sg.LightInfluence = 0
		sg.Parent = board
		local bg = Instance.new("Frame")
		bg.Size = UDim2.new(1, -16, 1, -16)
		bg.Position = UDim2.fromOffset(8, 8)
		bg.BackgroundColor3 = C.Cream
		bg.Parent = sg
		local c = Instance.new("UICorner"); c.CornerRadius = UDim.new(0, 18); c.Parent = bg
		local s = Instance.new("UIStroke"); s.Color = C.Wood; s.Thickness = 6; s.Parent = bg
		local t = Instance.new("TextLabel")
		t.BackgroundTransparency = 1
		t.Size = UDim2.new(1, -20, if sub then 0.58 else 1, 0)
		t.Position = UDim2.fromOffset(10, 0)
		t.Font = Enum.Font.FredokaOne
		t.TextScaled = true
		t.TextColor3 = Color3.fromRGB(72, 38, 16)
		t.Text = title
		t.Parent = bg
		if sub then
			local st = t:Clone()
			st.Size = UDim2.new(1, -20, 0.36, 0)
			st.Position = UDim2.new(0, 10, 0.6, 0)
			st.TextColor3 = Color3.fromRGB(132, 86, 48)
			st.Text = sub
			st.Parent = bg
		end
	end
	if promptName then
		local pr = Instance.new("ProximityPrompt")
		pr.Name = promptName
		pr.ActionText = actionText or title
		pr.ObjectText = title
		pr.HoldDuration = 0
		pr.MaxActivationDistance = 12
		pr.RequiresLineOfSight = false
		pr.KeyboardKeyCode = Enum.KeyCode.E
		pr.Parent = board
	end
	return m
end

local function airship(parent, cf: CFrame)
	-- เรือเหาะสไตล์ภาพ owner: บอลลูนครีมลายชมพู + เรือไม้ + หัวหมูทอง (หัวเรือหัน +X ของ cf)
	local m = model(parent, "Airship")
	local function at(x, y, z) return cf * CFrame.new(x, y, z) end
	-- ตัวเรือ
	block(m, "Hull", Vector3.new(24, 4.4, 10), at(0, 2.2, 0), C.Wood, MAT.WoodPlanks, true)
	block(m, "Keel", Vector3.new(19, 2.4, 6.6), at(0, -0.9, 0), C.WoodDark, MAT.WoodPlanks, true)
	block(m, "Bow", Vector3.new(7.07, 4.4, 7.07), at(12, 2.2, 0) * CFrame.Angles(0, PI / 4, 0), C.Wood, MAT.WoodPlanks, true)
	block(m, "BowKeel", Vector3.new(4.6, 2.4, 4.6), at(9.6, -0.9, 0) * CFrame.Angles(0, PI / 4, 0), C.WoodDark, MAT.WoodPlanks, true)
	block(m, "Stern", Vector3.new(4, 6.2, 9.4), at(-13, 3.1, 0), C.WoodDark, MAT.WoodPlanks, true)
	block(m, "Deck", Vector3.new(26, 0.4, 9.4), at(-0.5, 4.5, 0), C.WoodLight, MAT.WoodPlanks, true)
	for _, s in ipairs({ -1, 1 }) do
		block(m, "GoldTrim", Vector3.new(24.4, 0.5, 0.4), at(0, 4.7, s * 5.05), C.Gold, MAT.Metal, false)
		block(m, "Band", Vector3.new(0.6, 6.6, 10.4), at(s * 4, 1.3, 0), Color3.fromRGB(120, 124, 130), MAT.Metal, false)
		for x = -10, 10, 2.5 do
			block(m, "Baluster", Vector3.new(0.3, 1.6, 0.3), at(x, 5.5, s * 4.7), C.WoodDark, MAT.Wood, false)
		end
		block(m, "Railing", Vector3.new(22, 0.35, 0.4), at(0, 6.3, s * 4.7), C.WoodDark, MAT.Wood, false)
		cyl(m, "Porthole", at(-4, 2.2, s * 5.05) * CFrame.Angles(0, PI / 2, 0), 0.3, 1.4, C.Gold, MAT.Metal, false)
		-- เครื่องยนต์ใบพัดข้างลำ
		cyl(m, "Engine", at(-1, 1.4, s * 6.2), 4.6, 1.8, C.Wood, MAT.Wood, false)
		cyl(m, "EngineRing", at(-3, 1.4, s * 6.2), 0.5, 2.1, C.Gold, MAT.Metal, false)
		block(m, "Prop", Vector3.new(0.3, 4, 0.7), at(1.5, 1.4, s * 6.2), C.WoodDark, MAT.Wood, false)
	end
	-- หัวหมูทอง
	local hp = at(15.4, 3.4, 0)
	block(m, "PigHead", Vector3.new(2.6, 2.6, 2.8), hp, C.Gold, MAT.Metal, false)
	cyl(m, "PigSnout", hp * CFrame.new(1.6, -0.2, 0), 0.8, 1.6, Color3.fromRGB(244, 190, 70), MAT.Metal, false)
	for _, s in ipairs({ -1, 1 }) do
		wedgeRaw(m, "PigEar", Vector3.new(0.3, 1, 0.9), hp * CFrame.new(-0.2, 1.6, s * 0.9) * CFrame.Angles(0, PI / 2, 0), C.Gold, MAT.Metal, false)
	end
	-- หางหมูม้วนท้ายเรือ
	for i = 0, 3 do
		local a = i * PI / 2
		block(m, "Tail", Vector3.new(0.5, 0.5, 1.1), at(-15.4 - math.cos(a) * 0.6, 4.4 + math.sin(a) * 0.6, 0) * CFrame.Angles(a, 0, 0), C.Pink, MAT.SmoothPlastic, false)
	end
	-- ห้องบังคับ + พวงมาลัย
	block(m, "Cabin", Vector3.new(4, 3, 5), at(-9.5, 6.2, 0), C.WoodLight, MAT.WoodPlanks, false)
	block(m, "CabinWindow", Vector3.new(4.1, 1.4, 3.6), at(-9.5, 6.6, 0), Color3.fromRGB(160, 210, 240), MAT.Glass, false)
	wedgeDir(m, "CabinRoof", (at(-9.5, 8.3, 0)).Position, Vector3.new(5.6, 1.2, 4.6), (cf.RightVector * -1), C.Red, MAT.SmoothPlastic, false)
	cyl(m, "Wheel", at(-6.8, 6.4, 0) * CFrame.Angles(0, 0, 0), 0.3, 2.2, C.WoodDark, MAT.Wood, false)
	-- กล่อง/ถังบนดาดฟ้า
	crate(m, at(4, 5.8, -2.4), 0.9)
	crate(m, at(6.4, 5.8, -2.6) * CFrame.Angles(0, 0.4, 0), 0.8)
	barrel(m, (at(5, 4.7, 2.4)).Position)
	-- บอลลูน
	local bcf = at(-1, 19, 0)
	cyl(m, "Envelope", bcf, 26, 14, C.Cream, MAT.SmoothPlastic, true)
	ball(m, "EnvelopeNose", (bcf * CFrame.new(13, 0, 0)).Position, 14, C.Cream, MAT.SmoothPlastic, true)
	ball(m, "EnvelopeTail", (bcf * CFrame.new(-13, 0, 0)).Position, 14, C.Cream, MAT.SmoothPlastic, true)
	for _, x in ipairs({ -8, -2, 4, 10 }) do
		cyl(m, "Stripe", bcf * CFrame.new(x, 0, 0), 2.4, 14.25, C.Pink, MAT.SmoothPlastic, false)
	end
	for _, x in ipairs({ -5, 7 }) do
		cyl(m, "Strap", bcf * CFrame.new(x, 0, 0), 0.8, 14.4, Color3.fromRGB(150, 98, 56), MAT.SmoothPlastic, false)
	end
	cyl(m, "NoseCap", bcf * CFrame.new(19.6, 0, 0), 1, 2.4, C.Gold, MAT.Metal, false)
	-- ครีบหาง
	for k = 0, 3 do
		local r = CFrame.Angles(k * PI / 2, 0, 0)
		block(m, "Fin", Vector3.new(5, 3.4, 0.4), bcf * CFrame.new(-18, 0, 0) * r * CFrame.new(0, 6.4, 0) * CFrame.Angles(0, 0, -0.3), C.WoodLight, MAT.WoodPlanks, false)
		block(m, "FinEdge", Vector3.new(5.2, 0.45, 0.6), bcf * CFrame.new(-18, 0, 0) * r * CFrame.new(0.5, 8.1, 0) * CFrame.Angles(0, 0, -0.3), C.WoodDark, MAT.Wood, false)
	end
	cyl(m, "TailProp", bcf * CFrame.new(-21.2, 0, 0), 1.4, 1.2, C.Iron, MAT.Metal, false)
	block(m, "TailBlade", Vector3.new(0.3, 5, 0.8), bcf * CFrame.new(-22, 0, 0), C.WoodDark, MAT.Wood, false)
	-- เชือกโยง
	for _, x in ipairs({ -9, 0, 9 }) do
		for _, s in ipairs({ -1, 1 }) do
			local a = (at(x, 4.8, s * 4.7)).Position
			local b = (bcf * CFrame.new(x * 0.9, -6, s * 3.2)).Position
			block(m, "Rope", Vector3.new(0.18, 0.18, (b - a).Magnitude), CFrame.lookAt((a + b) / 2, b), Color3.fromRGB(196, 160, 110), MAT.SmoothPlastic, false)
		end
	end
	-- ตะเกียงใต้บอลลูน
	local lp = (bcf * CFrame.new(2, -8.2, 0)).Position
	local lant = block(m, "Lantern", Vector3.new(1, 1.3, 1), CFrame.new(lp), C.LampGlow, MAT.Neon, false)
	local pl = Instance.new("PointLight"); pl.Color = C.LampGlow; pl.Range = 14; pl.Brightness = 1; pl.Parent = lant
	-- ธงราวหัวเรือ
	local fa = (bcf * CFrame.new(20.4, 0, 0)).Position
	local fb = (at(18.5, 7.5, 0)).Position
	block(m, "Bowsprit", Vector3.new(0.4, 0.4, 7), at(16, 6, 0) * CFrame.Angles(0, PI / 2, 0) * CFrame.Angles(-0.45, 0, 0), C.WoodDark, MAT.Wood, false)
	block(m, "FlagLine", Vector3.new(0.12, 0.12, (fb - fa).Magnitude), CFrame.lookAt((fa + fb) / 2, fb), Color3.fromRGB(196, 160, 110), MAT.SmoothPlastic, false)
	for i = 1, 3 do
		local p = fa:Lerp(fb, i / 4)
		block(m, "Pennant", Vector3.new(1.4, 1.6, 0.12), CFrame.new(p - Vector3.new(0, 0.9, 0)) * cf.Rotation, C.Pink, MAT.SmoothPlastic, false)
	end
	return m
end

local function buildDock()
	local dock = model(MAP, "AirshipDock")
	local f = dock
	local cx, cz = 0, 195
	local padTop = 1.6
	table.insert(RECTS, { -75, 90, 160, 262 })
	-- ลานจอดเรือบิน (ไม้ 8 เหลี่ยม + ขอบหิน + ลายเข็มทิศ)
	local pad = model(f, "AirshipLandingPad")
	polyDisc(pad, "StoneRing", V(cx, padTop - 0.2, cz), 19.5, padTop - 0.2 + 0.5, 8, PI / 8, Color3.fromRGB(196, 190, 178), MAT.Cobblestone, true)
	polyDisc(pad, "Deck", V(cx, padTop, cz), 18, 0.6, 8, PI / 8, C.WoodLight, MAT.WoodPlanks, true)
	polyDisc(pad, "Ring", V(cx, padTop + 0.06, cz), 9, 0.1, 16, 0, C.Cream, MAT.SmoothPlastic, false)
	polyDisc(pad, "RingInner", V(cx, padTop + 0.09, cz), 7.6, 0.1, 16, 0, C.WoodLight, MAT.WoodPlanks, false)
	for k = 0, 3 do
		block(pad, "CompassStar", Vector3.new(1.4, 0.12, 15), CFrame.new(V(cx, padTop + 0.12, cz)) * CFrame.Angles(0, k * PI / 4, 0), if k % 2 == 0 then C.Red else C.Gold, MAT.SmoothPlastic, false)
	end
	-- ขั้นบันไดลงทางเดิน (ด้านเหนือ)
	for i = 1, 3 do
		local hgt = padTop * (4 - i) / 4
		block(pad, "Step", Vector3.new(11, hgt, 1.6), CFrame.new(V(cx, hgt / 2, cz - 18.2 - i * 1.5)), C.WoodLight, MAT.WoodPlanks, true)
	end
	-- จุดเกิด
	local tp = block(dock, "TeleportTarget", Vector3.new(6, 1, 6), CFrame.lookAt(V(cx, padTop + 0.5, cz + 4), V(cx, padTop + 0.5, cz - 10)), C.Gold, MAT.SmoothPlastic, false)
	tp.Transparency = 1
	tp.CanCollide = false
	tp.CanTouch = false
	tp.CanQuery = false
	-- ป้ายไม้ "กลับฟาร์ม"
	signBoard(dock, "ReturnSign", CFrame.lookAt(V(cx - 13, padTop, cz - 8), V(cx - 13, padTop, cz - 20)), "กลับฟาร์ม", "Back to Farm", "ForageReturnPrompt", "วาร์ปกลับฟาร์ม")
	-- โคมไฟรอบลาน
	for _, p in ipairs({ { -14.5, 13 }, { 14.5, 13 }, { -8, -16.5 }, { 8, -16.5 } }) do
		lamp(dock, V(cx + p[1], padTop, cz + p[2]), Vector3.new(-p[1], 0, -p[2]))
	end
	-- รั้วไม้ขาวรอบลาน (ด้านใต้)
	picketFence(dock, V(cx - 26, 0, cz + 24), V(cx + 24, 0, cz + 24))

	-- ซุ้มรับซื้อของป่า (ผ้าใบลายทาง)
	local st = model(dock, "ForageStall")
	local sb = CFrame.lookAt(V(-34, 0, 186), V(-34, 0, 176)) -- หน้าร้านหันไปทางเหนือ (ทางเดิน)
	local counter = block(st, "Counter", Vector3.new(12, 3.4, 3.2), sb * CFrame.new(0, 1.7, 0), C.Wood, MAT.WoodPlanks, true)
	block(st, "CounterTop", Vector3.new(12.6, 0.4, 3.8), sb * CFrame.new(0, 3.6, 0), C.WoodLight, MAT.WoodPlanks, true)
	block(st, "CounterFront", Vector3.new(11, 2, 0.2), sb * CFrame.new(0, 1.8, -1.7), C.Cream, MAT.SmoothPlastic, false)
	for _, x in ipairs({ -6, 6 }) do
		for _, z in ipairs({ -2, 4 }) do
			block(st, "Pole", Vector3.new(0.7, if z < 0 then 9 else 10.5, 0.7), sb * CFrame.new(x, (if z < 0 then 9 else 10.5) / 2, z), C.WoodDark, MAT.Wood, true)
		end
	end
	-- ผ้าใบลายแดง-ครีม ลาดลงด้านหน้า
	local strips = 8
	for i = 0, strips - 1 do
		local x = -6.6 + (i + 0.5) * (13.2 / strips)
		local c = sb * CFrame.new(x, 9.8, 1)
		wedgeDir(st, "Awning", c.Position, Vector3.new(13.2 / strips, 1.6, 7.4), sb.LookVector * -1, if i % 2 == 0 then C.Red else C.Cream, MAT.SmoothPlastic, false)
		block(st, "Valance", Vector3.new(13.2 / strips, 1, 0.2), sb * CFrame.new(x, 8.5, -2.75), if i % 2 == 0 then C.Cream else C.Red, MAT.SmoothPlastic, false)
	end
	-- ชั้นวางสินค้าป่า: ตะกร้าเบอร์รี แครอท โหลน้ำผึ้ง
	local function basket(cf: CFrame, kind: string)
		local b = model(st, "Basket")
		block(b, "Basket", Vector3.new(2.2, 0.9, 1.6), cf, Color3.fromRGB(196, 150, 90), MAT.SmoothPlastic, false)
		for i = 1, 6 do
			local p = (cf * CFrame.new(rr(-0.8, 0.8), 0.6, rr(-0.5, 0.5))).Position
			if kind == "Berry" then
				ball(b, "Berry", p, 0.55, C.Berry, MAT.SmoothPlastic, false)
			elseif kind == "Carrot" then
				block(b, "Carrot", Vector3.new(0.4, 0.4, 1.2), CFrame.new(p) * CFrame.Angles(0, rr(0, PI), 0.1), C.Carrot, MAT.SmoothPlastic, false)
			end
		end
	end
	basket(sb * CFrame.new(-3.8, 4.25, 0), "Berry")
	basket(sb * CFrame.new(-1, 4.25, 0.2), "Carrot")
	for i = 0, 2 do
		local jp = (sb * CFrame.new(2 + i * 1.2, 3.8, 0)).Position
		vcyl(st, "HoneyJar", jp, 1.2, 0.9, C.Honey, MAT.Glass, false)
		vcyl(st, "JarLid", jp + Vector3.new(0, 1.2, 0), 0.25, 0.95, Color3.fromRGB(220, 90, 70), MAT.SmoothPlastic, false)
	end
	crate(st, sb * CFrame.new(-4, 1, 3), 1)
	crate(st, sb * CFrame.new(3.4, 1, 3.2) * CFrame.Angles(0, 0.3, 0), 0.9)
	barrel(st, (sb * CFrame.new(7.4, 0, -1.6)).Position)
	local pr = Instance.new("ProximityPrompt")
	pr.Name = "ForageShopPrompt"
	pr.ActionText = "ขายของป่า"
	pr.ObjectText = "ร้านรับซื้อของป่า"
	pr.HoldDuration = 0
	pr.MaxActivationDistance = 12
	pr.RequiresLineOfSight = false
	pr.KeyboardKeyCode = Enum.KeyCode.E
	pr.Parent = counter
	signBoard(st, "StallSign", sb * CFrame.new(0, 7.6, -2.9), "ร้านรับซื้อของป่า", "Forage Buyer", nil, nil)
	-- ย้ายป้ายร้านให้ลอยบนผ้าใบ (ไม่มีเสา)
	for _, d in ipairs(st.StallSign:GetChildren()) do
		if d.Name == "Post" then d:Destroy() end
	end

	-- แท่นจอดเรือบิน + บันไดขึ้น (ฝั่งตะวันออก)
	local moor = model(dock, "MooringDeck")
	local mx, mz, mTop = 48, 198, 6.2
	block(moor, "Deck", Vector3.new(34, 0.8, 18), CFrame.new(V(mx, mTop - 0.4, mz)), C.WoodLight, MAT.WoodPlanks, true)
	for _, x in ipairs({ -16, -8, 0, 8, 16 }) do
		for _, z in ipairs({ -8.4, 8.4 }) do
			vcyl(moor, "Stilt", V(mx + x, -0.5, mz + z), mTop, 1, C.WoodDark, MAT.Wood, true)
		end
	end
	for _, z in ipairs({ -8.8, 8.8 }) do
		block(moor, "Rail", Vector3.new(34, 0.4, 0.4), CFrame.new(V(mx, mTop + 2.6, mz + z)), C.WoodDark, MAT.Wood, true)
		for x = -16, 16, 4 do
			block(moor, "RailPost", Vector3.new(0.45, 2.8, 0.45), CFrame.new(V(mx + x, mTop + 1.4, mz + z)), C.WoodDark, MAT.Wood, true)
		end
	end
	-- บันไดจากลานขึ้นแท่น (ปีนไป +X)
	stairs(moor, V(mx - 17 - 12, padTop, mz), Vector3.new(1, 0, 0), mTop - padTop, 12, 6, 8, C.WoodLight)
	-- หลักผูกเชือก + ขดเชือก
	for _, x in ipairs({ -12, 12 }) do
		vcyl(moor, "Bollard", V(mx + x, mTop, mz + 7), 1.6, 1.1, C.Iron, MAT.Metal, true)
	end
	vcyl(moor, "RopeCoil", V(mx + 4, mTop, mz - 6.4), 0.6, 2.2, Color3.fromRGB(196, 160, 110), MAT.SmoothPlastic, false)
	crate(moor, CFrame.new(V(mx + 12, mTop + 1, mz - 5.5)), 1)
	barrel(moor, V(mx + 14.5, mTop, mz - 3))
	-- เรือบินลอยจอดเหนือแท่น
	local ship = airship(dock, CFrame.new(V(mx + 1, mTop + 4.6, mz)))
	-- ไม้พาดขึ้นเรือ
	block(dock, "Gangway", Vector3.new(3, 0.4, 6), CFrame.new(V(mx - 2, mTop + 2.6, mz - 7.5)) * CFrame.Angles(math.rad(-26), 0, 0), C.WoodLight, MAT.WoodPlanks, true)
	local _ = ship
	-- ลมกระพือ: เชือกจากเรือถึงหลัก
	for _, x in ipairs({ -12, 12 }) do
		local a = V(mx + x, mTop + 1.5, mz + 7)
		local b = V(mx + x * 0.8, mTop + 7, mz + 4.6)
		block(dock, "MooringRope", Vector3.new(0.2, 0.2, (b - a).Magnitude), CFrame.lookAt((a + b) / 2, b), Color3.fromRGB(196, 160, 110), MAT.SmoothPlastic, false)
	end
	return dock
end

-- ============================================================ forage nodes
local NODE_DEFS = {
	BerryBush = { Name = "Wild Berry Bush", Cooldown = 60, Spots = {
		{ -30, 140 }, { 95, 95 }, { -115, 78 }, { 60, -120 }, { -140, -70 }, { 215, 60 },
		{ -230, 120 }, { 125, -150 }, { -60, -215 }, { 42, 30 }, { 230, -200 },
	} },
	CarrotPatch = { Name = "Wild Carrot Patch", Cooldown = 60, Spots = {
		{ -170, -8 }, { -206, 6 }, { -188, -8 }, { -215, -17 }, { -140, 40 }, { 20, 150 },
		{ 140, 60 }, { -90, -130 }, { 100, -190 }, { -235, -210 }, { 235, 200 },
	} },
	HoneyHive = { Name = "Wild Honey Hive", Cooldown = 60, Spots = {
		{ -75, 175 }, { 100, 170 }, { 205, -110 }, { -215, 60 }, { -120, -205 }, { 60, -232 },
		{ 225, 125 }, { -25, -95 }, { 175, -180 }, { -210, 205 }, { 85, -40 },
	} },
	GoldenBerryBush = { Name = "Golden Berry Bush", Cooldown = 300, Spots = {
		{ 0, -27 },      -- หลังกังหันลม (ซ่อนหลังพุ่มไม้)
		{ -182, -180 },  -- ยอดเนินสูงสุด (SecretHill)
	} },
}

local function berryBushModel(m: Model, pos: Vector3, golden: boolean): BasePart
	local base = CFrame.new(pos) * CFrame.Angles(0, rr(0, 2 * PI), 0)
	local leaf = if golden then Color3.fromRGB(118, 176, 62) else C.Bush
	local core = block(m, "Core", Vector3.new(4.2, 3.2, 4.2), base * CFrame.new(0, 1.7, 0) * CFrame.Angles(0, PI / 4, 0), jitter(leaf, 0.04), MAT.SmoothPlastic, false)
	for _, l in ipairs({ { 1.9, 1.4, 0.6, 3.1 }, { -1.8, 1.5, 1.0, 3.0 }, { 0.4, 1.3, -2.0, 3.0 }, { -0.6, 2.9, -0.4, 2.6 }, { 1.1, 2.7, 1.2, 2.3 } }) do
		block(m, "Leaves", Vector3.new(l[4], l[4] * 0.8, l[4]), base * CFrame.new(l[1], l[2], l[3]) * CFrame.Angles(rr(-0.3, 0.3), rr(0, 2 * PI), rr(-0.3, 0.3)), jitter(leaf, 0.08), MAT.SmoothPlastic, false)
	end
	for i = 1, 13 do
		local a = i * 2 * PI / 13 + rr(-0.2, 0.2)
		local hgt = rr(1.2, 3.6)
		local r = 2.7 + rr(0, 0.5) - math.max(0, hgt - 3) * 0.8
		local p = (base * CFrame.new(math.cos(a) * r, hgt, math.sin(a) * r)).Position
		ball(m, "Berry", p, if golden then 0.95 else 0.8, if golden then C.Gold else jitter(C.Berry, 0.05), if golden then MAT.Neon else MAT.SmoothPlastic, false)
	end
	if golden then
		local light = Instance.new("PointLight")
		light.Color = C.Gold; light.Range = 12; light.Brightness = 1.2; light.Shadows = false
		light.Parent = core
		local pe = Instance.new("ParticleEmitter")
		pe.Name = "GoldGlitter"
		pe.Color = ColorSequence.new(Color3.fromRGB(255, 226, 120))
		pe.LightEmission = 1
		pe.Rate = 5
		pe.Lifetime = NumberRange.new(1, 1.6)
		pe.Speed = NumberRange.new(0.6, 1.4)
		pe.SpreadAngle = Vector2.new(180, 180)
		pe.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.35), NumberSequenceKeypoint.new(1, 0) })
		pe.Parent = core
	end
	return core
end

local function carrotPatchModel(m: Model, pos: Vector3): BasePart
	local base = CFrame.new(pos) * CFrame.Angles(0, rr(0, 2 * PI), 0)
	local soil = block(m, "Soil", Vector3.new(5.2, 0.8, 4.2), base * CFrame.new(0, 0.3, 0), jitter(C.Dirt, 0.04), MAT.Ground, false)
	block(m, "SoilMound", Vector3.new(3.6, 0.6, 3), base * CFrame.new(0.3, 0.65, -0.2) * CFrame.Angles(0, 0.5, 0), jitter(C.DirtDark, 0.04), MAT.Ground, false)
	for i, c in ipairs({ { -1.5, -1 }, { 0.2, -1.2 }, { 1.6, -0.4 }, { -0.8, 0.9 }, { 1, 1.2 } }) do
		local cp = base * CFrame.new(c[1], 0.9, c[2])
		block(m, "Carrot", Vector3.new(0.75, 0.9, 0.75), cp * CFrame.Angles(0, PI / 4 + i, rr(-0.1, 0.1)), C.Carrot, MAT.SmoothPlastic, false)
		for k = 0, 2 do
			local a = k * 2 * PI / 3 + i
			block(m, "Leaf", Vector3.new(0.16, 1.7, 0.55), cp * CFrame.new(math.cos(a) * 0.15, 1.2, math.sin(a) * 0.15) * CFrame.Angles(0, -a, 0) * CFrame.Angles(0, 0, 0.32), jitter(C.Leaf, 0.06), MAT.SmoothPlastic, false)
		end
	end
	-- หญ้ารอบกอ
	for i = 1, 3 do
		local a = rr(0, 2 * PI)
		grassTuft(m, (base * CFrame.new(math.cos(a) * 2.6, 0, math.sin(a) * 2.2)).Position)
	end
	return soil
end

local function honeyHiveModel(m: Model, pos: Vector3): BasePart
	local yaw = rr(0, 2 * PI)
	local base = CFrame.new(pos) * CFrame.Angles(0, yaw, 0)
	local stump = vcyl(m, "Stump", pos - Vector3.new(0, 0.3, 0), 3.5, 4.2, C.Bark, MAT.Wood, false)
	vcyl(m, "StumpTop", pos + Vector3.new(0, 3.18, 0), 0.1, 3.8, C.StumpTop, MAT.Wood, false)
	for k = 0, 3 do
		local o = (base * CFrame.Angles(0, k * PI / 2 + 0.4, 0)).LookVector
		wedgeDir(m, "Root", pos + o * 2.5 + Vector3.new(0, 0.6, 0), Vector3.new(1.1, 1.3, 1.8), -o, C.Bark, MAT.Wood, false)
	end
	-- เห็ดหิ้งข้างตอ
	block(m, "Fungus", Vector3.new(1.4, 0.3, 0.8), base * CFrame.new(0, 1.6, -2.2), Color3.fromRGB(230, 200, 150), MAT.SmoothPlastic, false)
	-- รังผึ้งซ้อนชั้น
	local y = 3.2
	for i, s in ipairs({ { 3.4, 0.9 }, { 3.0, 0.9 }, { 2.4, 0.8 }, { 1.4, 0.6 } }) do
		vcyl(m, "Hive", pos + Vector3.new(0, y, 0), s[2], s[1], if i % 2 == 1 then C.Honey else C.HoneyDark, MAT.SmoothPlastic, false)
		y += s[2]
	end
	block(m, "HiveDoor", Vector3.new(0.9, 0.6, 0.4), base * CFrame.new(0, 3.7, -1.55), Color3.fromRGB(70, 44, 20), MAT.SmoothPlastic, false)
	for _, d in ipairs({ { 1.1, -1.2 }, { -1.3, -0.9 } }) do
		block(m, "HoneyDrip", Vector3.new(0.4, 1.1, 0.4), base * CFrame.new(d[1], 2.9, d[2] - 0.6), Color3.fromRGB(255, 176, 36), MAT.Glass, false)
	end
	-- ผึ้งตัวจิ๋ว
	for i = 1, 3 do
		local a = i * 2.1
		local bp = base * CFrame.new(math.cos(a) * 2.6, 5 + i * 0.4, math.sin(a) * 2.6) * CFrame.Angles(0, a, 0)
		block(m, "Bee", Vector3.new(0.4, 0.36, 0.6), bp, Color3.fromRGB(255, 206, 40), MAT.SmoothPlastic, false)
		block(m, "BeeStripe", Vector3.new(0.42, 0.38, 0.14), bp, Color3.fromRGB(40, 30, 20), MAT.SmoothPlastic, false)
		block(m, "BeeWings", Vector3.new(0.9, 0.06, 0.3), bp * CFrame.new(0, 0.22, 0), Color3.fromRGB(235, 245, 255), MAT.Glass, false)
	end
	return stump
end

local function buildNodes()
	local f = F.Nodes
	local count = 0
	for _, nodeType in ipairs({ "BerryBush", "CarrotPatch", "HoneyHive", "GoldenBerryBush" }) do
		local def = NODE_DEFS[nodeType]
		for i, s in ipairs(def.Spots) do
			local m = Instance.new("Model")
			m.Name = def.Name
			local pos = G(s[1], s[2])
			local primary
			if nodeType == "BerryBush" then primary = berryBushModel(m, pos, false)
			elseif nodeType == "GoldenBerryBush" then primary = berryBushModel(m, pos, true)
			elseif nodeType == "CarrotPatch" then primary = carrotPatchModel(m, pos)
			else primary = honeyHiveModel(m, pos) end
			m.PrimaryPart = primary
			m:SetAttribute("NodeType", nodeType)
			m:SetAttribute("Cooldown", def.Cooldown)
			m:SetAttribute("ZoneId", M.ZoneId)
			m:SetAttribute("NodeId", ("%s_%s_%02d"):format(M.ZoneId, nodeType, i))
			if nodeType == "GoldenBerryBush" then m:SetAttribute("Secret", true) end
			m.Parent = f
			CollectionService:AddTag(m, M.NodeTag)
			count += 1
		end
	end
	return count
end

-- ============================================================ scatter
local function buildForest()
	local f = F.Forest
	local n = 0
	for _, row in ipairs({ { 232, 15, 7, 24, 34 }, { 254, 17, 7, 30, 44 } }) do
		for _, p in ipairs(squareRing(row[1], row[2], row[3])) do
			if not blocked(p.X, p.Y, 3, true) then
				pine(f, V(p.X, 0, p.Y), rr(row[4], row[5]), row[1] < 250)
				n += 1
			end
		end
	end
	-- ป่าย่อม/ต้นสนกระจายในทุ่ง
	local tries = 0
	local inner = 0
	while inner < 42 and tries < 600 do
		tries += 1
		local x, z = rr(-228, 228), rr(-228, 228)
		local metric = math.max(math.abs(x), math.abs(z))
		if metric > 150 and not blocked(x, z, 7, true) then
			pine(f, V(x, 0, z), rr(18, 30), true)
			inner += 1
		end
	end
	-- กลุ่มต้นสนตรงจุดสำคัญ (บังจุดลับ)
	for _, p in ipairs({ { -228, -238 }, { -240, -190 }, { -205, -232 }, { 28, -26 }, { -26, -24 } }) do
		if p[1] == 28 or p[1] == -26 then
			pine(f, G(p[1], p[2]), rr(16, 20), true)
		else
			pine(f, V(p[1], 0, p[2]), rr(28, 36), true)
		end
	end
	return n + inner
end

local function buildDecor()
	local f = F.Decor
	local placed = { tuft = 0, flower = 0, rock = 0, bush = 0 }
	local function try(kind: string, target: number, pad: number, fn)
		local tries = 0
		while placed[kind] < target and tries < target * 8 do
			tries += 1
			local x, z = rr(-240, 240), rr(-240, 240)
			if not blocked(x, z, pad, false) then
				fn(G(x, z), x, z)
				placed[kind] += 1
			end
		end
	end
	try("tuft", 360, 0.5, function(p) grassTuft(f, p) end)
	try("flower", 240, 0.5, function(p, x, z)
		flower(f, p)
		if rng:NextNumber() < 0.5 then flower(f, p + Vector3.new(rr(-1.5, 1.5), 0, rr(-1.5, 1.5))) end
		local _ = x; local _ = z
	end)
	try("bush", 45, 2, function(p) bush(f, p, rr(0.9, 1.4)) end)
	try("rock", 50, 2, function(p) rock(f, p, rr(1, 2.2), false) end)
	-- หินก้อนใหญ่ (ชนได้)
	for _, p in ipairs({ { -100, -40 }, { 60, 80 }, { -150, 110 }, { 200, -150 }, { -30, -190 }, { 210, 20 } }) do
		if not blocked(p[1], p[2], 3, false) then rock(F.Landmarks, G(p[1], p[2]), rr(4, 6), true) end
	end
	-- เมฆลอย
	for i = 1, 12 do
		local a = i * 2 * PI / 12 + rr(-0.2, 0.2)
		local r = rr(260, 420)
		local c = V(math.cos(a) * r, rr(170, 230), math.sin(a) * r)
		local cm = model(F.Sky, "Cloud")
		for k = 1, 5 do
			local d = rr(14, 26)
			local p = ball(cm, "Puff", c + Vector3.new(rr(-18, 18), rr(-3, 5), rr(-8, 8)), d, Color3.fromRGB(255, 255, 255), MAT.SmoothPlastic, false)
			p.CastShadow = false
		end
	end
	-- ป้ายไม้ทางแยกบนเนินลับ + ม้านั่งชมวิว
	local top = 36
	local bm = model(F.Landmarks, "LookoutBench")
	local bp = V(-174, top, -170)
	block(bm, "Seat", Vector3.new(5, 0.4, 1.6), CFrame.new(bp + Vector3.new(0, 1.6, 0)) * CFrame.Angles(0, PI / 4, 0), C.WoodLight, MAT.WoodPlanks, true)
	for _, x in ipairs({ -2, 2 }) do
		block(bm, "Leg", Vector3.new(0.35, 1.5, 1.4), CFrame.new(bp) * CFrame.Angles(0, PI / 4, 0) * CFrame.new(x, 0.75, 0), C.WoodDark, MAT.Wood, true)
	end
	lamp(bm, V(-170, top, -184), Vector3.new(-1, 0, 0))
	return placed
end

local function buildLamps()
	local f = F.Lamps
	for i, p in ipairs(RING) do
		if i > 2 and i % 2 == 1 then
			local out = Vector3.new(p.X, 0, p.Y).Unit
			local pos = V(p.X, 0, p.Y) + out * 8.5
			lamp(f, pos, -out)
		end
	end
	for _, z in ipairs({ 150, 100, 70 }) do
		lamp(f, V(8.5, 0, z), Vector3.new(-1, 0, 0))
		lamp(f, V(-8.5, 0, z), Vector3.new(1, 0, 0))
	end
	lamp(f, V(-151, 0, 8.5), Vector3.new(0, 0, -1))
end

-- ============================================================ build
function M.Build()
	local t0 = os.clock()
	rng = Random.new(M.Seed)
	stats.parts = 0
	table.clear(SEGS); table.clear(STREAM); table.clear(CIRCLES); table.clear(RECTS); table.clear(NODE_SPOTS)
	calibrate()

	local old = workspace:FindFirstChild(M.MapName)
	if old then old:Destroy() end
	MAP = Instance.new("Model")
	MAP.Name = M.MapName
	MAP.WorldPivot = CFrame.new(O)
	MAP:SetAttribute("ForageZoneId", M.ZoneId)
	MAP:SetAttribute("BuiltBy", "BuildForageMap_Meadow 2026-12-19")
	MAP.Parent = workspace
	for _, n in ipairs({ "Ground", "Hills", "Paths", "Mountains", "Forest", "Landmarks", "Lamps", "Decor", "Sky" }) do
		F[n] = folder(MAP, n)
	end
	F.Walls = folder(MAP, "InvisibleWalls")
	F.Nodes = folder(MAP, "ForageNodes")

	groundParams = RaycastParams.new()
	groundParams.FilterType = Enum.RaycastFilterType.Include
	groundParams.FilterDescendantsInstances = { F.Ground, F.Hills, F.Paths, F.Landmarks }

	for _, d in pairs(NODE_DEFS) do
		for _, s in ipairs(d.Spots) do table.insert(NODE_SPOTS, Vector2.new(s[1], s[2])) end
	end

	buildGround()
	buildHills()
	buildPaths()
	buildWalls()
	windmill()
	farmPlots()
	pondAndStream()
	bridge()
	hayField()
	buildDock()
	buildLamps()
	local nodes = buildNodes()
	buildMountains()
	local trees = buildForest()
	local decor = buildDecor()

	local msg = ("[ForageMap] %s built: %d parts, %d nodes, %d trees, decor tuft=%d flower=%d bush=%d rock=%d (%.1fs)"):format(
		M.MapName, stats.parts, nodes, trees, decor.tuft, decor.flower, decor.bush, decor.rock, os.clock() - t0)
	print(msg)
	return MAP, msg
end

-- ตรวจสอบกฎของแมพ (ใช้หลัง Build หรือก่อน Save)
function M.Validate(): { string }
	local issues = {}
	local map = workspace:FindFirstChild(M.MapName)
	if not map then return { "map missing" } end
	local dock = map:FindFirstChild("AirshipDock")
	if not (dock and dock:FindFirstChild("TeleportTarget")) then table.insert(issues, "TeleportTarget missing") end
	local nodes = map:FindFirstChild("ForageNodes")
	local n = 0
	for _, m in ipairs(nodes and nodes:GetChildren() or {}) do
		n += 1
		if not m:IsA("Model") or not m.PrimaryPart then table.insert(issues, m.Name .. " no PrimaryPart") end
		if not CollectionService:HasTag(m, M.NodeTag) then table.insert(issues, m.Name .. " no tag") end
		if typeof(m:GetAttribute("NodeType")) ~= "string" or typeof(m:GetAttribute("Cooldown")) ~= "number" then table.insert(issues, m.Name .. " attrs") end
	end
	if n < 25 or n > 35 then table.insert(issues, "node count " .. n) end
	for _, d in ipairs(map:GetDescendants()) do
		if d:IsA("BasePart") and not d.Anchored then table.insert(issues, "unanchored " .. d:GetFullName()) end
	end
	local walls = 0
	for _, w in ipairs(map.InvisibleWalls:GetChildren()) do
		if w.Name == "InvisibleWall" and w.Transparency == 1 and w.CanCollide and w.Anchored then walls += 1 end
	end
	if walls ~= 4 then table.insert(issues, "walls " .. walls) end
	print("[ForageMap] Validate:", n, "nodes,", #issues, "issues")
	for _, s in ipairs(issues) do warn("  -", s) end
	return issues
end

return M
