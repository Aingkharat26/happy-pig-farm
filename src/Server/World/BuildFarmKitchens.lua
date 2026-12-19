--!nonstrict
--[[ [Cooking 2026-12-19] BuildFarmKitchens — ครัวในสวนของทุกฟาร์ม (Farm 1-6)
  Studio path: ServerScriptService.World.BuildFarmKitchens (ModuleScript)
  สร้าง Farm N.FarmObstacles.FarmKitchen (อยู่ใน FarmObstacles => หมูเดินอ้อม) ชิดรั้วซ้ายกลางคอก หันหน้าเข้าฟาร์ม
    - เตาอิฐ + หม้อ (Pot, ProximityPrompt "KitchenCookPrompt") + เคาน์เตอร์ + ชั้นเครื่องเทศ + กันสาดลายแดงขาว + ป้าย
    - KitchenReturnPoint (โปร่งใส) หน้าเตา: ForagingService.homeCFrame วาร์ปกลับมาที่จุดนี้
  ใช้: require(this).BuildAll() (ลบของเดิมแล้วสร้างใหม่) หรือ .EnsureAll() (สร้างเฉพาะฟาร์มที่ยังไม่มี)
  ตำแหน่งอ้างอิง FarmBounds.CFrame: กลางครัว = (-31, -14, 0) (พื้น WalkableGround อยู่ y = -14)
]]
local Workspace = game:GetService("Workspace")

local Builder = {}

local ORIGIN = CFrame.new(-31, -14, 0) * CFrame.Angles(0, -math.pi / 2, 0) -- หน้า (LookVector) ชี้ +X ของฟาร์ม

local WOOD = Color3.fromRGB(150, 96, 56)
local WOOD_DARK = Color3.fromRGB(104, 62, 34)
local CREAM = Color3.fromRGB(250, 240, 222)
local BRICK = Color3.fromRGB(186, 92, 70)
local RED = Color3.fromRGB(214, 62, 62)
local WHITE = Color3.fromRGB(250, 250, 246)
local METAL = Color3.fromRGB(72, 72, 82)
local POT = Color3.fromRGB(58, 60, 72)
local SOUP = Color3.fromRGB(255, 176, 74)

local function part(parent: Instance, name: string, size: Vector3, cf: CFrame, color: Color3, material: Enum.Material?, shape: Enum.PartType?): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.Size = size
	p.CFrame = cf
	p.Color = color
	p.Material = material or Enum.Material.SmoothPlastic
	if shape then p.Shape = shape end
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.CastShadow = true
	p.Parent = parent
	return p
end

local function cyl(parent: Instance, name: string, diameter: number, height: number, cf: CFrame, color: Color3, material: Enum.Material?): Part
	-- Cylinder แกนยาวอยู่แกน X -> หมุนให้ตั้งขึ้น
	return part(parent, name, Vector3.new(height, diameter, diameter), cf * CFrame.Angles(0, 0, math.pi / 2), color, material, Enum.PartType.Cylinder)
end

