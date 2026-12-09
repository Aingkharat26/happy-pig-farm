-- P021 Celestial Star Princess Pig (built in Blender as P027): template installer (run in Edit mode).
-- Builds ServerStorage.AssetTemplates.Pigs.Special.P021_CelestialStarPrincess from the uploaded rig + AnimSaves,
-- sets the PBR maps, colours the aura meshes and adds the aura light / particles.
-- The aura rings / stars / ground circle are skinned to Aura_* bones that ImportedPigSkin spins every frame.
local RIG_ASSET = 128604321029624
local ANIM_ASSET = 128396405015282
local MAPS = {
	Body = {Color = "rbxassetid://73795085641399", Rough = "rbxassetid://134967260249720",
		Metal = "rbxassetid://114701514300311", Emissive = "rbxassetid://89175881276970", Glow = 1.2},
	Collar = {Color = "rbxassetid://76314456484399", Rough = "rbxassetid://78286768943345",
		Metal = "rbxassetid://116060343313817", Emissive = "rbxassetid://116881091941391", Glow = 1.0},
	Cuffs = {Color = "rbxassetid://132594570824026", Rough = "rbxassetid://135793696246500",
		Metal = "rbxassetid://138807645448068", Emissive = "rbxassetid://140217564503731", Glow = 0.6},
	Tiara = {Color = "rbxassetid://81200318483082", Rough = "rbxassetid://75503916197193",
		Metal = "rbxassetid://121344875092086", Emissive = "rbxassetid://130056352876355", Glow = 1.6},
}
local TEX = {
	Dust = "rbxassetid://132289028589529",
	Flipbook = "rbxassetid://117217093629112",
	Glow = "rbxassetid://125742611731763",
	Sparkle = "rbxassetid://121354712709448",
	Star = "rbxassetid://94078402300613",
}
local GOLD = Color3.fromRGB(255, 186, 96)
local GOLD_PALE = Color3.fromRGB(255, 226, 160)
local LAV = Color3.fromRGB(186, 172, 255)
local AURA_C = Vector3.new(0, 2.12, -0.1325) -- aura centre in RootPart space (studs, from P021_Export.json)

local IS = game:GetService("InsertService")
local pigs = game:GetService("ServerStorage"):WaitForChild("AssetTemplates"):WaitForChild("Pigs")
local special = pigs:FindFirstChild("Special")
if not special then
	special = Instance.new("Folder")
	special.Name = "Special"
	special.Parent = pigs
end
local old = special:FindFirstChild("P021_CelestialStarPrincess")
if old then old:Destroy() end

local pack = IS:LoadAsset(RIG_ASSET)
local model = pack:FindFirstChildWhichIsA("Model")
model.Name = "P021_CelestialStarPrincess"
model.Parent = nil
pack:Destroy()

local root = model:WaitForChild("RootPart")
root.Anchored = true
root.CanCollide, root.CanTouch, root.CanQuery = false, false, false
root.Transparency = 1
model.PrimaryPart = root

local function surface(mp, m)
	local sa = Instance.new("SurfaceAppearance")
	sa.ColorMap, sa.RoughnessMap, sa.MetalnessMap = m.Color, m.Rough, m.Metal
	pcall(function()
		sa.EmissiveMaskContent = Content.fromUri(m.Emissive)
		sa.EmissiveStrength = m.Glow
		sa.EmissiveTint = GOLD_PALE
	end)
	sa.Parent = mp
end
local LOOK = {
	P021_Glow = {Enum.Material.Neon, GOLD_PALE, 0},
	P021_AuraGold = {Enum.Material.Neon, GOLD, 0},
	P021_AuraHalo = {Enum.Material.Neon, Color3.fromRGB(255, 160, 70), 0.82},
	P021_AuraLav = {Enum.Material.Neon, LAV, 0.1},
	P021_AuraGlass = {Enum.Material.Glass, Color3.fromRGB(215, 230, 255), 0.45},
	P021_AuraGround = {Enum.Material.Neon, GOLD, 0.3},
}
for _, mp in ipairs(model:GetChildren()) do
	if mp:IsA("MeshPart") then
		mp.Anchored = false
		mp.CanCollide, mp.CanTouch, mp.CanQuery = false, false, false
		mp.Massless = true
		mp.Color = Color3.new(1, 1, 1)
		for _, o in ipairs(mp:GetChildren()) do
			if o:IsA("SurfaceAppearance") then o:Destroy() end
		end
		local part = mp.Name:gsub("^P021_", "")
		if MAPS[part] then
			surface(mp, MAPS[part])
		elseif LOOK[mp.Name] then
			local l = LOOK[mp.Name]
			mp.Material, mp.Color, mp.Transparency = l[1], l[2], l[3]
			mp.CastShadow = false
			if mp.Name == "P021_AuraGlass" then mp.Reflectance = 0.25 end
			mp:SetAttribute("P021Aura", true)
		end
	end
