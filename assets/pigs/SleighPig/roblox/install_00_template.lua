-- P025 Christmas Magic Sleigh Pig: template + VFX installer (run in Edit mode).
-- Loads the rigged FBX asset, builds ServerStorage.AssetTemplates.Pigs.Limited.P025_SleighPig,
-- adds Roblox-side VFX (ParticleEmitter / Trail / Beam / PointLight) on the VFX bones.
local ASSET_ID = 74851163413493
local TEX = {
	Snowflake = "rbxassetid://124099737920812",
	Glow = "rbxassetid://81057301838675",
	Sparkle = "rbxassetid://135691831476461",
	IceStreak = "rbxassetid://70481746034386",
}
local GOLD = Color3.fromRGB(255, 215, 106)   -- #FFD76A ring / magic
local ICE = Color3.fromRGB(101, 223, 255)    -- #65DFFF ice trail
local WHITE = Color3.fromRGB(255, 255, 255)  -- #FFFFFF snowflakes
local WARM = Color3.fromRGB(255, 196, 110)   -- lantern

local SS = game:GetService("ServerStorage")
local limited = SS:WaitForChild("AssetTemplates"):WaitForChild("Pigs"):WaitForChild("Limited")
local old = limited:FindFirstChild("P025_SleighPig")
if old then old:Destroy() end

local pack = game:GetService("InsertService"):LoadAsset(ASSET_ID)
local model = pack:FindFirstChildWhichIsA("Model")
model.Name = "P025_SleighPig"
model.Parent = nil
pack:Destroy()

local root = model:WaitForChild("RootPart")
root.Anchored = true
root.CanCollide, root.CanTouch, root.CanQuery = false, false, false
root.Transparency = 1
model.PrimaryPart = root

local bones = {}
for _, d in ipairs(model:GetDescendants()) do
	if d:IsA("Bone") then bones[d.Name] = d end
	if d:IsA("MeshPart") then
		d.Anchored = false
		d.CanCollide, d.CanTouch, d.CanQuery = false, false, false
		d.Massless = true
		d.CastShadow = d.Name ~= "P025_FX_Rings"
	end
end
-- the FBX import assigns the wrong atlas images, so use the uploaded 1024 maps directly
local MAPS = {
	Color = "rbxassetid://102111395754674",
	Metal = "rbxassetid://83619588303293",
	Rough = "rbxassetid://84947539185637",
	Emissive = "rbxassetid://116418715002378",
}
for _, mp in ipairs(model:GetChildren()) do
	if mp:IsA("MeshPart") then
		local old = mp:FindFirstChildOfClass("SurfaceAppearance")
		if old then old:Destroy() end
		local sa = Instance.new("SurfaceAppearance")
		sa.ColorMap, sa.MetalnessMap, sa.RoughnessMap = MAPS.Color, MAPS.Metal, MAPS.Rough
		pcall(function()
			sa.EmissiveMaskContent = Content.fromUri(MAPS.Emissive)
			sa.EmissiveStrength = 2.5
			sa.EmissiveTint = Color3.new(1, 1, 1)
		end)
		sa.Parent = mp
		mp.Color = Color3.new(1, 1, 1)
	end
end

-- the FBX importer drops unweighted leaf bones, so rebuild the VFX attachment bones here
-- (Blender head positions mapped to RootPart space: (x, y, z) -> (-x, z, y))
local VFX_BONES = {
	{"Transform_Center", "FX", Vector3.new(0, -0.05, 0.85)},
	{"Snow_Emitter", "SleighForm", Vector3.new(0, 1.0, 0.05)},
	{"Trail_Left", "SleighForm", Vector3.new(-0.50, 1.80, 0.10)},
	{"Trail_Right", "SleighForm", Vector3.new(0.50, 1.80, 0.10)},
	{"Lantern_Left", "Lantern_L", Vector3.new(-0.80, -0.92, 0.88)},
	{"Lantern_Right", "Lantern_R", Vector3.new(0.80, -0.92, 0.88)},
}
for _, v in ipairs(VFX_BONES) do
	local name, parentName, h = v[1], v[2], v[3]
	if not bones[name] then
		local parentBone = bones[parentName]
		local b = Instance.new("Bone")
		b.Name = name
		b.Parent = parentBone
		b.CFrame = parentBone.WorldCFrame:ToObjectSpace(root.CFrame * CFrame.new(-h.X, h.Z, h.Y))
		bones[name] = b
	end
end
model.P025_SleighForm.Transparency = 1
model.P025_FX_Rings.Transparency = 1

model:SetAttribute("BreedId", "P025")
model:SetAttribute("Rarity", "Limited")
model:SetAttribute("Species", "SleighPig")
model:SetAttribute("GroundOffsetFromMesh", Vector3.zero)
model:SetAttribute("TransformForm", "Pig")
model:SetAttribute("Controller", "ReplicatedStorage.Shared.Modules.SleighPigController")

