-- P030 Mecha Pig <-> White Tiger V2: template installer (run in Edit mode).
-- Builds ServerStorage.AssetTemplates.Pigs.Limited.P030_MechaTigerV2 from the uploaded rig + AnimSaves,
-- sets the PBR maps, and adds the Roblox-side VFX (all disabled; ImportedPigSkin drives them).
local RIG_ASSET = 135548562142122
local ANIM_ASSET = 77354887187798
local MAPS = {
	Color = "rbxassetid://131979443413416",
	Normal = "rbxassetid://114757237778229",
	Rough = "rbxassetid://125783009023320",
	Metal = "rbxassetid://120984129630733",
	Emissive = "rbxassetid://132852456542886",
}
local TEX = {
	Ring = "rbxassetid://94277561701079",
	Sigil = "rbxassetid://111772099356211",
	Hex = "rbxassetid://117389825739622",
	Glow = "rbxassetid://81057301838675",
	Sparkle = "rbxassetid://135691831476461",
	Streak = "rbxassetid://70481746034386",
}
-- bone-local offsets (studs, Blender axes = the imported bones' local frame) from P030_Points.json
local POINTS = {
	Eye_L = {"Head_CTRL", Vector3.new(0.3876, -0.8185, 0.0049)},
	Eye_R = {"Head_CTRL", Vector3.new(-0.3876, -0.8185, 0.0049)},
	Mouth = {"Head_CTRL", Vector3.new(0, -0.826, -0.4543)},
	Core = {"Energy_Core_CTRL", Vector3.zero},
	Back = {"Spine_03", Vector3.zero},
	Paw_FL = {"Leg_FL_Paw", Vector3.new(0, -0.14, -0.014)},
	Paw_FR = {"Leg_FR_Paw", Vector3.new(0, -0.14, -0.014)},
	Paw_RL = {"Leg_RL_Paw", Vector3.new(0, -0.14, -0.014)},
	Paw_RR = {"Leg_RR_Paw", Vector3.new(0, -0.14, -0.014)},
	TailTip = {"Tail_14", Vector3.new(0, 0.0644, -0.121)},
}
local ICE = Color3.fromRGB(64, 214, 255)
local ICE_DEEP = Color3.fromRGB(20, 150, 255)
local WHITE = Color3.fromRGB(235, 252, 255)

local IS = game:GetService("InsertService")
local limited = game:GetService("ServerStorage"):WaitForChild("AssetTemplates"):WaitForChild("Pigs"):WaitForChild("Limited")
local old = limited:FindFirstChild("P030_MechaTigerV2")
if old then old:Destroy() end

local pack = IS:LoadAsset(RIG_ASSET)
local model = pack:FindFirstChildWhichIsA("Model")
model.Name = "P030_MechaTigerV2"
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
end
for _, mp in ipairs(model:GetChildren()) do
	if mp:IsA("MeshPart") then
		mp.Anchored = false
		mp.CanCollide, mp.CanTouch, mp.CanQuery = false, false, false
		mp.Massless = true
		mp.Color = Color3.new(1, 1, 1)
		local o = mp:FindFirstChildOfClass("SurfaceAppearance")
		if o then o:Destroy() end
		local sa = Instance.new("SurfaceAppearance")
		sa.ColorMap, sa.NormalMap, sa.RoughnessMap, sa.MetalnessMap = MAPS.Color, MAPS.Normal, MAPS.Rough, MAPS.Metal
		pcall(function()
			sa.EmissiveMaskContent = Content.fromUri(MAPS.Emissive)
			sa.EmissiveStrength = 1.6
			sa.EmissiveTint = Color3.new(1, 1, 1)
		end)
		sa.Parent = mp
	end
end
model.P030_TigerOnly.Transparency = 1

-- animations
local apack = IS:LoadAsset(ANIM_ASSET)
local saves = apack:FindFirstChild("AnimSaves", true)
assert(saves, "AnimSaves folder missing in asset")
saves.Parent = model
apack:Destroy()
if not model:FindFirstChildOfClass("AnimationController") then
	Instance.new("AnimationController").Parent = model
end

-- attachments on bones
local att = {}
for name, v in pairs(POINTS) do
	local a = Instance.new("Attachment")
	a.Name = "P030_" .. name
	a.Position = v[2]
	a.Parent = bones[v[1]]
	att[name] = a
end
local function rootAtt(name, pos)
	local a = Instance.new("Attachment")
	a.Name = name
	a.Position = pos
	a.Parent = root
	return a
end
local function nseq(points)
	local kp = {}
	for _, p in ipairs(points) do table.insert(kp, NumberSequenceKeypoint.new(p[1], p[2])) end
	return NumberSequence.new(kp)
end
local function cseq(a, b) return ColorSequence.new(a, b or a) end
local function emitter(name, parent, props)
	local e = Instance.new("ParticleEmitter")
	e.Name = name
	e.LightEmission = 1
	e.LightInfluence = 0
	e.Enabled = false
	for k, v in pairs(props) do e[k] = v end
	e.Parent = parent
	return e
end

local ground = rootAtt("P030_FXGround", Vector3.new(0, 0.08, 0))
local center = rootAtt("P030_FXCenter", Vector3.new(0, 2.2, 0))
local top = rootAtt("P030_FXTop", Vector3.new(0, 11, 0))

-- core glow + electric sparks + steam vents
local light = Instance.new("PointLight")
light.Name = "P030_CoreLight"
light.Color = ICE
light.Brightness = 0.6
light.Range = 8
light.Shadows = false
light.Parent = att.Core
emitter("P030_Sparks", att.Core, {
	Texture = TEX.Sparkle, Color = cseq(WHITE, ICE_DEEP), Rate = 55,
	Lifetime = NumberRange.new(0.2, 0.45), Speed = NumberRange.new(5, 12), SpreadAngle = Vector2.new(180, 180),
	Size = nseq({{0, 0.16}, {0.4, 0.26}, {1, 0}}), Transparency = nseq({{0, 0}, {0.7, 0.3}, {1, 1}}), Drag = 2,
})
emitter("P030_Steam", center, {
	Color = cseq(Color3.fromRGB(215, 240, 255)), LightEmission = 0.3, Rate = 16,
	Lifetime = NumberRange.new(0.4, 0.7), Speed = NumberRange.new(1.5, 3.5), SpreadAngle = Vector2.new(70, 70),
	Size = nseq({{0, 0.3}, {0.5, 0.8}, {1, 1.3}}), Transparency = nseq({{0, 0.65}, {0.6, 0.82}, {1, 1}}),
})
-- rising energy motes
emitter("P030_Motes", ground, {
	Texture = TEX.Sparkle, Color = cseq(WHITE, ICE), Rate = 40, EmissionDirection = Enum.NormalId.Top,
	Shape = Enum.ParticleEmitterShape.Disc, ShapeInOut = Enum.ParticleEmitterShapeInOut.Outward,
	Lifetime = NumberRange.new(1.0, 1.8), Speed = NumberRange.new(2, 4.5), SpreadAngle = Vector2.new(8, 8),
	Size = nseq({{0, 0}, {0.2, 0.2}, {1, 0}}), Transparency = nseq({{0, 0.1}, {1, 1}}),
})
-- spinning floor sigil (one flat particle, emitted at transform start)
emitter("P030_Sigil", ground, {
	Texture = TEX.Sigil, Color = cseq(ICE), Orientation = Enum.ParticleOrientation.VelocityPerpendicular,
	EmissionDirection = Enum.NormalId.Top, Speed = NumberRange.new(0.01), Rate = 0, Enabled = true,
	Lifetime = NumberRange.new(5.0), RotSpeed = NumberRange.new(40), Rotation = NumberRange.new(0, 360),
	Size = nseq({{0, 3}, {0.08, 9.5}, {0.85, 9.5}, {1, 10.5}}),
	Transparency = nseq({{0, 1}, {0.08, 0.15}, {0.85, 0.3}, {1, 1}}), LockedToPart = true,
})
-- ground shockwave rings
emitter("P030_Shock", ground, {
	Texture = TEX.Ring, Color = cseq(WHITE, ICE), Orientation = Enum.ParticleOrientation.VelocityPerpendicular,
	EmissionDirection = Enum.NormalId.Top, Speed = NumberRange.new(0.05), Rate = 0, Enabled = true,
	Lifetime = NumberRange.new(0.55, 0.7), Size = nseq({{0, 1}, {0.5, 7}, {1, 11}}),
	Transparency = nseq({{0, 0.05}, {0.6, 0.45}, {1, 1}}), LockedToPart = true,
})
-- energy burst flash (glow sprites) at the form swap
emitter("P030_Burst", center, {
	Texture = TEX.Glow, Color = ColorSequence.new({ColorSequenceKeypoint.new(0, WHITE), ColorSequenceKeypoint.new(1, ICE)}),
	Rate = 0, Enabled = true, Lifetime = NumberRange.new(0.35, 0.6), Speed = NumberRange.new(0.1),
	Size = nseq({{0, 2}, {0.3, 9}, {1, 12}}), Transparency = nseq({{0, 0.05}, {0.5, 0.5}, {1, 1}}), LockedToPart = true,
})
emitter("P030_BurstSparks", center, {
	Texture = TEX.Sparkle, Color = cseq(WHITE, ICE), Rate = 0, Enabled = true,
	Lifetime = NumberRange.new(0.4, 0.9), Speed = NumberRange.new(10, 20), Drag = 4, SpreadAngle = Vector2.new(180, 180),
	Size = nseq({{0, 0.35}, {1, 0}}), Transparency = nseq({{0, 0}, {1, 1}}),
})
-- roar rings out of the mouth (head forward = bone -Y)
emitter("P030_RoarRings", att.Mouth, {
	Texture = TEX.Ring, Color = cseq(WHITE, ICE), Orientation = Enum.ParticleOrientation.VelocityPerpendicular,
	EmissionDirection = Enum.NormalId.Bottom, Speed = NumberRange.new(9, 9), Rate = 0, Enabled = true,
	Lifetime = NumberRange.new(0.6), Size = nseq({{0, 0.6}, {1, 5.5}}), Transparency = nseq({{0, 0}, {0.6, 0.35}, {1, 1}}),
	Drag = 2,
})
-- light pillar
local pillar = Instance.new("Beam")
pillar.Name = "P030_Pillar"
pillar.Attachment0, pillar.Attachment1 = ground, top
pillar.Texture = TEX.Glow
pillar.TextureMode = Enum.TextureMode.Stretch
pillar.FaceCamera = true
pillar.Width0, pillar.Width1 = 6.5, 3.5
pillar.LightEmission = 1
pillar.LightInfluence = 0
pillar.Color = cseq(ICE, WHITE)
pillar.Transparency = nseq({{0, 0.55}, {0.5, 0.7}, {1, 1}})
pillar.Enabled = false
pillar.Parent = root
-- eye flares (horizontal streaks)
for _, s in ipairs({"L", "R"}) do
	local e = att["Eye_" .. s]
	local a0 = Instance.new("Attachment")
	a0.Name = "P030_EyeStreakA_" .. s
	a0.Position = e.Position + Vector3.new(0.6, 0, 0)
	a0.Parent = e.Parent
	local a1 = Instance.new("Attachment")
	a1.Name = "P030_EyeStreakB_" .. s
	a1.Position = e.Position - Vector3.new(0.6, 0, 0)
	a1.Parent = e.Parent
	local b = Instance.new("Beam")
	b.Name = "P030_EyeFlare_" .. s
	b.Attachment0, b.Attachment1 = a0, a1
	b.Texture = TEX.Glow
	b.TextureMode = Enum.TextureMode.Stretch
	b.FaceCamera = true
	b.Width0, b.Width1 = 0.16, 0.16
	b.LightEmission = 1
	b.LightInfluence = 0
	b.Color = cseq(WHITE, ICE)
	b.Transparency = nseq({{0, 1}, {0.5, 0}, {1, 1}})
	b.Enabled = false
	b.Parent = e
end
-- run trails from the paws and tail tip
local function trailAt(a, name, w)
	local a0 = Instance.new("Attachment")
	a0.Name = name .. "_Top"
	a0.Position = a.Position + Vector3.new(0, 0, w)
	a0.Parent = a.Parent
	local a1 = Instance.new("Attachment")
	a1.Name = name .. "_Bot"
	a1.Position = a.Position - Vector3.new(0, 0, w)
	a1.Parent = a.Parent
	local t = Instance.new("Trail")
	t.Name = name
	t.Attachment0, t.Attachment1 = a0, a1
	t.Texture = TEX.Streak
	t.Lifetime = 0.35
	t.MinLength = 0.05
	t.FaceCamera = true
	t.LightEmission = 1
	t.LightInfluence = 0
	t.Color = cseq(WHITE, ICE)
	t.Transparency = nseq({{0, 0.15}, {1, 1}})
	t.WidthScale = nseq({{0, 1}, {1, 0.1}})
	t.Enabled = false
	t.Parent = a.Parent
end
for _, lg in ipairs({"FL", "FR", "RL", "RR"}) do trailAt(att["Paw_" .. lg], "P030_Trail_" .. lg, 0.12) end
trailAt(att.TailTip, "P030_Trail_Tail", 0.1)

-- hex shield + core burst sphere (welded to the RootPart, hidden until used)
local function shell(name, mat, tr, size, pos)
	local p = Instance.new("Part")
	p.Name = name
	p.Shape = Enum.PartType.Ball
	p.Material = mat
	p.Color = ICE
	p.Size = size
	p.Transparency = 1
	p.CanCollide, p.CanTouch, p.CanQuery = false, false, false
	p.CastShadow = false
	p.Massless = true
	p.Anchored = false
	p.CFrame = root.CFrame * CFrame.new(pos)
	p.Parent = model
	local w = Instance.new("WeldConstraint")
	w.Part0, w.Part1 = root, p
	w.Parent = p
	return p
end
shell("P030_HexShield", Enum.Material.ForceField, 1, Vector3.new(8.6, 8.6, 8.6), Vector3.new(0, 2.6, 0))
local burst = shell("P030_BurstSphere", Enum.Material.Neon, 1, Vector3.new(1, 1, 1), Vector3.new(0, 2.2, 0))
burst.Color = WHITE

model:SetAttribute("BreedId", "P030")
model:SetAttribute("Rarity", "Limited")
model:SetAttribute("Species", "MechaTigerV2")
model:SetAttribute("MechaTigerVersion", 2)
model:SetAttribute("SwapToTiger", 2.133)      -- TransformAmount crosses 0.5 (Transform_Pig_To_Tiger)
model:SetAttribute("SwapToPig", 2.867)        -- TransformAmount crosses 0.5 (Transform_Tiger_To_Pig)
model:SetAttribute("SourceAssetId", RIG_ASSET)
model:SetAttribute("AnimSavesAssetId", ANIM_ASSET)
model:SetAttribute("GroundOffsetFromMesh", Vector3.zero)
model:PivotTo(CFrame.new())
model.Parent = limited
local n = 0
for _ in pairs(bones) do n += 1 end
return ("template ok: %s bones=%d clips=%d"):format(model:GetFullName(), n, #saves:GetChildren())
