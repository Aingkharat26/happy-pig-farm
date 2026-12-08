--!nonstrict
--[[
	FoodPieces  [Feeding 2026-12-08]
	ReplicatedStorage.Shared.Modules.FoodPieces
	สร้าง "ชิ้นอาหาร" 3D จาก Part ธรรมดา ตาม PieceShape ใน PigCareConfig.FoodVisual
	ใช้ร่วมกัน:
	  • PigCareHUD (client)  — ชิ้นอาหารที่ตกลงรางตอนเท (playFoodPour3D)
	  • PigCareService (server) — กองอาหารในราง "FoodPile" ที่ค่อย ๆ หายตาม FoodRemaining
	Build(shape, size, visual, rng) -> Model (PrimaryPart = "Body"; ทุก Part Anchored, ไม่ชน, ไม่ query)
]]

local FoodPieces = {}
local V = Vector3.new
local CF = CFrame.new
local Ball, Block, Cyl = Enum.PartType.Ball, Enum.PartType.Block, Enum.PartType.Cylinder

local function mk(model, name, shape, size, color, material, cf, transparency)
	local p = Instance.new("Part")
	p.Name = name
	p.Shape = shape
	p.Size = size
	p.Color = color
	p.Material = material or Enum.Material.SmoothPlastic
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.CastShadow = false
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Transparency = transparency or 0
	p:SetAttribute("BaseTransparency", p.Transparency)
	p.CFrame = cf or CF()
	p.Parent = model
	return p
end

local BROWN = Color3.fromRGB(96, 64, 34)
local LEAF = Color3.fromRGB(84, 168, 62)