local function seq(a, b) return ColorSequence.new(a, b or a) end
local function nseq(points)
	local kp = {}
	for _, p in ipairs(points) do table.insert(kp, NumberSequenceKeypoint.new(p[1], p[2])) end
	return NumberSequence.new(kp)
end
local function att(parentBone, name, worldOffset)
	local a = Instance.new("Attachment")
	a.Name = name
	a.Parent = parentBone
	a.CFrame = parentBone.WorldCFrame:ToObjectSpace(CFrame.new(parentBone.WorldPosition + worldOffset))
	return a
end

-- snow (spec: Rate 40-60, Lifetime 1.5-3, Speed 1-3, Acceleration (0,-4,0), Rotation 0-360, LockedToPart false)
local snow = Instance.new("ParticleEmitter")
snow.Name = "SnowFall"
snow.Texture = TEX.Snowflake
snow.Color = seq(WHITE)
snow.LightEmission = 0.6
snow.LightInfluence = 0.3
snow.Rate = 50
snow.Lifetime = NumberRange.new(1.5, 3)
snow.Speed = NumberRange.new(1, 3)
snow.Acceleration = Vector3.new(0, -4, 0)
snow.Drag = 0.6
snow.Rotation = NumberRange.new(0, 360)
snow.RotSpeed = NumberRange.new(-90, 90)
snow.SpreadAngle = Vector2.new(70, 70)
snow.Size = nseq({{0, 0.22}, {0.7, 0.18}, {1, 0.05}})
snow.Transparency = nseq({{0, 0.05}, {0.75, 0.25}, {1, 1}})
snow.LockedToPart = false
snow.Enabled = false
snow.Parent = bones.Snow_Emitter

-- ice trails behind the runners: Trail (real movement) + Beam (in-place flight streak)
for _, side in ipairs({"Left", "Right"}) do
	local b = bones["Trail_" .. side]
	local a0 = att(b, "IceTrailTop", Vector3.new(0, 0.10, 0))
	local a1 = att(b, "IceTrailBottom", Vector3.new(0, -0.10, 0))
	local tr = Instance.new("Trail")
	tr.Name = "IceTrail"
	tr.Attachment0, tr.Attachment1 = a0, a1
	tr.Texture = TEX.IceStreak
	tr.TextureMode = Enum.TextureMode.Stretch
	tr.Lifetime = 1.1
	tr.MinLength = 0.05
	tr.FaceCamera = true
	tr.LightEmission = 1
	tr.LightInfluence = 0
	tr.Color = ColorSequence.new({ColorSequenceKeypoint.new(0, WHITE), ColorSequenceKeypoint.new(0.25, ICE), ColorSequenceKeypoint.new(1, ICE)})
	tr.Transparency = nseq({{0, 0.1}, {0.6, 0.45}, {1, 1}})
	tr.WidthScale = nseq({{0, 1}, {1, 0.15}})
	tr.Enabled = false
	tr.Parent = b
	local tail = att(b, "IceStreakEnd", Vector3.new(0, -0.35, 3.6))
	local beam = Instance.new("Beam")
	beam.Name = "IceStreak"
	beam.Attachment0, beam.Attachment1 = b, tail
	beam.Texture = TEX.IceStreak
	beam.TextureMode = Enum.TextureMode.Stretch
	beam.TextureSpeed = 1.6
	beam.TextureLength = 1
	beam.FaceCamera = true
	beam.Width0, beam.Width1 = 0.34, 0.06
	beam.CurveSize0, beam.CurveSize1 = 0.4, -0.3
	beam.LightEmission = 1
	beam.LightInfluence = 0
	beam.Color = ColorSequence.new({ColorSequenceKeypoint.new(0, WHITE), ColorSequenceKeypoint.new(0.2, ICE), ColorSequenceKeypoint.new(1, ICE)})
	beam.Transparency = nseq({{0, 0.05}, {0.7, 0.55}, {1, 1}})
	beam.Segments = 12
	beam.Enabled = false
	beam.Parent = b
	local frost = Instance.new("ParticleEmitter")
	frost.Name = "FrostSparkle"
	frost.Texture = TEX.Sparkle
	frost.Color = seq(ICE, WHITE)
	frost.LightEmission = 1
	frost.Rate = 14
	frost.Lifetime = NumberRange.new(0.6, 1.1)
	frost.Speed = NumberRange.new(0.4, 1.2)
	frost.SpreadAngle = Vector2.new(180, 180)
	frost.Size = nseq({{0, 0}, {0.25, 0.22}, {1, 0}})
	frost.Transparency = nseq({{0, 0.1}, {1, 1}})
	frost.Acceleration = Vector3.new(0, -1, 0)
	frost.LockedToPart = false
	frost.Enabled = false
	frost.Parent = b
end

