--!nonstrict
--[[ [Forage 2026-12-19] BuildForageZones   (Studio path: ServerScriptService.World.BuildForageZones — ModuleScript)
  สร้างโลกของระบบหาของป่าใน "แมพเดิม" (รันใน Command Bar ตอน Edit แล้ว Save place):
      require(game.ServerScriptService.World.BuildForageZones).All()
  - workspace.World.ForageZones.<ZoneId> : เกาะลอยฟ้า 4 เกาะ (ตาม ForageConfig.Zones[i].Center)
      Ground / Cliff / กำแพงล่องหนกันตก / ของตกแต่งตามธีม / WarpArrival / ReturnPad (ProximityPrompt "ForageReturnPrompt")
      จุดเก็บ ForageNode (Model, tag "ForageNode", Attributes NodeType/Cooldown/NodeId/ZoneId)
  - workspace.World.ForageZones.AirshipWarp : [2026-12-20] จุดวาร์ปหาของป่าอยู่ที่เรือเหาะ WarpAirship ใน World
      (Part ล่องหน "ForageWarpAnchor" ตีนบันไดเรือ + ProximityPrompt "ForageWarpPrompt") — ป้ายวาร์ป Part เดิมเลิกใช้
  - workspace.World.ForageZones.Hub : ร้านรับซื้อ (ProximityPrompt "ForageShopPrompt")
      วางข้าง CommunityPlaza (ปรับ HubOffset ได้)
  ทุกชิ้นเป็นงานบล็อก placeholder — owner จะส่งโมเดล/รูปจริงมาแทนทีหลัง (แทนที่ทั้ง Model ได้ ขอแค่คง tag + attributes)
  ห้าม emoji ในป้าย
]]
local CollectionService = game:GetService("CollectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Config = require(ReplicatedStorage.Shared.Config.ForageConfig)

local Builder = {}

-- จุดวาง Hub เทียบกับ CommunityPlaza (studs) — ปรับได้ถ้าชนของในลาน
Builder.HubOffset = Vector3.new(52, 0, -40) -- ตรวจใน Studio แล้ว: บนลานหญ้า VillageGreen ไม่ชนต้นไม้/อาคาร

local WOOD = Color3.fromRGB(132, 74, 34)
local CREAM = Color3.fromRGB(255, 246, 224)
local DARK = Color3.fromRGB(72, 38, 16)

local function part(props: { [string]: any }, parent: Instance): BasePart
	local p: BasePart
	if props.Wedge then
		p = Instance.new("WedgePart")
	else
		p = Instance.new("Part")
	end
	p.Anchored = true
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	for k, v in pairs(props) do
		if k ~= "Wedge" then (p :: any)[k] = v end
	end
	p.Parent = parent
	return p
end

local function cyl(parent: Instance, name: string, center: Vector3, radius: number, height: number, color: Color3, material: Enum.Material?): BasePart
	return part({
		Name = name, Shape = Enum.PartType.Cylinder, Size = Vector3.new(height, radius * 2, radius * 2),
		CFrame = CFrame.new(center) * CFrame.Angles(0, 0, math.rad(90)), Color = color,
		Material = material or Enum.Material.SmoothPlastic,
	}, parent)
end

local function ball(parent: Instance, name: string, center: Vector3, d: number, color: Color3, material: Enum.Material?): BasePart
	return part({ Name = name, Shape = Enum.PartType.Ball, Size = Vector3.new(d, d, d), CFrame = CFrame.new(center), Color = color, Material = material or Enum.Material.SmoothPlastic }, parent)
end

local function sign(parent: Instance, name: string, cf: CFrame, title: string, sub: string?, promptName: string?, actionText: string?): Model
	local m = Instance.new("Model")
	m.Name = name
	m.Parent = parent
	local post = part({ Name = "Post", Size = Vector3.new(0.8, 7, 0.8), CFrame = cf * CFrame.new(0, 3.5, 0), Color = WOOD, Material = Enum.Material.Wood }, m)
	local board = part({ Name = "Board", Size = Vector3.new(9, 4.2, 0.6), CFrame = cf * CFrame.new(0, 7.6, 0), Color = Color3.fromRGB(196, 140, 84), Material = Enum.Material.Wood }, m)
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
		bg.BackgroundColor3 = CREAM
		bg.Parent = sg
		local c = Instance.new("UICorner"); c.CornerRadius = UDim.new(0, 18); c.Parent = bg
		local s = Instance.new("UIStroke"); s.Color = WOOD; s.Thickness = 6; s.Parent = bg
		local t = Instance.new("TextLabel")
		t.BackgroundTransparency = 1
		t.Size = UDim2.new(1, -20, if sub then 0.58 else 1, 0)
		t.Position = UDim2.fromOffset(10, 0)
		t.Font = Enum.Font.FredokaOne
		t.TextScaled = true
		t.TextColor3 = DARK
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
		pr.MaxActivationDistance = 14
		pr.RequiresLineOfSight = false
		pr.Parent = board
	end
	local _ = post
	return m
end

-- ------------------------------------------------------------ node models (placeholder blocks)
local NODE_BUILDERS: { [string]: (Model, CFrame) -> () } = {}

NODE_BUILDERS.BerryBush = function(m, cf)
	ball(m, "Bush", (cf * CFrame.new(0, 2.2, 0)).Position, 5, Color3.fromRGB(70, 150, 70), Enum.Material.Grass)
	for i = 1, 7 do
		local a = i / 7 * math.pi * 2
		ball(m, "Berry", (cf * CFrame.new(math.cos(a) * 2.3, 2.4 + math.sin(i) * 0.8, math.sin(a) * 2.3)).Position, 0.8, Color3.fromRGB(220, 40, 64))
	end
end
NODE_BUILDERS.CarrotPatch = function(m, cf)
	part({ Name = "Soil", Size = Vector3.new(5, 0.6, 5), CFrame = cf * CFrame.new(0, 0.3, 0), Color = Color3.fromRGB(120, 84, 52), Material = Enum.Material.Ground }, m)
	for i = -1, 1 do
		for j = -1, 1, 2 do
			local p = cf * CFrame.new(i * 1.5, 0.9, j * 1)
			part({ Name = "Carrot", Size = Vector3.new(0.7, 0.9, 0.7), CFrame = p, Color = Color3.fromRGB(246, 132, 40) }, m)
			part({ Name = "Leaf", Size = Vector3.new(0.3, 1.4, 0.3), CFrame = p * CFrame.new(0, 1.1, 0), Color = Color3.fromRGB(90, 180, 70) }, m)
		end
	end
end
NODE_BUILDERS.FallenHive = function(m, cf)
	part({ Name = "Log", Shape = Enum.PartType.Cylinder, Size = Vector3.new(4, 1.6, 1.6), CFrame = cf * CFrame.new(0, 0.8, 0), Color = Color3.fromRGB(120, 80, 50), Material = Enum.Material.Wood }, m)
	ball(m, "Hive", (cf * CFrame.new(0.4, 2.1, 0)).Position, 2.4, Color3.fromRGB(246, 190, 60))
end
NODE_BUILDERS.MushroomLog = function(m, cf)
	part({ Name = "Log", Shape = Enum.PartType.Cylinder, Size = Vector3.new(6, 2, 2), CFrame = cf * CFrame.new(0, 1, 0), Color = Color3.fromRGB(104, 76, 52), Material = Enum.Material.Wood }, m)
	for i = -1, 1 do
		local p = cf * CFrame.new(i * 1.6, 2.2, 0)
		part({ Name = "Stem", Size = Vector3.new(0.4, 0.8, 0.4), CFrame = p, Color = Color3.fromRGB(240, 230, 214) }, m)
		part({ Name = "Cap", Shape = Enum.PartType.Cylinder, Size = Vector3.new(0.4, 1.4, 1.4), CFrame = p * CFrame.new(0, 0.5, 0) * CFrame.Angles(0, 0, math.rad(90)), Color = Color3.fromRGB(250, 244, 236) }, m)
	end
end
NODE_BUILDERS.TreeRoot = function(m, cf)
	cyl(m, "Stump", (cf * CFrame.new(0, 1.5, 0)).Position, 2.2, 3, Color3.fromRGB(110, 78, 50), Enum.Material.Wood)
	for i = 1, 4 do
		local a = i / 4 * math.pi * 2
		part({ Name = "Root", Size = Vector3.new(0.8, 0.8, 3), CFrame = cf * CFrame.Angles(0, a, 0) * CFrame.new(0, 0.4, 2.6), Color = Color3.fromRGB(110, 78, 50), Material = Enum.Material.Wood }, m)
	end
	ball(m, "Acorn", (cf * CFrame.new(1.4, 0.5, 1.4)).Position, 0.8, Color3.fromRGB(176, 112, 56))
end
NODE_BUILDERS.WaterPlant = function(m, cf)
	cyl(m, "Pad", (cf * CFrame.new(0, 0.2, 0)).Position, 2.4, 0.3, Color3.fromRGB(92, 196, 132))
	for i = 1, 5 do
		local a = i / 5 * math.pi * 2
		part({ Name = "Reed", Size = Vector3.new(0.3, 3, 0.3), CFrame = cf * CFrame.new(math.cos(a) * 1.6, 1.5, math.sin(a) * 1.6), Color = Color3.fromRGB(70, 160, 110) }, m)
	end
end
NODE_BUILDERS.DewCrystal = function(m, cf)
	for i = 1, 4 do
		local a = i / 4 * math.pi * 2
		part({ Name = "Crystal", Size = Vector3.new(1, 3 + i * 0.4, 1), CFrame = cf * CFrame.new(math.cos(a), 1.8, math.sin(a)) * CFrame.Angles(math.rad(12), a, math.rad(10)),
			Color = Color3.fromRGB(150, 214, 255), Material = Enum.Material.Glass, Transparency = 0.15 }, m)
	end
end
NODE_BUILDERS.GlowBush = function(m, cf)
	ball(m, "Bush", (cf * CFrame.new(0, 2, 0)).Position, 4.4, Color3.fromRGB(220, 110, 60), Enum.Material.Grass)
	for i = 1, 5 do
		local a = i / 5 * math.pi * 2
		ball(m, "Chili", (cf * CFrame.new(math.cos(a) * 2, 2.3, math.sin(a) * 2)).Position, 0.8, Color3.fromRGB(255, 70, 40), Enum.Material.Neon)
	end
end
NODE_BUILDERS.MysticFlower = function(m, cf)
	part({ Name = "Stem", Size = Vector3.new(0.4, 3, 0.4), CFrame = cf * CFrame.new(0, 1.5, 0), Color = Color3.fromRGB(90, 170, 90) }, m)
	for i = 1, 6 do
		local a = i / 6 * math.pi * 2
		ball(m, "Petal", (cf * CFrame.new(math.cos(a) * 0.9, 3.2, math.sin(a) * 0.9)).Position, 1, Color3.fromRGB(255, 180, 200))
	end
	ball(m, "Core", (cf * CFrame.new(0, 3.2, 0)).Position, 0.9, Color3.fromRGB(255, 220, 90), Enum.Material.Neon)
end

local function buildNode(parent: Instance, zone: any, nodeType: string, index: number, cf: CFrame): Model
	local m = Instance.new("Model")
	m.Name = nodeType .. "_" .. index
	m.Parent = parent
	local b = NODE_BUILDERS[nodeType]
	if b then b(m, cf) end
	local hit = part({ Name = "Hit", Size = Vector3.new(5, 4, 5), CFrame = cf * CFrame.new(0, 2, 0), Transparency = 1, CanCollide = false }, m)
	m.PrimaryPart = hit
	for _, d in ipairs(m:GetDescendants()) do
		if d:IsA("BasePart") and d ~= hit then d.CanCollide = false end
	end
	m:SetAttribute("NodeType", nodeType)
	m:SetAttribute("Cooldown", zone.Cooldown)
	m:SetAttribute("ZoneId", zone.Id)
	m:SetAttribute("NodeId", zone.Id .. "_" .. nodeType .. "_" .. index)
	CollectionService:AddTag(m, Config.NodeTag)
	return m
end

-- ------------------------------------------------------------ decor per theme
local function decorate(m: Model, zone: any, rng: Random)
	local c: Vector3 = zone.Center
	local R = Config.IslandRadius
	local deco = Instance.new("Folder")
	deco.Name = "Decor"
	deco.Parent = m
	local function spot(minR: number, maxR: number): Vector3
		local a = rng:NextNumber(0, math.pi * 2)
		local r = rng:NextNumber(minR, maxR)
		return c + Vector3.new(math.cos(a) * r, 0, math.sin(a) * r)
	end
	if zone.Id == "Meadow" then
		for _ = 1, 10 do
			local p = spot(40, R - 12)
			cyl(deco, "Trunk", p + Vector3.new(0, 4, 0), 1, 8, Color3.fromRGB(130, 90, 56), Enum.Material.Wood)
			ball(deco, "Crown", p + Vector3.new(0, 10, 0), 9, Color3.fromRGB(96, 178, 80), Enum.Material.Grass)
		end
		for _ = 1, 40 do
			ball(deco, "Flower", spot(10, R - 6) + Vector3.new(0, 0.4, 0), 0.8, ({ Color3.fromRGB(255, 220, 90), Color3.fromRGB(255, 160, 200), Color3.fromRGB(255, 255, 255) })[rng:NextInteger(1, 3)])
		end
	elseif zone.Id == "PineForest" then
		for _ = 1, 18 do
			local p = spot(30, R - 10)
			cyl(deco, "Trunk", p + Vector3.new(0, 4, 0), 1, 8, Color3.fromRGB(110, 80, 56), Enum.Material.Wood)
			for k = 0, 3 do
				cyl(deco, "Needles", p + Vector3.new(0, 7 + k * 3.2, 0), 6 - k * 1.4, 3, Color3.fromRGB(46, 120, 70), Enum.Material.Grass)
			end
		end
	elseif zone.Id == "CrystalCreek" then
		part({ Name = "Creek", Size = Vector3.new(R * 1.7, 0.4, 14), CFrame = CFrame.new(c + Vector3.new(0, 0.25, 0)) * CFrame.Angles(0, math.rad(25), 0),
			Color = Color3.fromRGB(90, 180, 230), Material = Enum.Material.Glass, Transparency = 0.35, CanCollide = false }, deco)
		for _ = 1, 14 do
			local p = spot(40, R - 10)
			part({ Name = "BigCrystal", Size = Vector3.new(3, rng:NextNumber(7, 14), 3), CFrame = CFrame.new(p + Vector3.new(0, 4, 0)) * CFrame.Angles(math.rad(rng:NextNumber(-15, 15)), rng:NextNumber(0, 6), math.rad(rng:NextNumber(-15, 15))),
				Color = Color3.fromRGB(160, 200, 255), Material = Enum.Material.Glass, Transparency = 0.2 }, deco)
		end
		-- ถ้ำ (โค้งหิน)
		local cave = c + Vector3.new(-R * 0.55, 0, R * 0.2)
		part({ Name = "CaveWallL", Size = Vector3.new(4, 16, 22), CFrame = CFrame.new(cave + Vector3.new(-9, 8, 0)), Color = Color3.fromRGB(110, 120, 150), Material = Enum.Material.Slate }, deco)
		part({ Name = "CaveWallR", Size = Vector3.new(4, 16, 22), CFrame = CFrame.new(cave + Vector3.new(9, 8, 0)), Color = Color3.fromRGB(110, 120, 150), Material = Enum.Material.Slate }, deco)
		part({ Name = "CaveRoof", Size = Vector3.new(22, 4, 22), CFrame = CFrame.new(cave + Vector3.new(0, 18, 0)), Color = Color3.fromRGB(100, 110, 140), Material = Enum.Material.Slate }, deco)
	elseif zone.Id == "EmberPeak" then
		local hill = c + Vector3.new(R * 0.3, 0, -R * 0.3)
		for k = 0, 3 do
			cyl(deco, "Hill", hill + Vector3.new(0, 3 + k * 6, 0), 34 - k * 8, 6, Color3.fromRGB(200 - k * 10, 120 - k * 10, 80), Enum.Material.Sand)
		end
		for _ = 1, 12 do
			local p = spot(30, R - 8)
			ball(deco, "EmberRock", p + Vector3.new(0, 1.5, 0), rng:NextNumber(3, 6), Color3.fromRGB(110, 60, 50), Enum.Material.Basalt)
		end
		for _ = 1, 10 do
			ball(deco, "Cloud", c + Vector3.new(rng:NextNumber(-R, R), rng:NextNumber(18, 40), rng:NextNumber(-R, R)), rng:NextNumber(10, 18), Color3.fromRGB(255, 244, 240))
		end
	end
	for _, d in ipairs(deco:GetDescendants()) do
		if d:IsA("BasePart") and d.Name ~= "CaveWallL" and d.Name ~= "CaveWallR" and d.Name ~= "Hill" then d.CanCollide = d.Name == "Trunk" or d.Name == "EmberRock" or d.Name == "BigCrystal" end
	end
end

-- ------------------------------------------------------------ build
function Builder.Zone(root: Instance, zone: any): Model
	local old = root:FindFirstChild(zone.Id)
	if old then old:Destroy() end
	local m = Instance.new("Model")
	m.Name = zone.Id
	m:SetAttribute("ForageZoneId", zone.Id)
	m.Parent = root
	local c: Vector3 = zone.Center
	local R = Config.IslandRadius
	local pal = zone.Palette

	local ground = cyl(m, "Ground", c + Vector3.new(0, -1, 0), R, 2, pal.Ground, Enum.Material.Grass)
	cyl(m, "Cliff1", c + Vector3.new(0, -8, 0), R - 4, 12, pal.Cliff, Enum.Material.Rock)
	cyl(m, "Cliff2", c + Vector3.new(0, -20, 0), R * 0.7, 14, pal.Cliff, Enum.Material.Rock)
	cyl(m, "Cliff3", c + Vector3.new(0, -32, 0), R * 0.35, 12, pal.Cliff, Enum.Material.Rock)
	m.PrimaryPart = ground

	-- กำแพงล่องหนกันตกเกาะ
	local walls = Instance.new("Folder")
	walls.Name = "Walls"
	walls.Parent = m
	local seg = 28
	for i = 1, seg do
		local a = i / seg * math.pi * 2
		local len = 2 * math.pi * R / seg + 2
		part({ Name = "Wall", Size = Vector3.new(len, 14, 2), CFrame = CFrame.new(c + Vector3.new(math.cos(a) * (R - 1), 7, math.sin(a) * (R - 1))) * CFrame.Angles(0, -a + math.pi / 2, 0),
			Transparency = 1, CanCollide = true, CanQuery = false }, walls)
	end

	-- จุดมาถึง + แท่นกลับฟาร์ม
	local arriveCf = CFrame.new(c + Vector3.new(0, 0, R * 0.62)) * CFrame.Angles(0, 0, 0)
	part({ Name = "WarpArrival", Size = Vector3.new(6, 1, 6), CFrame = arriveCf, Transparency = 1, CanCollide = false }, m)
	cyl(m, "WarpPad", arriveCf.Position + Vector3.new(0, 0.15, 0), 7, 0.3, Color3.fromRGB(255, 226, 150), Enum.Material.Neon).CanCollide = false
	sign(m, "ReturnPad", arriveCf * CFrame.new(10, 0, 0) * CFrame.Angles(0, math.rad(-90), 0), "กลับฟาร์ม", zone.NameTH, "ForageReturnPrompt", "วาร์ปกลับฟาร์ม")

	local rng = Random.new(#zone.Id * 101 + zone.Order)
	decorate(m, zone, rng)

	-- จุดเก็บ: กระจายเป็นวง ไม่ทับจุดวาร์ป
	local nodes = Instance.new("Folder")
	nodes.Name = "Nodes"
	nodes.Parent = m
	local list = {}
	for nodeType, count in pairs(zone.Nodes) do
		for i = 1, count do table.insert(list, { T = nodeType, I = i }) end
	end
	table.sort(list, function(a, b) return a.T .. a.I < b.T .. b.I end)
	local n = #list
	for k, e in ipairs(list) do
		local a = (k / n) * math.pi * 2 + 0.3
		local r = if k % 2 == 0 then R * 0.38 else R * 0.68
		local p = c + Vector3.new(math.cos(a) * r, 0, math.sin(a) * r)
		if (p - arriveCf.Position).Magnitude < 16 then p += Vector3.new(0, 0, -20) end
		buildNode(nodes, zone, e.T, e.I, CFrame.new(p) * CFrame.Angles(0, a, 0))
	end
	return m
end

function Builder.Hub(root: Instance): Model?
	local old = root:FindFirstChild("Hub")
	if old then old:Destroy() end
	local world = workspace:FindFirstChild("World")
	local plaza = world and world:FindFirstChild("FarmWorld") and world.FarmWorld:FindFirstChild("HappyPigValley")
		and world.FarmWorld.HappyPigValley:FindFirstChild("CommunityPlaza")
	local base: CFrame
	if plaza and plaza:IsA("Model") then
		base = plaza:GetPivot()
	else
		local sp = workspace:FindFirstChildWhichIsA("SpawnLocation", true)
		base = sp and sp.CFrame or CFrame.new()
	end
	-- pivot ของ CommunityPlaza เอียง (แกน X ชี้ขึ้น) -> ใช้แค่ทิศหัน (yaw) บนพื้นราบ
	local look = Vector3.new(base.LookVector.X, 0, base.LookVector.Z)
	if look.Magnitude < 0.1 then look = Vector3.new(0, 0, -1) end
	base = CFrame.lookAt(base.Position, base.Position + look.Unit)
	-- หาพื้นใต้จุดวาง
	local pos = (base * CFrame.new(Builder.HubOffset)).Position
	local hit = workspace:Raycast(pos + Vector3.new(0, 60, 0), Vector3.new(0, -200, 0))
	local y = if hit then hit.Position.Y else pos.Y
	local cf = CFrame.new(Vector3.new(pos.X, y, pos.Z)) * base.Rotation

	local hub = Instance.new("Model")
	hub.Name = "Hub"
	hub.Parent = root
	-- [2026-12-20] ป้ายวาร์ปย้ายไปที่เรือเหาะ (Builder.AirshipWarp) — ไม่สร้าง ForageWarpBoard แล้ว

	-- ร้านรับซื้อของป่า (ซุ้มไม้ + ป้าย)
	local stall = Instance.new("Model")
	stall.Name = "ForageBuyerStall"
	stall.Parent = hub
	local scf = cf * CFrame.new(14, 0, 0)
	part({ Name = "Counter", Size = Vector3.new(10, 3.4, 3), CFrame = scf * CFrame.new(0, 1.7, 0), Color = Color3.fromRGB(176, 120, 70), Material = Enum.Material.Wood }, stall)
	for _, x in ipairs({ -4.6, 4.6 }) do
		part({ Name = "Pole", Size = Vector3.new(0.6, 8, 0.6), CFrame = scf * CFrame.new(x, 4, 0), Color = WOOD, Material = Enum.Material.Wood }, stall)
	end
	part({ Name = "Roof", Size = Vector3.new(11, 0.6, 5), CFrame = scf * CFrame.new(0, 8.2, 0) * CFrame.Angles(math.rad(-12), 0, 0), Color = Color3.fromRGB(224, 96, 72) }, stall)
	local board = sign(stall, "ShopSign", scf * CFrame.new(0, 3.4, -0.2), "ร้านรับซื้อของป่า", "Hot Item เปลี่ยนทุกชั่วโมง", "ForageShopPrompt", "ขายของป่า")
	local _ = board
	return hub
end

-- [2026-12-20] จุดวาร์ปหาของป่าที่เรือเหาะใน World: Part ล่องหนที่ตีนบันไดเรือ + ProximityPrompt "ForageWarpPrompt"
-- (ไม่ใส่ของเข้าไปในโมเดลเรือ เพราะเรือเป็น Package; ไม่มีชิ้นที่มองเห็น ตามกฎห้ามปั้นจาก Roblox)
Builder.AirshipWarpOffset = 3.5 -- ระยะจากตีนบันไดออกไปบนลานหิน (studs)
function Builder.AirshipWarp(root: Instance): Model?
	local old = root:FindFirstChild("AirshipWarp")
	if old then old:Destroy() end
	local world = workspace:FindFirstChild("World")
	local valley = world and world:FindFirstChild("FarmWorld") and world.FarmWorld:FindFirstChild("HappyPigValley")
	local ship = valley and valley:FindFirstChild("WarpAirship")
	if not (ship and ship:IsA("Model")) then
		warn("[BuildForageZones] WarpAirship not found - forage warp prompt not placed")
		return nil
	end
	local stairs = ship:FindFirstChild("Airship_HullStairs", true)
	local look = if stairs and stairs:IsA("BasePart") then stairs.CFrame.LookVector else ship:GetPivot().LookVector
	look = Vector3.new(look.X, 0, look.Z)
	if look.Magnitude < 0.1 then look = Vector3.new(1, 0, 0) end
	look = look.Unit
	local foot = ship:GetPivot().Position + look * Builder.AirshipWarpOffset
	local hit = workspace:Raycast(foot + Vector3.new(0, 8, 0), Vector3.new(0, -40, 0))
	local y = if hit then hit.Position.Y else foot.Y
	local m = Instance.new("Model")
	m.Name = "AirshipWarp"
	local anchor = part({ Name = "ForageWarpAnchor", Size = Vector3.new(4, 5, 4),
		CFrame = CFrame.lookAt(Vector3.new(foot.X, y + 2.5, foot.Z), Vector3.new(foot.X, y + 2.5, foot.Z) - look),
		Transparency = 1, CanCollide = false, CanQuery = false, CanTouch = false, CastShadow = false }, m)
	m.PrimaryPart = anchor
	local pr = Instance.new("ProximityPrompt")
	pr.Name = "ForageWarpPrompt"
	pr.ActionText = "เลือกโซนหาของป่า"
	pr.ObjectText = "ออกหาของป่า"
	pr.HoldDuration = 0
	pr.MaxActivationDistance = 12
	pr.RequiresLineOfSight = false
	pr.KeyboardKeyCode = Enum.KeyCode.E
	pr.Parent = anchor
	m.Parent = root
	return m
end

function Builder.All()
	local world = workspace:FindFirstChild("World") or workspace
	local root = world:FindFirstChild(Config.WorldFolderName)
	if not root then
		root = Instance.new("Folder")
		root.Name = Config.WorldFolderName
		root.Parent = world
	end
	for _, zone in ipairs(Config.Zones) do
		-- [ForageMap 2026-12-19] โซนที่มีแมพเต็มของตัวเอง (MapName) ไม่สร้างเกาะ placeholder
		if zone.MapName then
			local oldIsland = root:FindFirstChild(zone.Id)
			if oldIsland then oldIsland:Destroy() end
		else
			Builder.Zone(root, zone)
		end
	end
	Builder.Hub(root)
	Builder.AirshipWarp(root)
	print("[BuildForageZones] built", #Config.Zones, "zones + hub in", root:GetFullName())
	return root
end

return Builder