end

-- farm clips
local apack = IS:LoadAsset(ANIM_ASSET)
local saves = apack:FindFirstChild("AnimSaves", true)
assert(saves, "AnimSaves folder missing in asset")
saves.Parent = model
apack:Destroy()
if not model:FindFirstChildOfClass("AnimationController") then
	Instance.new("AnimationController").Parent = model
end

-- aura volume (invisible ball around the pig) for light + particles
local vol = Instance.new("Part")
vol.Name = "P021_AuraVolume"
vol.Shape = Enum.PartType.Ball
vol.Size = Vector3.new(5.2, 5.2, 5.2)
vol.Transparency = 1
vol.CanCollide, vol.CanTouch, vol.CanQuery = false, false, false
vol.CastShadow = false
vol.Massless = true
vol.Anchored = false
vol.CFrame = root.CFrame * CFrame.new(AURA_C)
vol.Parent = model
local weld = Instance.new("WeldConstraint")
weld.Part0, weld.Part1 = root, vol
weld.Parent = vol

local light = Instance.new("PointLight")
light.Name = "P021_AuraLight"
light.Color = Color3.fromRGB(255, 185, 110)
light.Brightness = 1.6
light.Range = 9
light.Shadows = false
light.Parent = vol

local function nseq(points)
	local kp = {}
	for _, p in ipairs(points) do table.insert(kp, NumberSequenceKeypoint.new(p[1], p[2])) end
	return NumberSequence.new(kp)
end
local function emitter(name, props)
	local e = Instance.new("ParticleEmitter")
	e.Name = name
	e.LightEmission = 1
	e.LightInfluence = 0
	for k, v in pairs(props) do e[k] = v end
	e.Parent = vol
	return e
end
emitter("P021_Stardust", {
	Texture = TEX.Dust, Color = ColorSequence.new(GOLD, GOLD_PALE), Rate = 28,
	Shape = Enum.ParticleEmitterShape.Sphere, ShapeStyle = Enum.ParticleEmitterShapeStyle.Surface,
	ShapeInOut = Enum.ParticleEmitterShapeInOut.Outward,
	Lifetime = NumberRange.new(1.5, 2.8), Speed = NumberRange.new(0.15, 0.45),
	Size = nseq({{0, 0.16}, {1, 0}}), Transparency = nseq({{0, 0.1}, {0.7, 0.3}, {1, 1}}),
})
emitter("P021_Sparkles", {
	Texture = TEX.Flipbook, Color = ColorSequence.new(Color3.new(1, 1, 1)), Rate = 6,
	Shape = Enum.ParticleEmitterShape.Sphere, ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume,
	Lifetime = NumberRange.new(0.8, 1.2), Speed = NumberRange.new(0), Size = NumberSequence.new(0.6),
	Transparency = nseq({{0, 0}, {1, 0.2}}), FlipbookLayout = Enum.ParticleFlipbookLayout.Grid4x4,
	FlipbookMode = Enum.ParticleFlipbookMode.OneShot,
})
emitter("P021_FloatStars", {
	Texture = TEX.Star, Color = ColorSequence.new(GOLD_PALE, GOLD), Rate = 2,
	Shape = Enum.ParticleEmitterShape.Sphere, ShapeStyle = Enum.ParticleEmitterShapeStyle.Volume,
	Lifetime = NumberRange.new(3, 4), Speed = NumberRange.new(0.1, 0.3), Acceleration = Vector3.new(0, 0.35, 0),
	Size = nseq({{0, 0}, {0.25, 0.42}, {0.8, 0.42}, {1, 0}}), Transparency = nseq({{0, 0.2}, {1, 0.6}}),
	RotSpeed = NumberRange.new(-40, 40), Rotation = NumberRange.new(0, 360),
})

model:SetAttribute("BreedId", "P021")
model:SetAttribute("Rarity", "Special")
model:SetAttribute("Species", "CelestialStarPrincessPig")
model:SetAttribute("CelestialAura", true)
model:SetAttribute("BuiltAs", "P027")
model:SetAttribute("SourceAssetId", RIG_ASSET)
model:SetAttribute("AnimSavesAssetId", ANIM_ASSET)
model:SetAttribute("GroundOffsetFromMesh", Vector3.zero)
model:PivotTo(CFrame.new())
model.Parent = special
local n = 0
for _, d in ipairs(model:GetDescendants()) do
	if d:IsA("Bone") then n += 1 end
end
return ("template ok: %s bones=%d clips=%d"):format(model:GetFullName(), n, #saves:GetChildren())
