--!strict
-- [CoopBooth 2026-12-15] สร้างซุ้มไม้ยืมพ่อแม่พันธุ์ 1 ซุ้มต่อฟาร์ม (ข้างป้ายชื่อฟาร์ม นอกรั้วหน้าฟาร์ม)
-- ใช้ได้ทั้ง Edit (วางถาวรใน place) และตอนรัน (CoopBoothService สร้างให้ถ้าไม่มี)
-- โครงสร้าง: Workspace.World.FarmPlots["Farm N"].CoopBooth
--   PigSpot (จุดวางหมูโชว์) / GlowRing (สีตาม Rarity) / PromptPart.ProximityPrompt / BillboardAnchor.BoothBillboard / BoothSign
local Config = require(game:GetService("ReplicatedStorage").Shared.Config.CoopBoothConfig)

local rgb = Color3.fromRGB
local WOOD = rgb(156, 102, 60)
local WOOD_DARK = rgb(112, 70, 38)
local CREAM = rgb(255, 246, 224)
local RED = rgb(214, 64, 64)

local Build = {}

local function part(model: Model, name: string, size: Vector3, cf: CFrame, color: Color3, material: Enum.Material?, collide: boolean?): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Size = size
	p.CFrame = cf
	p.Color = color
	p.Material = material or Enum.Material.WoodPlanks
	p.Anchored = true
	p.CanCollide = collide ~= false
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Parent = model
	return p
end

local function groundY(at: Vector3, ignore: { Instance }): number
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.FilterDescendantsInstances = ignore
	local hit = workspace:Raycast(at + Vector3.new(0, 40, 0), Vector3.new(0, -120, 0), params)
	return if hit then hit.Position.Y else at.Y
end

local function billboard(anchor: BasePart)
	local gui = Instance.new("BillboardGui")
	gui.Name = "BoothBillboard"
	gui.Size = UDim2.fromOffset(250, 128)
	gui.StudsOffset = Vector3.new(0, 0, 0)
	gui.MaxDistance = 70
	gui.LightInfluence = 0
	gui.ResetOnSpawn = false
	gui.Parent = anchor
	local frame = Instance.new("Frame")
	frame.Name = "Card"
	frame.Size = UDim2.fromScale(1, 1)
	frame.BackgroundColor3 = CREAM
	frame.BackgroundTransparency = 0.04
	frame.Parent = gui
	local c = Instance.new("UICorner")
	c.CornerRadius = UDim.new(0, 12)
	c.Parent = frame
	local s = Instance.new("UIStroke")
	s.Name = "Stroke"
	s.Color = rgb(132, 74, 34)
	s.Thickness = 3
	s.Parent = frame
	local pad = Instance.new("UIPadding")
	pad.PaddingLeft = UDim.new(0, 8)
	pad.PaddingRight = UDim.new(0, 8)
	pad.PaddingTop = UDim.new(0, 5)
	pad.PaddingBottom = UDim.new(0, 5)
	pad.Parent = frame
	local list = Instance.new("UIListLayout")
	list.SortOrder = Enum.SortOrder.LayoutOrder
	list.HorizontalAlignment = Enum.HorizontalAlignment.Center
	list.Padding = UDim.new(0, 1)
	list.Parent = frame
	local rows = {
		{ "Title", 0.25, Enum.Font.FredokaOne, rgb(132, 74, 34) },
		{ "Owner", 0.14, Enum.Font.GothamBold, rgb(132, 86, 48) },
		{ "Gene", 0.17, Enum.Font.GothamBold, rgb(72, 38, 16), "Gene" },
		{ "Total", 0.17, Enum.Font.GothamBold, rgb(72, 38, 16), "Coin" },
		{ "Stamina", 0.17, Enum.Font.GothamBold, rgb(72, 38, 16), "Stamina" },
	}
	for i, row in rows do
		local l = Instance.new("TextLabel")
		l.Name = row[1]
		l.LayoutOrder = i
		l.BackgroundTransparency = 1
		l.Size = UDim2.fromScale(1, row[2])
		l.Font = row[3]
		l.TextColor3 = row[4]
		l.TextScaled = true
		l.Text = ""
		l.Parent = frame
		if row[5] then
			-- ไอคอนรูป (กฎ: ห้ามใช้ Emoji ในเกม) อยู่ซ้ายข้อความ; CoopBoothService เปลี่ยนรูป/ซ่อนได้
			local p = Instance.new("UIPadding")
			p.PaddingLeft = UDim.new(0, 28)
			p.PaddingRight = UDim.new(0, 28)
			p.Parent = l
			local im = Instance.new("ImageLabel")
			im.Name = "Icon"
			im.BackgroundTransparency = 1
			im.ScaleType = Enum.ScaleType.Fit
			im.Image = Config.Icons[row[5]] or ""
			im.AnchorPoint = Vector2.new(0, 0.5)
			im.Position = UDim2.new(0, -26, 0.5, 0)
			im.Size = UDim2.fromOffset(22, 22)
			im.Parent = l
		end
	end
	-- [CoopBooth 2026-12-15] ป้ายลอยซ่อนไว้จนกว่าเจ้าของจะเปิดซุ้ม (CoopBoothService.refreshBillboard เปิดให้เอง)
	gui.Enabled = false
	return gui