function Builder.Build(farm: Model): Model?
	local bounds = farm:FindFirstChild("FarmBounds")
	local obstacles = farm:FindFirstChild("FarmObstacles")
	if not (bounds and bounds:IsA("BasePart") and obstacles) then return nil end
	local old = obstacles:FindFirstChild("FarmKitchen")
	if old then old:Destroy() end

	local K = bounds.CFrame * ORIGIN
	local m = Instance.new("Model")
	m.Name = "FarmKitchen"
	m:SetAttribute("Cooking", "2026-12-19")

	-- พื้นไม้
	local deck = part(m, "Deck", Vector3.new(15, 0.4, 8.4), K * CFrame.new(0, 0.2, 0.2), WOOD, Enum.Material.WoodPlanks)
	m.PrimaryPart = deck

	-- เคาน์เตอร์หลัง (ซ้าย/ขวา เว้นกลางให้เตา)
	for _, side in ipairs({ -1, 1 }) do
		local x = side * 4.6
		part(m, "Counter", Vector3.new(5, 3, 2.4), K * CFrame.new(x, 1.9, 2.6), WOOD, Enum.Material.Wood)
		part(m, "CounterTop", Vector3.new(5.3, 0.3, 2.7), K * CFrame.new(x, 3.55, 2.55), CREAM, Enum.Material.Marble)
		for _, dx in ipairs({ -1.25, 1.25 }) do
			part(m, "Drawer", Vector3.new(2.1, 1.1, 0.1), K * CFrame.new(x + dx, 2.4, 1.38), WOOD_DARK, Enum.Material.Wood)
			part(m, "Knob", Vector3.new(0.3, 0.3, 0.2), K * CFrame.new(x + dx, 2.4, 1.28), Color3.fromRGB(236, 196, 96), Enum.Material.Metal)
		end
	end

	-- เตาอิฐ
	part(m, "Stove", Vector3.new(4, 2.6, 4), K * CFrame.new(0, 1.7, 0.6), BRICK, Enum.Material.Brick)
	part(m, "StoveTop", Vector3.new(4.3, 0.3, 4.3), K * CFrame.new(0, 3.15, 0.6), METAL, Enum.Material.Metal)
	local fire = part(m, "FireWindow", Vector3.new(2, 1, 0.1), K * CFrame.new(0, 1.5, -1.42), Color3.fromRGB(255, 132, 40), Enum.Material.Neon)
	local light = Instance.new("PointLight")
	light.Color = Color3.fromRGB(255, 170, 90); light.Range = 12; light.Brightness = 1.6; light.Shadows = false
	light.Parent = fire
	local flame = Instance.new("Fire")
	flame.Size = 2; flame.Heat = 4; flame.Color = Color3.fromRGB(255, 140, 40); flame.SecondaryColor = Color3.fromRGB(255, 220, 90)
	flame.Parent = fire
	part(m, "Chimney", Vector3.new(1.2, 4.2, 1.2), K * CFrame.new(1.4, 5.4, 2.2), BRICK, Enum.Material.Brick)

	-- หม้อ (Pot) + ProximityPrompt
	local pot = cyl(m, "Pot", 3.2, 2.2, K * CFrame.new(0, 4.4, 0.4), POT, Enum.Material.Metal)
	cyl(m, "PotRim", 3.5, 0.3, K * CFrame.new(0, 5.45, 0.4), Color3.fromRGB(96, 98, 112), Enum.Material.Metal)
	local soup = cyl(m, "Soup", 2.9, 0.12, K * CFrame.new(0, 5.42, 0.4), SOUP, Enum.Material.SmoothPlastic)
	soup.CanCollide = false
	for _, side in ipairs({ -1, 1 }) do
		part(m, "PotHandle", Vector3.new(0.5, 0.3, 0.8), K * CFrame.new(side * 1.9, 5.0, 0.4), METAL, Enum.Material.Metal)
	end
	local ladle = part(m, "Ladle", Vector3.new(0.25, 3.2, 0.25), K * CFrame.new(0.6, 6.2, 0.6) * CFrame.Angles(0, 0, math.rad(-18)), WOOD, Enum.Material.Wood)
	ladle.CanCollide = false
	local steam = Instance.new("Smoke")
	steam.Color = Color3.fromRGB(255, 255, 255); steam.Opacity = 0.12; steam.RiseVelocity = 3; steam.Size = 1.2
	steam.Parent = soup
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "KitchenCookPrompt"
	prompt.ActionText = "ทำอาหาร"
	prompt.ObjectText = "หม้อต้ม"
	prompt.HoldDuration = 0
	prompt.MaxActivationDistance = 11
	prompt.RequiresLineOfSight = false
	prompt.KeyboardKeyCode = Enum.KeyCode.E
	prompt.Parent = pot

	-- ชั้นเครื่องเทศ (บนเคาน์เตอร์ซ้าย)
	local rackCF = K * CFrame.new(-4.6, 5.2, 3.4)
	part(m, "SpiceRackBack", Vector3.new(4.6, 2.8, 0.25), rackCF * CFrame.new(0, 0.2, 0.3), WOOD_DARK, Enum.Material.Wood)
	for i, y in ipairs({ -0.75, 0.75 }) do
		part(m, "SpiceShelf", Vector3.new(4.6, 0.2, 0.9), rackCF * CFrame.new(0, y - 0.45, -0.1), WOOD, Enum.Material.Wood)
		local jarColors = if i == 1 then { Color3.fromRGB(232, 84, 60), Color3.fromRGB(246, 206, 70), Color3.fromRGB(110, 180, 90) }
			else { Color3.fromRGB(150, 98, 60), Color3.fromRGB(236, 236, 230), Color3.fromRGB(200, 120, 220) }
		for j, c in ipairs(jarColors) do
			local jx = (j - 2) * 1.35
			cyl(m, "SpiceJar", 0.7, 0.8, rackCF * CFrame.new(jx, y + 0.05, -0.1), c, Enum.Material.Glass).Transparency = 0.1
			cyl(m, "JarLid", 0.75, 0.15, rackCF * CFrame.new(jx, y + 0.5, -0.1), WOOD_DARK, Enum.Material.Wood)
		end
	end

	-- เขียง + ผักบนเคาน์เตอร์ขวา
	part(m, "CuttingBoard", Vector3.new(2.4, 0.2, 1.6), K * CFrame.new(4.2, 3.8, 2.4), Color3.fromRGB(214, 170, 112), Enum.Material.Wood)
	for k = 0, 2 do
		local carrot = cyl(m, "Carrot", 0.35, 1.1, K * CFrame.new(3.6 + k * 0.5, 4.08, 2.4) * CFrame.Angles(0, 0, math.pi / 2), Color3.fromRGB(246, 134, 40))
		carrot.CanCollide = false
	end
	part(m, "Bowl", Vector3.new(1.2, 0.5, 1.2), K * CFrame.new(6.0, 3.95, 2.3), CREAM, Enum.Material.SmoothPlastic)

	-- กันสาดลายแดงขาว + เสา
	for _, px in ipairs({ -7, 7 }) do
		for _, pz in ipairs({ -3.7, 3.7 }) do
			part(m, "Post", Vector3.new(0.5, 8, 0.5), K * CFrame.new(px, 4.2, pz), WOOD_DARK, Enum.Material.Wood)
		end
	end
	local roofTilt = CFrame.Angles(math.rad(-12), 0, 0)
	local stripes = 7
	for s = 1, stripes do
		local x = -7.6 + (s - 0.5) * (15.2 / stripes)
		part(m, "Awning", Vector3.new(15.2 / stripes, 0.25, 9), K * CFrame.new(x, 8.6, 0) * roofTilt, if s % 2 == 1 then RED else WHITE, Enum.Material.SmoothPlastic)
	end
	for s = 1, 14 do -- ชายระบายหน้า
		local x = -7.6 + (s - 0.5) * (15.2 / 14)
		part(m, "AwningFrill", Vector3.new(15.2 / 14 - 0.05, 0.7, 0.15), K * CFrame.new(x, 7.45, -4.4), if s % 2 == 1 then RED else WHITE, Enum.Material.SmoothPlastic).CanCollide = false
	end

	-- ป้าย
	local sign = part(m, "Sign", Vector3.new(6, 1.5, 0.3), K * CFrame.new(0, 8.75, -4.75), CREAM, Enum.Material.SmoothPlastic)
	sign.CanCollide = false
	local sg = Instance.new("SurfaceGui")
	sg.Face = Enum.NormalId.Front
	sg.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	sg.PixelsPerStud = 50
	sg.LightInfluence = 0.3
	sg.Parent = sign
	local txt = Instance.new("TextLabel")
	txt.BackgroundTransparency = 1
	txt.Size = UDim2.fromScale(1, 1)
	txt.Font = Enum.Font.FredokaOne
	txt.Text = "ครัวของฉัน"
	txt.TextScaled = true
	txt.TextColor3 = WOOD_DARK
	txt.Parent = sg
	local tst = Instance.new("UIStroke"); tst.Color = WHITE; tst.Thickness = 2; tst.Parent = txt
	local signFrame = part(m, "SignFrame", Vector3.new(6.4, 1.9, 0.2), K * CFrame.new(0, 8.75, -4.62), WOOD_DARK, Enum.Material.Wood)
	signFrame.CanCollide = false

	-- โคมไฟอุ่น ๆ ใต้กันสาด
	local lamp = part(m, "Lamp", Vector3.new(0.8, 0.8, 0.8), K * CFrame.new(-5.5, 7.4, -3.2), Color3.fromRGB(255, 214, 130), Enum.Material.Neon, Enum.PartType.Ball)
	lamp.CanCollide = false
	local ll = Instance.new("PointLight"); ll.Color = Color3.fromRGB(255, 210, 150); ll.Range = 14; ll.Brightness = 1; ll.Parent = lamp

	-- จุดกลับจากหาของป่า (หน้าเตา หันเข้าหาหม้อ)
	local ret = part(m, "KitchenReturnPoint", Vector3.new(2, 1, 2), K * CFrame.new(0, 3, -6.5) * CFrame.Angles(0, math.pi, 0), WHITE)
	ret.Transparency = 1
	ret.CanCollide = false
	ret.CanQuery = false
	ret.CanTouch = false
	ret.CastShadow = false

	for _, d in ipairs(m:GetDescendants()) do
		if d:IsA("BasePart") then d.Locked = true end
	end
	m.Parent = obstacles
	return m
end

local function farms(): { Model }
	local out = {}
	local world = Workspace:FindFirstChild("World")
	local plots = world and world:FindFirstChild("FarmPlots")
	if plots then
		for _, f in ipairs(plots:GetChildren()) do
			if f:IsA("Model") and f.Name:match("^Farm %d+$") then table.insert(out, f) end
		end
	end
	return out
end

function Builder.BuildAll(): number
	local n = 0
	for _, f in ipairs(farms()) do
		if Builder.Build(f) then n += 1 end
	end
	return n
end

function Builder.EnsureAll(): number
	local n = 0
	for _, f in ipairs(farms()) do
		local obs = f:FindFirstChild("FarmObstacles")
		if obs and not obs:FindFirstChild("FarmKitchen") then
			if Builder.Build(f) then n += 1 end
		end
	end
	return n
end

return Builder
