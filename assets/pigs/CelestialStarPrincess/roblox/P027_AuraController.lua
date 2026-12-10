--!strict
-- P027 Celestial Star Princess Pig — ออร่า + แสง (แผน ยังไม่ได้ติดตั้งใน Studio)
-- ModuleScript ฝั่ง client: ReplicatedStorage.Shared.Modules.P027Aura
--   local Aura = require(...P027Aura); local handle = Aura.Attach(pigModel); handle:Destroy()
--
-- ต้องมี template (สร้างตอน import ภายหลัง):
--   ReplicatedStorage.Assets.VFX.P027Aura
--     RingGold        MeshPart  (P027_RVFX_RingGold,  Material Neon, Color 255,170,70)
--     RingThin        MeshPart  (P027_RVFX_RingThin,  Material Neon, Color 170,170,255)
--     Planet          MeshPart  (P027_RVFX_Planet,    Material Glass, Transparency 0.35, Reflectance 0.3)
--     PlanetCoreStar  MeshPart  (Neon, Color 255,200,110)
--     PlanetCoreSwirl MeshPart  (Neon, Color 255,200,110)
--     Star            MeshPart  (Neon, Color 255,200,110)
--     Constellation   MeshPart  (P027_RVFX_ConstellationCluster, Neon, Color 255,215,150)
--   texture ids (อัปโหลดจาก export/roblox_vfx/textures แล้วใส่ตรงนี้)

local RunService = game:GetService("RunService")

local TEX = {
	Sparkle4 = "rbxassetid://0", -- T_P027_FX_Sparkle4.png
	Star5 = "rbxassetid://0", -- T_P027_FX_Star5.png
	Dust = "rbxassetid://0", -- T_P027_FX_Dust.png
	Flipbook = "rbxassetid://0", -- T_P027_FX_SparkleFlipbook_4x4.png
	RingTrail = "rbxassetid://0", -- T_P027_FX_RingTrail.png
	GroundCircle = "rbxassetid://0", -- T_P027_FX_GroundCircle.png
	Glow = "rbxassetid://0", -- T_P027_FX_Glow.png
}

local GOLD = Color3.fromRGB(255, 190, 100)
local PALE = Color3.fromRGB(255, 235, 190)
local LAV = Color3.fromRGB(170, 170, 255)

-- วงโคจร: รัศมี (x ความยาวตัวหมู), มุมเอียง (องศา), ความเร็ว (รอบ/วินาที), ดาวเคราะห์ (มุมเริ่ม, แกน)
local RINGS = {
	{ name = "A", template = "RingGold", radius = 1.05, tilt = Vector3.new(24, 12, 0), speed = 0.20,
		planets = { { 0.4, "PlanetCoreSwirl" }, { 3.3, "PlanetCoreStar" } } },
	{ name = "B", template = "RingGold", radius = 0.98, tilt = Vector3.new(54, 4, 38), speed = -0.20,
		planets = { { 1.7, "PlanetCoreSwirl" }, { 4.6, nil } } },
	{ name = "C", template = "RingGold", radius = 1.02, tilt = Vector3.new(52, -10, -52), speed = 0.20,
		planets = { { 2.6, "PlanetCoreSwirl" } } },
	{ name = "D", template = "RingThin", radius = 1.30, tilt = Vector3.new(9, -6, 0), speed = -0.20,
		planets = { { 5.4, "PlanetCoreStar" } } },
}

local Aura = {}

local function weldless(part: BasePart)
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.CastShadow = false
end

local function emitter(parent: Instance, props: { [string]: any }): ParticleEmitter
	local e = Instance.new("ParticleEmitter")
	for k, v in props do
		(e :: any)[k] = v
	end
	e.Parent = parent
	return e
end