-- transformation magic at Transform_Center
local tc = bones.Transform_Center
local swirl = Instance.new("ParticleEmitter")
swirl.Name = "MagicSwirl"
swirl.Texture = TEX.Sparkle
swirl.Color = ColorSequence.new({ColorSequenceKeypoint.new(0, WHITE), ColorSequenceKeypoint.new(0.3, GOLD), ColorSequenceKeypoint.new(1, GOLD)})
swirl.LightEmission = 1
swirl.LightInfluence = 0
swirl.Rate = 70
swirl.Lifetime = NumberRange.new(0.5, 1.0)
swirl.Speed = NumberRange.new(2, 4)
swirl.SpreadAngle = Vector2.new(180, 180)
swirl.Drag = 3
swirl.RotSpeed = NumberRange.new(-180, 180)
swirl.Size = nseq({{0, 0}, {0.2, 0.38}, {1, 0}})
swirl.Transparency = nseq({{0, 0}, {1, 1}})
swirl.Enabled = false
swirl.Parent = tc

local burst = Instance.new("ParticleEmitter")
burst.Name = "MagicBurst"
burst.Texture = TEX.Glow
burst.Color = ColorSequence.new({ColorSequenceKeypoint.new(0, WHITE), ColorSequenceKeypoint.new(0.4, GOLD), ColorSequenceKeypoint.new(1, ICE)})
burst.LightEmission = 1
burst.LightInfluence = 0
burst.Rate = 0
burst.Lifetime = NumberRange.new(0.35, 0.7)
burst.Speed = NumberRange.new(6, 11)
burst.Drag = 6
burst.SpreadAngle = Vector2.new(180, 180)
burst.Size = nseq({{0, 0.5}, {1, 0}})
burst.Transparency = nseq({{0, 0}, {1, 1}})
burst.Enabled = true
burst.Parent = tc

local snowBurst = Instance.new("ParticleEmitter")
snowBurst.Name = "SnowBurst"
snowBurst.Texture = TEX.Snowflake
snowBurst.Color = seq(WHITE)
snowBurst.LightEmission = 0.8
snowBurst.Rate = 0
snowBurst.Lifetime = NumberRange.new(1.0, 1.8)
snowBurst.Speed = NumberRange.new(3, 6)
snowBurst.Drag = 2
snowBurst.Acceleration = Vector3.new(0, -4, 0)
snowBurst.Rotation = NumberRange.new(0, 360)
snowBurst.RotSpeed = NumberRange.new(-120, 120)
snowBurst.SpreadAngle = Vector2.new(180, 180)
snowBurst.Size = nseq({{0, 0.3}, {1, 0.08}})
snowBurst.Transparency = nseq({{0, 0}, {0.8, 0.3}, {1, 1}})
snowBurst.Enabled = true
snowBurst.Parent = tc

local glow = Instance.new("PointLight")
glow.Name = "MagicGlow"
glow.Color = GOLD
glow.Brightness = 0
glow.Range = 14
glow.Shadows = false
glow.Enabled = true
glow.Parent = tc

local low = att(tc, "PillarBottom", Vector3.new(0, -0.9, 0))
local high = att(tc, "PillarTop", Vector3.new(0, 2.8, 0))
local pillar = Instance.new("Beam")
pillar.Name = "MagicPillar"
pillar.Attachment0, pillar.Attachment1 = low, high
pillar.Texture = TEX.Glow
pillar.TextureMode = Enum.TextureMode.Stretch
pillar.FaceCamera = true
pillar.Width0, pillar.Width1 = 2.6, 1.2
pillar.LightEmission = 1
pillar.LightInfluence = 0
pillar.Color = ColorSequence.new(GOLD, WHITE)
pillar.Transparency = nseq({{0, 0.4}, {0.6, 0.55}, {1, 1}})
pillar.Enabled = false
pillar.Parent = tc

-- glowing gold lanterns
for _, side in ipairs({"Left", "Right"}) do
	local b = bones["Lantern_" .. side]
	local l = Instance.new("PointLight")
	l.Name = "LanternLight"
	l.Color = WARM
	l.Brightness = 1.8
	l.Range = 7
	l.Shadows = false
	l.Enabled = false
	l.Parent = b
	local s = Instance.new("ParticleEmitter")
	s.Name = "LanternSparkle"
	s.Texture = TEX.Sparkle
	s.Color = seq(GOLD, WARM)
	s.LightEmission = 1
	s.Rate = 6
	s.Lifetime = NumberRange.new(0.5, 0.9)
	s.Speed = NumberRange.new(0.2, 0.6)
	s.SpreadAngle = Vector2.new(180, 180)
	s.Size = nseq({{0, 0}, {0.3, 0.16}, {1, 0}})
	s.Transparency = nseq({{0, 0.1}, {1, 1}})
	s.Enabled = false
	s.Parent = b
end

local saves = Instance.new("Folder")
saves.Name = "AnimSaves"
saves.Parent = model
if not model:FindFirstChildOfClass("AnimationController") then
	Instance.new("AnimationController").Parent = model
end
model:PivotTo(CFrame.new())
model.Parent = limited
return "template ok: " .. model:GetFullName()