-- สร้างชิ้นอาหาร 1 ชิ้น (จุดกำเนิดอยู่ที่ origin ใช้ :PivotTo ย้าย)
function FoodPieces.Build(shape: string, s: number, vis, rng: Random?)
	rng = rng or Random.new()
	s = s or 0.5
	local c1 = vis and vis.PieceColor or Color3.fromRGB(214, 176, 112)
	local c2 = vis and vis.PieceColor2 or c1
	local m = Instance.new("Model")
	m.Name = "FoodPiece_" .. tostring(shape)
	local body
	if shape == "Grain" then
		body = mk(m, "Body", Ball, V(s * 0.55, s * 0.32, s * 0.38), if rng:NextNumber() < 0.5 then c1 else c2, Enum.Material.Sand)
	elseif shape == "Pellet" then
		body = mk(m, "Body", Cyl, V(s * 0.7, s * 0.42, s * 0.42), if rng:NextNumber() < 0.78 then c1 else c2,
			if vis and vis.Sparkle then Enum.Material.Glass else Enum.Material.SmoothPlastic)
	elseif shape == "Leaf" then
		body = mk(m, "Body", Block, V(s, s * 0.07, s * 0.82), c1, Enum.Material.SmoothPlastic)
		mk(m, "Leaf2", Block, V(s * 0.8, s * 0.07, s * 0.66), c2, Enum.Material.SmoothPlastic, CF(0, s * 0.06, 0) * CFrame.Angles(0, math.rad(40), math.rad(14)))
		mk(m, "Vein", Block, V(s * 0.9, s * 0.08, s * 0.06), c2:Lerp(Color3.new(1, 1, 1), 0.4), Enum.Material.SmoothPlastic, CF(0, s * 0.02, 0))
	elseif shape == "Cob" then
		body = mk(m, "Body", Cyl, V(s * 1.2, s * 0.46, s * 0.46), c1, Enum.Material.Sand)
		mk(m, "Husk", Block, V(s * 0.55, s * 0.08, s * 0.5), c2, Enum.Material.SmoothPlastic, CF(-s * 0.55, s * 0.12, 0) * CFrame.Angles(0, 0, math.rad(18)))
		mk(m, "Husk2", Block, V(s * 0.55, s * 0.08, s * 0.5), c2, Enum.Material.SmoothPlastic, CF(-s * 0.55, -s * 0.1, 0) * CFrame.Angles(0, 0, math.rad(-18)))
	elseif shape == "Carrot" then
		body = mk(m, "Body", Cyl, V(s * 1.0, s * 0.3, s * 0.3), c1)
		mk(m, "Tip", Cyl, V(s * 0.35, s * 0.18, s * 0.18), c1, nil, CF(s * 0.62, 0, 0))
		mk(m, "Greens", Block, V(s * 0.12, s * 0.5, s * 0.12), c2, nil, CF(-s * 0.55, s * 0.12, 0) * CFrame.Angles(0, 0, math.rad(55)))
		mk(m, "Greens2", Block, V(s * 0.12, s * 0.45, s * 0.12), c2, nil, CF(-s * 0.58, s * 0.04, s * 0.08) * CFrame.Angles(0, math.rad(30), math.rad(70)))
	elseif shape == "Pumpkin" then
		body = mk(m, "Body", Ball, V(s * 1.15, s * 0.8, s * 1.15), c1)
		for i = 0, 3 do
			mk(m, "Rib" .. i, Ball, V(s * 1.2, s * 0.72, s * 0.32), c1:Lerp(Color3.new(0, 0, 0), 0.12), nil, CFrame.Angles(0, math.rad(i * 45), 0))
		end
		mk(m, "Stem", Cyl, V(s * 0.28, s * 0.13, s * 0.13), c2, Enum.Material.Wood, CF(0, s * 0.45, 0) * CFrame.Angles(0, 0, math.rad(90)))
	elseif shape == "Apple" or shape == "GoldenApple" then
		local gold = shape == "GoldenApple"
		body = mk(m, "Body", Ball, V(s * 0.72, s * 0.66, s * 0.72), c1, if gold then Enum.Material.Neon else Enum.Material.SmoothPlastic)
		mk(m, "Stem", Cyl, V(s * 0.24, s * 0.06, s * 0.06), if gold then c2 else BROWN, Enum.Material.Wood, CF(0, s * 0.38, 0) * CFrame.Angles(0, 0, math.rad(90)))
		mk(m, "Leaf", Block, V(s * 0.26, s * 0.04, s * 0.14), if gold then c2 else LEAF, if gold then Enum.Material.Neon else nil, CF(s * 0.1, s * 0.42, 0) * CFrame.Angles(0, 0, math.rad(-25)))
		if gold then
			mk(m, "Shine", Ball, V(s * 0.86, s * 0.8, s * 0.86), c2, Enum.Material.ForceField, nil, 0.35)
		end
	elseif shape == "SweetPotato" then
		body = mk(m, "Body", Ball, V(s * 1.2, s * 0.52, s * 0.58), c1)
		mk(m, "Flesh", Ball, V(s * 0.12, s * 0.42, s * 0.48), c2, nil, CF(s * 0.56, 0, 0)) -- เนื้อสีส้มตรงรอยหัก (อบแล้ว)
	elseif shape == "Truffle" then
		body = mk(m, "Body", Ball, V(s * 0.62, s * 0.52, s * 0.58), c1, Enum.Material.Slate)
		mk(m, "Bump", Ball, V(s * 0.36, s * 0.3, s * 0.34), c1:Lerp(Color3.new(1, 1, 1), 0.08), Enum.Material.Slate, CF(s * 0.2, s * 0.12, s * 0.05))
	else
		body = mk(m, "Body", Ball, V(s, s, s), c1)
	end
	m.PrimaryPart = body
	return m
end

-- ซ่อน/แสดงชิ้นอาหาร (คงความโปร่งเดิมของแต่ละ Part)
function FoodPieces.SetVisible(model: Instance, visible: boolean)
	for _, p in model:GetDescendants() do
		if p:IsA("BasePart") then
			p.Transparency = if visible then (p:GetAttribute("BaseTransparency") or 0) else 1
		elseif p:IsA("ParticleEmitter") or p:IsA("PointLight") then
			p.Enabled = visible
		end
	end
end

return FoodPieces