function Aura.Attach(pig: Model)
	local templates = game:GetService("ReplicatedStorage"):WaitForChild("Assets"):WaitForChild("VFX"):WaitForChild("P027Aura")
	local folder = Instance.new("Folder")
	folder.Name = "P027Aura"
	folder.Parent = pig

	local cf, size = pig:GetBoundingBox()
	local L = math.max(size.X, size.Z) -- ขนาดอ้างอิง = ความยาวตัว
	local centerOffset = Vector3.new(0, size.Y * 0.2, 0)

	-- แกนกลาง (มองไม่เห็น) สำหรับ light + emitter
	local core = Instance.new("Part")
	core.Name = "AuraCore"
	core.Transparency = 1
	core.Size = Vector3.new(L * 0.6, size.Y * 0.6, L * 0.6)
	weldless(core)
	core.Parent = folder

	-- 1) แสงอุ่นรอบตัว (bloom ในเกมมาจาก Lighting.Bloom ของแมพ)
	local light = Instance.new("PointLight")
	light.Color = Color3.fromRGB(255, 185, 110)
	light.Brightness = 2.2
	light.Range = L * 2.2
	light.Shadows = false
	light.Parent = core

	-- 2) ละอองดาว / ประกาย / ดาวลอย
	emitter(core, { Name = "Stardust", Texture = TEX.Dust, Color = ColorSequence.new(GOLD, PALE),
		LightEmission = 1, LightInfluence = 0, Rate = 40, Lifetime = NumberRange.new(1.5, 2.8),
		Speed = NumberRange.new(0.2, 0.6), SpreadAngle = Vector2.new(180, 180),
		Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.08 * L / 4), NumberSequenceKeypoint.new(1, 0) }),
		Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.2, 0.1),
			NumberSequenceKeypoint.new(1, 1) }), Shape = Enum.ParticleEmitterShape.Sphere,
		ShapeStyle = Enum.ParticleEmitterShapeStyle.Surface })
	emitter(core, { Name = "Sparkles", Texture = TEX.Flipbook, FlipbookLayout = Enum.ParticleFlipbookLayout.Grid4x4,
		FlipbookMode = Enum.ParticleFlipbookMode.OneShot, Color = ColorSequence.new(PALE), LightEmission = 1,
		LightInfluence = 0, Rate = 6, Lifetime = NumberRange.new(0.8, 1.2), Speed = NumberRange.new(0),
		Size = NumberSequence.new(0.35 * L / 4), Shape = Enum.ParticleEmitterShape.Sphere,
		ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume })
	emitter(core, { Name = "FloatStars", Texture = TEX.Star5, Color = ColorSequence.new(GOLD), LightEmission = 0.8,
		LightInfluence = 0, Rate = 2, Lifetime = NumberRange.new(3, 4), Speed = NumberRange.new(0.1, 0.25),
		Acceleration = Vector3.new(0, 0.15, 0), RotSpeed = NumberRange.new(-40, 40),
		Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(0.2, 0.25 * L / 4),
			NumberSequenceKeypoint.new(1, 0) }), Shape = Enum.ParticleEmitterShape.Sphere,
		ShapeStyle = Enum.ParticleEmitterShapeStyle.Surface })

	-- 3) วงเวทย์บนพื้น (Decal บน part บาง ๆ หมุนช้า)
	local ground = Instance.new("Part")
	ground.Name = "GroundCircle"
	ground.Size = Vector3.new(L * 2.3, 0.05, L * 2.3)
	ground.Transparency = 1
	weldless(ground)
	local decal = Instance.new("Decal")
	decal.Texture = TEX.GroundCircle
	decal.Face = Enum.NormalId.Top
	decal.Color3 = Color3.new(1.6, 1.2, 0.7) -- >1 = เรืองแสง
	decal.Parent = ground
	ground.Parent = folder

	-- 4) วงโคจร + ดาวเคราะห์ + Beam ละอองตามวง
	local rings = {}
	for _, r in RINGS do
		local ring = (templates:FindFirstChild(r.template) :: MeshPart):Clone()
		local R = r.radius * L * 0.5
		ring.Size = ring.Size * (R / (ring.Size.X * 0.5))
		weldless(ring)
		ring.Parent = folder
		local planets = {}
		for _, p in r.planets do
			local shell = (templates:FindFirstChild("Planet") :: MeshPart):Clone()
			shell.Size = shell.Size * (L / 10)
			weldless(shell)
			shell.Parent = folder
			local coreMesh: BasePart? = nil
			if p[2] then
				coreMesh = (templates:FindFirstChild(p[2]) :: MeshPart):Clone()
				;(coreMesh :: BasePart).Size = (coreMesh :: BasePart).Size * (L / 10)
				weldless(coreMesh :: BasePart)
				;(coreMesh :: BasePart).Parent = folder
			end
			-- ละอองตามหลังดาวเคราะห์
			local a0 = Instance.new("Attachment")
			a0.Parent = shell
			local trail = Instance.new("Trail")
			trail.Attachment0 = a0
			local a1 = Instance.new("Attachment")
			a1.Position = Vector3.new(0, shell.Size.Y * 0.3, 0)
			a1.Parent = shell
			trail.Attachment1 = a1
			trail.Texture = TEX.RingTrail
			trail.LightEmission = 1
			trail.Lifetime = 0.9
			trail.Color = ColorSequence.new(GOLD)
			trail.Transparency = NumberSequence.new(0, 1)
			trail.Parent = shell
			table.insert(planets, { angle = p[1], shell = shell, core = coreMesh })
		end
		table.insert(rings, { def = r, part = ring, R = R, planets = planets })
	end

	-- 5) หมุนทุกเฟรม (client เท่านั้น ไม่ส่งผ่าน network)
	local t0 = os.clock()
	local conn = RunService.RenderStepped:Connect(function()
		if not pig.Parent then
			return
		end
		local t = os.clock() - t0
		local base = pig:GetPivot() * CFrame.new(centerOffset)
		core.CFrame = base
		ground.CFrame = pig:GetPivot() * CFrame.new(0, -size.Y * 0.5 + 0.03, 0) * CFrame.Angles(0, t * 0.6, 0)
		light.Brightness = 2.2 + 0.4 * math.sin(t * 2.5)
		for _, ring in rings do
			local d = ring.def
			local tilt = CFrame.Angles(math.rad(d.tilt.X), math.rad(d.tilt.Y), math.rad(d.tilt.Z))
			local spinA = t * d.speed * math.pi * 2
			-- mesh วงอยู่บนระนาบ XY ของ Blender -> หมุน 90° ให้อยู่ในระนาบ XZ ของ Roblox
			ring.part.CFrame = base * tilt * CFrame.Angles(0, spinA, 0) * CFrame.Angles(math.rad(90), 0, 0)
			for i, p in ring.planets do
				local a = p.angle + spinA
				local pos = base * tilt * CFrame.new(math.cos(a) * ring.R, 0, -math.sin(a) * ring.R)
				p.shell.CFrame = pos
				if p.core then
					p.core.CFrame = pos * CFrame.Angles(0, t * (i % 2 == 0 and 2 or -2), 0)
				end
			end
		end
	end)

	local handle = {}
	function handle:Destroy()
		conn:Disconnect()
		folder:Destroy()
	end
	return handle
end

return Aura