end

-- คืน CFrame ฐานซุ้ม (พื้น หันหน้าออกจากฟาร์มทิศเดียวกับป้ายชื่อฟาร์ม)
function Build.BaseCFrame(farm: Model): CFrame
	local gate = farm:FindFirstChild("EntranceGate") :: Model
	local gcf = gate:GetPivot()
	local look = Vector3.new(gcf.LookVector.X, 0, gcf.LookVector.Z).Unit
	local right = look:Cross(Vector3.yAxis)
	local bbox = gate:GetBoundingBox()
	local pos = bbox.Position + right * Config.BoothOffsetRight + look * Config.BoothOffsetLook
	local y = groundY(pos, { farm:FindFirstChild("CoopBooth") or farm.Parent :: Instance })
	return CFrame.lookAt(Vector3.new(pos.X, y, pos.Z), Vector3.new(pos.X, y, pos.Z) + look)
end

function Build.Build(farm: Model): Model
	local old = farm:FindFirstChild("CoopBooth")
	if old then
		old:Destroy()
	end
	local base = Build.BaseCFrame(farm)
	local model = Instance.new("Model")
	model.Name = "CoopBooth"
	model:SetAttribute("FarmId", farm:GetAttribute("FarmId"))
	local function at(x: number, y: number, z: number): CFrame
		return base * CFrame.new(x, y, z)
	end
	-- พื้น + ผนังหลัง + เสา (ด้านหน้า = -Z)
	local floor = part(model, "Floor", Vector3.new(10, 0.6, 7.4), at(0, 0.3, 0), WOOD)
	model.PrimaryPart = floor
	part(model, "Step", Vector3.new(6, 0.3, 1.2), at(0, 0.15, -4.3), WOOD_DARK)
	part(model, "BackWall", Vector3.new(10, 6.2, 0.5), at(0, 3.7, 3.45), WOOD)
	for i, x in { -4.7, 4.7 } do
		for j, z in { -3.4, 3.4 } do
			part(model, ("Post%d%d"):format(i, j), Vector3.new(0.6, 8.4, 0.6), at(x, 4.5, z), WOOD_DARK)
		end
		part(model, "SideRail" .. i, Vector3.new(0.3, 1.4, 6.2), at(x, 1.3, 0), WOOD)
	end
	part(model, "CounterL", Vector3.new(2.6, 1.5, 0.7), at(-3.4, 1.35, -3.4), WOOD)
	part(model, "CounterR", Vector3.new(2.6, 1.5, 0.7), at(3.4, 1.35, -3.4), WOOD)
	part(model, "CounterTopL", Vector3.new(2.9, 0.2, 1), at(-3.4, 2.15, -3.4), CREAM, Enum.Material.SmoothPlastic)
	part(model, "CounterTopR", Vector3.new(2.9, 0.2, 1), at(3.4, 2.15, -3.4), CREAM, Enum.Material.SmoothPlastic)
	-- หลังคาผ้าใบลายทาง แดง-ครีม (เอียงลงด้านหน้า)
	local roofCF = at(0, 8.85, -0.2) * CFrame.Angles(math.rad(-14), 0, 0)
	for k = 0, 4 do
		local x = -4.4 + k * 2.2
		part(model, "Awning" .. k, Vector3.new(2.2, 0.35, 8.6), roofCF * CFrame.new(x, 0, 0), if k % 2 == 0 then RED else CREAM, Enum.Material.Fabric, false)
	end
	for k = 0, 9 do
		local x = -4.95 + k * 1.1
		local scallop = part(model, "Scallop" .. k, Vector3.new(1.1, 0.55, 0.25), roofCF * CFrame.new(x + 0.55, -0.35, -4.3), if k % 2 == 0 then RED else CREAM, Enum.Material.Fabric, false)
		scallop.Shape = Enum.PartType.Block
	end
	-- ป้ายซุ้ม
	local sign = part(model, "BoothSign", Vector3.new(8.4, 1.4, 0.3), at(0, 6.45, -3.85), WOOD_DARK, Enum.Material.Wood, false)
	local sg = Instance.new("SurfaceGui")
	sg.Name = "SignGui"
	sg.Face = Enum.NormalId.Front
	sg.CanvasSize = Vector2.new(560, 100)
	sg.LightInfluence = 0.3
	sg.Parent = sign
	local signText = Instance.new("TextLabel")
	signText.Name = "Text"
	signText.BackgroundTransparency = 1
	signText.Size = UDim2.fromScale(1, 1)
	signText.Font = Enum.Font.FredokaOne
	signText.TextScaled = true
	signText.TextColor3 = CREAM
	signText.Text = "ซุ้มยืมพ่อแม่พันธุ์"
	signText.Parent = sg
	local pad = Instance.new("UIPadding")
	pad.PaddingTop = UDim.new(0, 10)
	pad.PaddingBottom = UDim.new(0, 10)
	pad.PaddingLeft = UDim.new(0, 92)
	pad.Parent = signText
	local signIcon = Instance.new("ImageLabel") -- ไอคอนรูปหัวใจ (ไม่ใช้ Emoji)
	signIcon.Name = "Icon"
	signIcon.BackgroundTransparency = 1
	signIcon.ScaleType = Enum.ScaleType.Fit
	signIcon.Image = Config.Icons.Heart
	signIcon.AnchorPoint = Vector2.new(0, 0.5)
	signIcon.Position = UDim2.new(0, -84, 0.5, 0)
	signIcon.Size = UDim2.fromOffset(78, 78)
	signIcon.Parent = signText
	-- แท่นโชว์หมู + วงแสงสีตาม Rarity
	local pedestal = part(model, "Pedestal", Vector3.new(0.6, 5, 5), at(0, 0.9, 0.4) * CFrame.Angles(0, 0, math.rad(90)), CREAM, Enum.Material.SmoothPlastic)
	pedestal.Shape = Enum.PartType.Cylinder
	local ring = part(model, "GlowRing", Vector3.new(0.2, 5.5, 5.5), at(0, 0.7, 0.4) * CFrame.Angles(0, 0, math.rad(90)), rgb(154, 144, 130), Enum.Material.Neon, false)
	ring.Shape = Enum.PartType.Cylinder
	local spot = part(model, "PigSpot", Vector3.new(1, 1, 1), at(0, 1.2, 0.4), CREAM, Enum.Material.SmoothPlastic, false)
	spot.Transparency = 1
	spot.CanQuery = false
	-- โคมไฟหน้าเสา
	for i, x in { -4.7, 4.7 } do
		local lamp = part(model, "Lantern" .. i, Vector3.new(0.7, 0.9, 0.7), at(x, 7.2, -4.0), rgb(255, 214, 120), Enum.Material.Neon, false)
		local light = Instance.new("PointLight")
		light.Range = 10
		light.Brightness = 0.8
		light.Color = rgb(255, 210, 140)
		light.Parent = lamp
	end
	-- จุดกด E
	local promptPart = part(model, "PromptPart", Vector3.new(1, 1, 1), at(0, 2.6, -3.4), CREAM, Enum.Material.SmoothPlastic, false)
	promptPart.Transparency = 1
	promptPart.CanQuery = false
	local prompt = Instance.new("ProximityPrompt")
	prompt.Name = "ProximityPrompt"
	prompt.ActionText = "ดูซุ้ม"
	prompt.ObjectText = "Co-op Breeding"
	prompt.KeyboardKeyCode = Enum.KeyCode.E
	prompt.HoldDuration = 0
	prompt.MaxActivationDistance = Config.PromptDistance
	prompt.RequiresLineOfSight = false
	prompt.Style = Enum.ProximityPromptStyle.Default
	prompt:SetAttribute("CoopBoothFarmId", farm:GetAttribute("FarmId"))
	prompt.Parent = promptPart
	local anchor = part(model, "BillboardAnchor", Vector3.new(1, 1, 1), at(0, 12.4, 0), CREAM, Enum.Material.SmoothPlastic, false)
	anchor.Transparency = 1
	anchor.CanQuery = false
	billboard(anchor)
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			d.CanTouch = false
		end
	end
	model.Parent = farm
	return model
end

function Build.All(): number
	local plots = workspace:FindFirstChild("World") and workspace.World:FindFirstChild("FarmPlots")
	local n = 0
	if not plots then
		return 0
	end
	for _, farm in plots:GetChildren() do
		if farm:IsA("Model") and farm:GetAttribute("FarmId") and farm:FindFirstChild("EntranceGate") then
			Build.Build(farm)
			n += 1
		end
	end
	return n
end

return Build
