--[[
    install_fountain.lua
    Happy Pig Farm — Permanent Plaza Fountain + Toggleable Christmas Overlay Installer
    Target Place: [BETA TEST] HAPPY PIG FARM (placeId: 117448148254928)

    HOW TO RUN (Coordinator / Roblox Studio Command Bar or execute_luau):
    1. Upload & insert `SM_PlazaFountain_Base.glb` and `SM_PlazaFountain_XmasOverlay.glb`
       via Roblox Open Cloud / Studio Asset Import, and place them at:
         - ServerStorage.AssetTemplates.PlazaKit.SM_PlazaFountain_Base
         - ServerStorage.AssetTemplates.ChristmasOverlayKit.SM_PlazaFountain_XmasOverlay
       (OR set BASE_ASSET_ID / XMAS_ASSET_ID below to non-zero Roblox Asset IDs and this
        script will InsertService:LoadAsset() and store clean templates automatically!)
    2. Run this script. It is 100% idempotent (safe to re-run if geometry constants change).
]]

local InsertService = game:GetService("InsertService")
local ServerStorage = game:GetService("ServerStorage")

--------------------------------------------------------------------------------
-- 1. CONFIGURATION (update if base-builder / xmas-builder tweak anchor coords)
--------------------------------------------------------------------------------
local CONFIG = {
	-- Verified Roblox Cloud Asset IDs (uploaded & approved 2026-12-07)
	BASE_ASSET_ID = 132091381434123,
	XMAS_ASSET_ID = 79354062706314,

	-- Blender 1 stud = 0.28 m => Roblox import scale factor
	BLENDER_TO_STUD_SCALE = 1 / 0.28, -- 3.5714285714285716
	-- Guard threshold: if max horizontal extent < 9.0 studs, model is still in meters
	UNSCALED_MAX_EXTENT_THRESHOLD = 9.0,

	-- Exact Plaza Fountain center & ground height in HappyPigValley
	CENTER = Vector3.new(-10.356, 3.481, 13.035),
	FARMER_BEN_FALLBACK_POS = Vector3.new(-12.885, 3.496, 4.620),

	-- Verified project water textures (HANDOFF_CARE_AND_SHOWER_ANIMATIONS_2026-12-07.md)
	TEX_WATER_STREAM_BEAM = "rbxassetid://81358746261101", -- T_WaterStream_Beam
	TEX_WATER_BUBBLE_SOFT = "rbxassetid://104774186898746", -- T_WaterBubble_Soft

	-- Water surface colors (Christmas default; SeasonSwitcher toggles Default <-> Christmas)
	WATER_COLOR_CHRISTMAS = Color3.fromRGB(76, 226, 245),  -- #4CE2F5 icy turquoise
	WATER_GLOW_CHRISTMAS  = Color3.fromRGB(130, 242, 255),
	WATER_COLOR_DEFAULT   = Color3.fromRGB(89, 200, 240),  -- #59C8F0 sunlit sky blue
	WATER_GLOW_DEFAULT    = Color3.fromRGB(145, 224, 252),

	-- Shared Geometry Contract (stud offsets relative to CONFIG.CENTER.Y = 3.481)
	POOLS = {
		{ Name = "LowerBasinWater", YOffset = 2.05,  Radius = 6.62, Thickness = 0.24 },
		{ Name = "Tier2MidWater",   YOffset = 7.55,  Radius = 3.10, Thickness = 0.18 },
		{ Name = "Tier3UpperWater", YOffset = 10.95, Radius = 1.45, Thickness = 0.14 },
	},

	-- Tier 3 (4 nozzles) -> Tier 2 Mid Bowl water arcs (strictly monotonic outward r: 1.65 -> 2.04 -> 2.10 -> 2.35)
	UPPER_STREAMS = {
		AnglesDeg  = { 0, 90, 180, 270 },
		StartR     = 1.65,
		StartY     = 11.10,
		EndR       = 2.35,
		EndY       = 7.55,
		CurveSize0 = 0.42,
		CurveSize1 = 1.40,
		Width0     = 0.24,
		Width1     = 0.44,
		TexLength  = 1.8,
		TexSpeed   = 2.6,
		SplashRate = 4,
	},

	-- Tier 2 (8 spout lips) -> Lower Basin water arcs (strictly monotonic outward r: 3.45 -> 4.34 -> 4.68 -> 5.10)
	MID_STREAMS = {
		AnglesDeg  = { 0, 45, 90, 135, 180, 225, 270, 315 },
		StartR     = 3.45,
		StartY     = 7.75,
		EndR       = 5.10,
		EndY       = 2.05,
		CurveSize0 = 0.95,
		CurveSize1 = 2.35,
		Width0     = 0.34,
		Width1     = 0.62,
		TexLength  = 2.4,
		TexSpeed   = 2.2,
		SplashRate = 5,
	},

	-- Smooth cylindrical collision bounds for permanent stone fountain (no box-corner snagging)
	COLLIDERS = {
		{ Name = "LowerBasinCollider",  YBottom = 0.00, Height = 2.45, Radius = 7.75 },
		{ Name = "MidPedestalCollider", YBottom = 2.45, Height = 5.45, Radius = 3.35 },
		{ Name = "UpperColumnCollider", YBottom = 7.90, Height = 4.35, Radius = 1.60 },
	},

	-- Christmas Overlay Night Lights & Fairy Orbs (synced to build_xmas_overlay_report.json #14)
	FAIRY_LIGHTS = {
		-- Exact 16 garland swag positions (2 per swag, clear of 0/90/180/270 bows, 45/135/225/315 peaks, & 22.5+45k clusters)
		AnglesDeg = { 9, 36, 54, 81, 99, 126, 144, 171, 189, 216, 234, 261, 279, 306, 324, 351 },
		Radius    = 7.75,
		HeightY   = 1.475,
		OrbSize   = 0.34,
		Colors    = {
			Color3.fromRGB(255, 214, 112), -- warm gold
			Color3.fromRGB(255, 236, 178), -- soft festive cream-gold
		},
	},

	-- 4 subtle warm perimeter PointLights at diagonal swag peaks to illuminate plaza snow at Twilight
	GARLAND_CORNER_LIGHTS = {
		AnglesDeg  = { 45, 135, 225, 315 },
		Radius     = 8.05,
		YOffset    = 2.05,
		Color      = Color3.fromRGB(255, 206, 128),
		Brightness = 0.75,
		Range      = 13,
	},

	STAR_LIGHT = {
		YOffset         = 13.98, -- exact star center from build_xmas_overlay_report.json (star spans Y=12.55..15.50)
		OrbSize         = 0.50,
		OrbTransparency = 0.55,
		OrbColor        = Color3.fromRGB(255, 222, 118),
		LightColor      = Color3.fromRGB(255, 212, 120),
		Brightness      = 1.85,
		Range           = 26,
	},

	UNDERWATER_LIGHT = {
		YOffset    = 2.40,
		Color      = Color3.fromRGB(80, 232, 255),
		Brightness = 1.25,
		Range      = 18,
	},
}

--------------------------------------------------------------------------------
-- 2. HELPERS
--------------------------------------------------------------------------------
local function getOrCreateFolder(parent: Instance, name: string): Folder
	local existing = parent:FindFirstChild(name)
	if existing and existing:IsA("Folder") then
		return existing
	end
	local f = Instance.new("Folder")
	f.Name = name
	f.Parent = parent
	return f
end

-- Convert Blender polar angle (deg) & radius to Roblox XZ offset (Blender -Y == Roblox +Z)
local function polarXZ(radius: number, deg: number): (number, number)
	local rad = math.rad(deg)
	return radius * math.cos(rad), -radius * math.sin(rad)
end

-- Strip PackageLink, ensure Model wrapper, normalize scale to studs, inspect textures
local function prepareAssetModel(source: Instance, modelName: string, setCanCollide: boolean): Model
	local cloned = source:Clone()
	local model: Model
	if cloned:IsA("Model") then
		model = cloned
	else
		model = Instance.new("Model")
		cloned.Parent = model
	end
	model.Name = modelName

	-- Strip any PackageLink descendants
	local strippedLinks = 0
	for _, d in ipairs(model:GetDescendants()) do
		if d:IsA("PackageLink") then
			d:Destroy()
			strippedLinks += 1
		end
	end

	-- Zero out any camera-facing insert_asset rotation (e.g. Orientation.Y = -85.4 deg)
	-- BEFORE bounding-box measurement, scaling, snapping, or collider placement!
	model.PrimaryPart = nil -- ensure WorldPivot is always authoritative
	local refPart = model:FindFirstChildWhichIsA("MeshPart", true) or model:FindFirstChildWhichIsA("BasePart", true)
	if refPart then
		model.WorldPivot = refPart.CFrame
		model:PivotTo(CFrame.new(refPart.Position))
	end

	-- Check scale and scale up from Blender meters -> Roblox studs if needed
	local _, preSize = model:GetBoundingBox()
	local maxHoriz = math.max(preSize.X, preSize.Z)
	local scaled = false
	if maxHoriz < CONFIG.UNSCALED_MAX_EXTENT_THRESHOLD then
		model:ScaleTo(model:GetScale() * CONFIG.BLENDER_TO_STUD_SCALE)
		scaled = true
	end

	-- Configure BaseParts & audit SurfaceAppearance / TextureID
	local meshCount, missingTexCount = 0, 0
	for _, d in ipairs(model:GetDescendants()) do
		if d:IsA("BasePart") then
			d.Anchored = true
			d.CanCollide = setCanCollide
			d.CanTouch = false
			d.CanQuery = true
			d.CastShadow = true
			if d:IsA("MeshPart") then
				meshCount += 1
				local sa = d:FindFirstChildOfClass("SurfaceAppearance")
				local hasTex = (d.TextureID ~= "") or (sa ~= nil and sa.ColorMap ~= "")
				if not hasTex then
					missingTexCount += 1
					warn(string.format("[InstallFountain] WARNING: MeshPart '%s' in '%s' has no ColorMap/TextureID!", d:GetFullName(), modelName))
				end
			end
		end
	end

	local _, postSize = model:GetBoundingBox()
	print(string.format(
		"[InstallFountain] Prepared '%s': strippedLinks=%d, scaled=%s (%.2fx%.2fx%.2f -> %.2fx%.2fx%.2f studs), meshes=%d, missingTex=%d",
		modelName, strippedLinks, tostring(scaled),
		preSize.X, preSize.Y, preSize.Z,
		postSize.X, postSize.Y, postSize.Z,
		meshCount, missingTexCount
	))
	return model
end

-- Snap model so its XZ bounding-box center is at targetCenter.XZ and its minY sits flush on targetCenter.Y
local function snapModelFlushToCenter(model: Model, targetCenter: Vector3)
	local boxCF, boxSize = model:GetBoundingBox()
	local minY = boxCF.Position.Y - (boxSize.Y * 0.5)
	local delta = Vector3.new(
		targetCenter.X - boxCF.Position.X,
		targetCenter.Y - minY,
		targetCenter.Z - boxCF.Position.Z
	)
	local currentPivot = model:GetPivot()
	model:PivotTo(currentPivot + delta)
	model.WorldPivot = CFrame.new(targetCenter)
end

local function loadOrFetchTemplate(kitFolder: Folder, templateName: string, assetId: number): Model
	local existing = kitFolder:FindFirstChild(templateName)
	if existing then
		-- Ensure stored template is also clean (no PackageLink, scaled to studs)
		local cleaned = prepareAssetModel(existing, templateName, false)
		existing:Destroy()
		cleaned.Parent = kitFolder
		return cleaned
	end

	if assetId and assetId > 0 then
		local loaded = InsertService:LoadAsset(assetId)
		local inner = loaded:GetChildren()[1] or loaded
		local cleaned = prepareAssetModel(inner, templateName, false)
		cleaned.Parent = kitFolder
		loaded:Destroy()
		print(string.format("[InstallFountain] Loaded AssetId %d into %s", assetId, cleaned:GetFullName()))
		return cleaned
	end

	error(string.format(
		"[InstallFountain] Missing template '%s' in '%s' (and AssetId is 0). Insert the GLB first or set CONFIG Asset IDs.",
		templateName, kitFolder:GetFullName()
	))
end

-- Build a CFrame at `pos` whose RightVector (+X = Attachment.Axis) points along `axisDir`
local function cframeWithAxis(pos: Vector3, axisDir: Vector3, radialOut: Vector3): CFrame
	local xAxis = axisDir.Unit
	-- Horizontal tangent perpendicular to radialOut and World Y
	local tangent = Vector3.new(-radialOut.Z, 0, radialOut.X).Unit
	local zAxis = xAxis:Cross(tangent).Unit
	local yAxis = zAxis:Cross(xAxis).Unit
	return CFrame.fromMatrix(pos, xAxis, yAxis, zAxis)
end

--------------------------------------------------------------------------------
-- 3. LOCATE WORLD & PRESET CONTAINERS
--------------------------------------------------------------------------------
local world = workspace:WaitForChild("World")
local farmWorld = world:WaitForChild("FarmWorld")
local valley = farmWorld:WaitForChild("HappyPigValley")
local plaza = valley:WaitForChild("CommunityPlaza")
local pigFountain = plaza:FindFirstChild("PigFountain") or getOrCreateFolder(plaza, "PigFountain")

local seasonPresets = ServerStorage:WaitForChild("SeasonPresets")
local defaultPreset = seasonPresets:WaitForChild("Default")
local christmasPreset = seasonPresets:WaitForChild("Christmas")

local assetTemplates = getOrCreateFolder(ServerStorage, "AssetTemplates")
local plazaKit = getOrCreateFolder(assetTemplates, "PlazaKit")
local christmasOverlayKit = getOrCreateFolder(assetTemplates, "ChristmasOverlayKit")

local isChristmasActive = (workspace:GetAttribute("ActiveSeason") ~= "Default")

--------------------------------------------------------------------------------
-- 4. ARCHIVE LEGACY GOLDEN PIG MONUMENT (NON-DESTRUCTIVE)
--------------------------------------------------------------------------------
local legacyMonument = pigFountain:FindFirstChild("GoldenPigMonument")
if legacyMonument then
	local existingBackup = defaultPreset:FindFirstChild("LegacyGoldenPigMonument")
	if existingBackup then
		-- Already archived safely; remove duplicate from active plaza
		legacyMonument:Destroy()
		print("[InstallFountain] Removed active GoldenPigMonument (backup already exists at ServerStorage.SeasonPresets.Default.LegacyGoldenPigMonument).")
	else
		legacyMonument.Name = "LegacyGoldenPigMonument"
		legacyMonument.Parent = defaultPreset
		print("[InstallFountain] Archived GoldenPigMonument -> ServerStorage.SeasonPresets.Default.LegacyGoldenPigMonument.")
	end
else
	print("[InstallFountain] No active GoldenPigMonument in PigFountain (already archived or absent).")
end

--------------------------------------------------------------------------------
-- 5. FETCH / NORMALIZE TEMPLATES & INSTALL PERMANENT PlazaFountain_Base
--------------------------------------------------------------------------------
local baseTemplate = loadOrFetchTemplate(plazaKit, "SM_PlazaFountain_Base", CONFIG.BASE_ASSET_ID)
local xmasTemplate = loadOrFetchTemplate(christmasOverlayKit, "SM_PlazaFountain_XmasOverlay", CONFIG.XMAS_ASSET_ID)

-- Remove previous installation if re-running
for _, oldName in ipairs({ "PlazaFountain_Base", "FountainWaterFX" }) do
	local old = pigFountain:FindFirstChild(oldName)
	if old then old:Destroy() end
end

-- Place permanent stone base (visual MeshPart CanCollide=false + smooth cylindrical colliders)
local baseModel = prepareAssetModel(baseTemplate, "PlazaFountain_Base", false)
snapModelFlushToCenter(baseModel, CONFIG.CENTER)

-- Add smooth cylindrical collision primitives so players walk cleanly around the circular rim
local collisionFolder = Instance.new("Folder")
collisionFolder.Name = "FountainCollision"
collisionFolder.Parent = baseModel

for _, col in ipairs(CONFIG.COLLIDERS) do
	local p = Instance.new("Part")
	p.Name = col.Name
	p.Shape = Enum.PartType.Cylinder
	p.Size = Vector3.new(col.Height, col.Radius * 2, col.Radius * 2)
	p.CFrame = CFrame.new(CONFIG.CENTER.X, CONFIG.CENTER.Y + col.YBottom + (col.Height * 0.5), CONFIG.CENTER.Z)
		* CFrame.Angles(0, 0, math.rad(90))
	p.Transparency = 1
	p.Anchored = true
	p.CanCollide = true
	p.CanTouch = false
	p.CanQuery = true
	p.CastShadow = false
	p.Parent = collisionFolder
end

baseModel.Parent = pigFountain

--------------------------------------------------------------------------------
-- 6. BUILD 60 FPS MOBILE-FRIENDLY FountainWaterFX (PERMANENT, SEASON-TINTABLE)
--------------------------------------------------------------------------------
local waterFX = Instance.new("Folder")
waterFX.Name = "FountainWaterFX"
waterFX.Parent = pigFountain

local surfaceColor = isChristmasActive and CONFIG.WATER_COLOR_CHRISTMAS or CONFIG.WATER_COLOR_DEFAULT
local glowColor = isChristmasActive and CONFIG.WATER_GLOW_CHRISTMAS or CONFIG.WATER_GLOW_DEFAULT
local beamColor = isChristmasActive
	and ColorSequence.new(Color3.fromRGB(190, 248, 255), Color3.fromRGB(110, 232, 255))
	or ColorSequence.new(Color3.fromRGB(220, 248, 255), Color3.fromRGB(125, 212, 250))

-- 6a. Translucent glowing water pool discs (top SmoothPlastic water + subtle Neon under-glow for mobile consistency)
local poolsFolder = Instance.new("Folder")
poolsFolder.Name = "WaterPools"
poolsFolder.Parent = waterFX

local lowerWaterPart: Part = nil
for _, pool in ipairs(CONFIG.POOLS) do
	local topSurfaceY = CONFIG.CENTER.Y + pool.YOffset

	local disc = Instance.new("Part")
	disc.Name = pool.Name
	disc.Shape = Enum.PartType.Cylinder
	disc.Size = Vector3.new(pool.Thickness, pool.Radius * 2, pool.Radius * 2)
	disc.CFrame = CFrame.new(CONFIG.CENTER.X, topSurfaceY - (pool.Thickness * 0.5), CONFIG.CENTER.Z)
		* CFrame.Angles(0, 0, math.rad(90))
	disc.Material = Enum.Material.SmoothPlastic
	disc.Color = surfaceColor
	disc.Transparency = 0.24
	disc.Reflectance = 0.22
	disc.Anchored = true
	disc.CanCollide = false
	disc.CanTouch = false
	disc.CanQuery = false
	disc.CastShadow = false
	disc:SetAttribute("FountainWaterSurface", true)
	disc.Parent = poolsFolder

	local underGlow = Instance.new("Part")
	underGlow.Name = pool.Name .. "_Glow"
	underGlow.Shape = Enum.PartType.Cylinder
	underGlow.Size = Vector3.new(0.08, (pool.Radius - 0.08) * 2, (pool.Radius - 0.08) * 2)
	underGlow.CFrame = CFrame.new(CONFIG.CENTER.X, topSurfaceY - 0.12, CONFIG.CENTER.Z)
		* CFrame.Angles(0, 0, math.rad(90))
	underGlow.Material = Enum.Material.Neon
	underGlow.Color = glowColor
	underGlow.Transparency = 0.62
	underGlow.Anchored = true
	underGlow.CanCollide = false
	underGlow.CanTouch = false
	underGlow.CanQuery = false
	underGlow.CastShadow = false
	underGlow:SetAttribute("FountainWaterSurface", true)
	underGlow:SetAttribute("FountainWaterGlow", true)
	underGlow.Parent = poolsFolder

	if pool.Name == "LowerBasinWater" then
		lowerWaterPart = disc
	end
end

-- 6b. Anchor host part for parabolic water Beams & splash ParticleEmitters
local beamHost = Instance.new("Part")
beamHost.Name = "WaterBeamHost"
beamHost.Size = Vector3.new(0.5, 0.5, 0.5)
beamHost.CFrame = CFrame.new(CONFIG.CENTER)
beamHost.Transparency = 1
beamHost.Anchored = true
beamHost.CanCollide = false
beamHost.CanTouch = false
beamHost.CanQuery = false
beamHost.CastShadow = false
beamHost.Parent = waterFX

local function buildStreamRing(prefix: string, cfg: any)
	for i, deg in ipairs(cfg.AnglesDeg) do
		local sx, sz = polarXZ(cfg.StartR, deg)
		local ex, ez = polarXZ(cfg.EndR, deg)
		local startWorld = Vector3.new(CONFIG.CENTER.X + sx, CONFIG.CENTER.Y + cfg.StartY, CONFIG.CENTER.Z + sz)
		local endWorld = Vector3.new(CONFIG.CENTER.X + ex, CONFIG.CENTER.Y + cfg.EndY, CONFIG.CENTER.Z + ez)
		local radialOut = Vector3.new(sx, 0, sz).Unit

		-- Spout exit tangent: mostly radial outward + gentle upward arc
		local startAxis = (radialOut * 0.94 + Vector3.new(0, 0.34, 0)).Unit
		-- Pool impact tangent: mostly downward + slight outward momentum (keeps P1.r < P2.r monotonic)
		local endAxis = (radialOut * 0.18 + Vector3.new(0, -0.984, 0)).Unit

		local att0 = Instance.new("Attachment")
		att0.Name = string.format("%s_Start_%d", prefix, i)
		att0.Parent = beamHost -- MUST parent BEFORE setting WorldCFrame!
		att0.WorldCFrame = cframeWithAxis(startWorld, startAxis, radialOut)

		local att1 = Instance.new("Attachment")
		att1.Name = string.format("%s_End_%d", prefix, i)
		att1.Parent = beamHost -- MUST parent BEFORE setting WorldCFrame!
		att1.WorldCFrame = cframeWithAxis(endWorld, endAxis, radialOut)

		local beam = Instance.new("Beam")
		beam.Name = string.format("%s_Beam_%d", prefix, i)
		beam.Attachment0 = att0
		beam.Attachment1 = att1
		beam.CurveSize0 = cfg.CurveSize0
		beam.CurveSize1 = cfg.CurveSize1
		beam.Segments = 18
		beam.FaceCamera = true
		beam.Width0 = cfg.Width0
		beam.Width1 = cfg.Width1
		beam.Texture = CONFIG.TEX_WATER_STREAM_BEAM
		beam.TextureMode = Enum.TextureMode.Wrap
		beam.TextureLength = cfg.TexLength
		beam.TextureSpeed = cfg.TexSpeed
		beam.Color = beamColor
		beam.LightEmission = 0.35
		beam.LightInfluence = 0.55
		beam.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0.00, 0.28),
			NumberSequenceKeypoint.new(0.14, 0.08),
			NumberSequenceKeypoint.new(0.82, 0.16),
			NumberSequenceKeypoint.new(1.00, 0.44),
		})
		beam:SetAttribute("FountainWaterBeam", true)
		beam.Parent = beamHost

		-- Dedicated upright Attachment at landing point so splash emits strictly World +Y
		local splashAtt = Instance.new("Attachment")
		splashAtt.Name = string.format("%s_SplashAtt_%d", prefix, i)
		splashAtt.Parent = beamHost -- MUST parent BEFORE setting WorldCFrame!
		splashAtt.WorldCFrame = CFrame.new(endWorld + Vector3.new(0, 0.04, 0))

		-- Lightweight splash/foam ParticleEmitter right at impact point
		local splash = Instance.new("ParticleEmitter")
		splash.Name = string.format("%s_Splash_%d", prefix, i)
		splash.Texture = CONFIG.TEX_WATER_BUBBLE_SOFT
		splash.Color = ColorSequence.new(Color3.fromRGB(228, 250, 255), Color3.fromRGB(140, 232, 255))
		splash.LightEmission = 0.35
		splash.LightInfluence = 0.5
		splash.Size = NumberSequence.new({
			NumberSequenceKeypoint.new(0.0, 0.18),
			NumberSequenceKeypoint.new(0.45, 0.52),
			NumberSequenceKeypoint.new(1.0, 0.10),
		})
		splash.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0.0, 0.25),
			NumberSequenceKeypoint.new(0.65, 0.45),
			NumberSequenceKeypoint.new(1.0, 1.0),
		})
		splash.Lifetime = NumberRange.new(0.45, 0.85)
		splash.Rate = cfg.SplashRate
		splash.Speed = NumberRange.new(1.2, 2.8)
		splash.SpreadAngle = Vector2.new(42, 42)
		splash.EmissionDirection = Enum.NormalId.Top
		splash.Acceleration = Vector3.new(0, -8.5, 0)
		splash.RotSpeed = NumberRange.new(-90, 90)
		splash.Parent = splashAtt
	end
end

buildStreamRing("UpperStream", CONFIG.UPPER_STREAMS)
buildStreamRing("MidStream", CONFIG.MID_STREAMS)

-- 6c. Soft ambient mist/shimmer bubbles floating gently above lower water pool
if lowerWaterPart then
	local mist = Instance.new("ParticleEmitter")
	mist.Name = "BasinFoamMist"
	mist.Texture = CONFIG.TEX_WATER_BUBBLE_SOFT
	mist.Color = ColorSequence.new(Color3.fromRGB(230, 252, 255), Color3.fromRGB(165, 240, 255))
	mist.LightEmission = 0.4
	mist.LightInfluence = 0.5
	mist.Size = NumberSequence.new({
		NumberSequenceKeypoint.new(0.0, 0.30),
		NumberSequenceKeypoint.new(0.5, 0.72),
		NumberSequenceKeypoint.new(1.0, 0.20),
	})
	mist.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0.0, 0.62),
		NumberSequenceKeypoint.new(0.5, 0.50),
		NumberSequenceKeypoint.new(1.0, 1.0),
	})
	mist.Lifetime = NumberRange.new(1.1, 1.9)
	mist.Rate = 8
	mist.Speed = NumberRange.new(0.4, 1.1)
	mist.SpreadAngle = Vector2.new(25, 25)
	mist.EmissionDirection = Enum.NormalId.Right -- Cylinder local +X points world +Y
	mist.Acceleration = Vector3.new(0, 0.6, 0)
	mist.Parent = lowerWaterPart
end

--------------------------------------------------------------------------------
-- 7. BUILD CHRISTMAS OVERLAY + NIGHT LIGHTS (BOTH ACTIVE & PRESET TEMPLATE)
--------------------------------------------------------------------------------
local function buildChristmasFountainBundle(): (Model, Folder)
	local xmasModel = prepareAssetModel(xmasTemplate, "PlazaFountain_ChristmasOverlay", false)
	snapModelFlushToCenter(xmasModel, CONFIG.CENTER)

	local lightsFolder = Instance.new("Folder")
	lightsFolder.Name = "ChristmasFountainLights"

	-- 7a. 16 Warm Fairy Light Orbs along the 8 holly garland swags (exact anchors from xmas-builder)
	local fl = CONFIG.FAIRY_LIGHTS
	for i, deg in ipairs(fl.AnglesDeg) do
		local fx, fz = polarXZ(fl.Radius, deg)

		local orb = Instance.new("Part")
		orb.Name = string.format("FairyLightOrb_%02d", i)
		orb.Shape = Enum.PartType.Ball
		orb.Size = Vector3.new(fl.OrbSize, fl.OrbSize, fl.OrbSize)
		orb.CFrame = CFrame.new(CONFIG.CENTER.X + fx, CONFIG.CENTER.Y + fl.HeightY, CONFIG.CENTER.Z + fz)
		orb.Material = Enum.Material.Neon
		orb.Color = fl.Colors[((i - 1) % #fl.Colors) + 1]
		orb.Anchored = true
		orb.CanCollide = false
		orb.CanTouch = false
		orb.CanQuery = false
		orb.CastShadow = false
		orb:SetAttribute("NightGlowOrb", true)
		orb.Parent = lightsFolder
	end

	-- 7b. 4 Subtle warm perimeter PointLights around garland to kiss plaza snow with twilight warmth
	local gc = CONFIG.GARLAND_CORNER_LIGHTS
	for i, deg in ipairs(gc.AnglesDeg) do
		local gx, gz = polarXZ(gc.Radius, deg)
		local anchor = Instance.new("Part")
		anchor.Name = string.format("GarlandGlowLight_%d", i)
		anchor.Size = Vector3.new(0.25, 0.25, 0.25)
		anchor.CFrame = CFrame.new(CONFIG.CENTER.X + gx, CONFIG.CENTER.Y + gc.YOffset, CONFIG.CENTER.Z + gz)
		anchor.Transparency = 1
		anchor.Anchored = true
		anchor.CanCollide = false
		anchor.CanTouch = false
		anchor.CanQuery = false
		anchor.CastShadow = false
		anchor.Parent = lightsFolder

		local pt = Instance.new("PointLight")
		pt.Name = "WarmGarlandLight"
		pt.Color = gc.Color
		pt.Brightness = gc.Brightness
		pt.Range = gc.Range
		pt.Shadows = false
		pt:SetAttribute("NightLight", true)
		pt:SetAttribute("NightBrightness", gc.Brightness)
		pt.Parent = anchor
	end

	-- 7c. Glowing Golden Star Core Aura + Warm Star PointLight + Winter Sparkle Particles
	local st = CONFIG.STAR_LIGHT
	local starCore = Instance.new("Part")
	starCore.Name = "ChristmasStarGlowOrb"
	starCore.Shape = Enum.PartType.Ball
	starCore.Size = Vector3.new(st.OrbSize, st.OrbSize, st.OrbSize)
	starCore.CFrame = CFrame.new(CONFIG.CENTER.X, CONFIG.CENTER.Y + st.YOffset, CONFIG.CENTER.Z)
	starCore.Material = Enum.Material.Neon
	starCore.Color = st.OrbColor
	starCore.Transparency = st.OrbTransparency
	starCore.Anchored = true
	starCore.CanCollide = false
	starCore.CanTouch = false
	starCore.CanQuery = false
	starCore.CastShadow = false
	starCore:SetAttribute("NightGlowOrb", true)
	starCore.Parent = lightsFolder

	local starLight = Instance.new("PointLight")
	starLight.Name = "ChristmasStarLight"
	starLight.Color = st.LightColor
	starLight.Brightness = st.Brightness
	starLight.Range = st.Range
	starLight.Shadows = false
	starLight:SetAttribute("NightLight", true)
	starLight:SetAttribute("NightBrightness", st.Brightness)
	starLight.Parent = starCore

	local starSparkle = Instance.new("ParticleEmitter")
	starSparkle.Name = "ChristmasWinterSparkles"
	starSparkle.Texture = CONFIG.TEX_WATER_BUBBLE_SOFT
	starSparkle.Color = ColorSequence.new(Color3.fromRGB(255, 232, 145), Color3.fromRGB(175, 242, 255))
	starSparkle.LightEmission = 0.85
	starSparkle.LightInfluence = 0.1
	starSparkle.Size = NumberSequence.new({
		NumberSequenceKeypoint.new(0.0, 0.08),
		NumberSequenceKeypoint.new(0.45, 0.24),
		NumberSequenceKeypoint.new(1.0, 0.0),
	})
	starSparkle.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0.0, 0.2),
		NumberSequenceKeypoint.new(0.7, 0.35),
		NumberSequenceKeypoint.new(1.0, 1.0),
	})
	starSparkle.Lifetime = NumberRange.new(1.4, 2.6)
	starSparkle.Rate = 10
	starSparkle.Speed = NumberRange.new(0.5, 1.4)
	starSparkle.SpreadAngle = Vector2.new(180, 180)
	starSparkle.Acceleration = Vector3.new(0, -0.4, 0)
	starSparkle.Parent = starCore

	-- 7d. Underwater Turquoise Night PointLight
	local uw = CONFIG.UNDERWATER_LIGHT
	local uwAnchor = Instance.new("Part")
	uwAnchor.Name = "UnderwaterTurquoiseGlow"
	uwAnchor.Size = Vector3.new(0.35, 0.35, 0.35)
	uwAnchor.CFrame = CFrame.new(CONFIG.CENTER.X, CONFIG.CENTER.Y + uw.YOffset, CONFIG.CENTER.Z)
	uwAnchor.Transparency = 1
	uwAnchor.Anchored = true
	uwAnchor.CanCollide = false
	uwAnchor.CanTouch = false
	uwAnchor.CanQuery = false
	uwAnchor.CastShadow = false
	uwAnchor.Parent = lightsFolder

	local uwLight = Instance.new("PointLight")
	uwLight.Name = "UnderwaterTurquoiseLight"
	uwLight.Color = uw.Color
	uwLight.Brightness = uw.Brightness
	uwLight.Range = uw.Range
	uwLight.Shadows = false
	uwLight:SetAttribute("NightLight", true)
	uwLight:SetAttribute("NightBrightness", uw.Brightness)
	uwLight.Parent = uwAnchor

	return xmasModel, lightsFolder
end

local function installIntoOverlayContainer(overlayContainer: Instance, label: string)
	for _, oldName in ipairs({ "PlazaFountain_ChristmasOverlay", "ChristmasFountainLights" }) do
		local old = overlayContainer:FindFirstChild(oldName)
		if old then old:Destroy() end
	end
	local xmasModel, lightsFolder = buildChristmasFountainBundle()
	xmasModel.Parent = overlayContainer
	lightsFolder.Parent = overlayContainer
	print(string.format("[InstallFountain] Installed Christmas overlay + lights into %s (%s)", label, overlayContainer:GetFullName()))
end

-- Always install into ServerStorage.SeasonPresets.Christmas.SeasonOverlay_Christmas
local presetOverlay = christmasPreset:FindFirstChild("SeasonOverlay_Christmas")
	or getOrCreateFolder(christmasPreset, "SeasonOverlay_Christmas")
installIntoOverlayContainer(presetOverlay, "Preset Template")

-- Also install into active HappyPigValley.SeasonOverlay_Christmas if Christmas is active
local activeOverlay = valley:FindFirstChild("SeasonOverlay_Christmas")
if activeOverlay then
	installIntoOverlayContainer(activeOverlay, "Active Valley")
elseif isChristmasActive then
	activeOverlay = getOrCreateFolder(valley, "SeasonOverlay_Christmas")
	installIntoOverlayContainer(activeOverlay, "Active Valley (created)")
else
	print("[InstallFountain] ActiveSeason is Default; skipped active SeasonOverlay_Christmas (stored in preset template).")
end

--------------------------------------------------------------------------------
-- 8. CLEARANCE & SUMMARY REPORT
--------------------------------------------------------------------------------
local farmerBenPos = CONFIG.FARMER_BEN_FALLBACK_POS
local npcFolder = plaza:FindFirstChild("VillageNPCs")
local farmerBen = npcFolder and npcFolder:FindFirstChild("FarmerBen")
if farmerBen then
	local root = farmerBen:FindFirstChild("RootPart") or farmerBen:FindFirstChild("HumanoidRootPart") or farmerBen.PrimaryPart
	if root and root:IsA("BasePart") then
		farmerBenPos = root.Position
	end
end

local baseCF, baseSize = baseModel:GetBoundingBox()
local baseMinY = baseCF.Position.Y - baseSize.Y * 0.5
local baseOuterR = math.max(baseSize.X, baseSize.Z) * 0.5
local distCenterToBen = (Vector2.new(farmerBenPos.X, farmerBenPos.Z) - Vector2.new(CONFIG.CENTER.X, CONFIG.CENTER.Z)).Magnitude
local baseClearance = distCenterToBen - baseOuterR

local xmasInPreset = presetOverlay:FindFirstChild("PlazaFountain_ChristmasOverlay")
local xmasOuterR = 0
local xmasClearance = 0
if xmasInPreset and xmasInPreset:IsA("Model") then
	local _, xSize = xmasInPreset:GetBoundingBox()
	xmasOuterR = math.max(xSize.X, xSize.Z) * 0.5
	xmasClearance = distCenterToBen - xmasOuterR
end

print("==========================================================================")
print("[InstallFountain] DONE — Permanent Plaza Fountain + Christmas Overlay Ready")
print(string.format("  Center: (%.3f, %.3f, %.3f)", CONFIG.CENTER.X, CONFIG.CENTER.Y, CONFIG.CENTER.Z))
print(string.format("  Base BoundingBox: %.2f x %.2f x %.2f studs | minY=%.3f (err=%.4f) | outerR=%.3f",
	baseSize.X, baseSize.Y, baseSize.Z, baseMinY, baseMinY - CONFIG.CENTER.Y, baseOuterR))
print(string.format("  FarmerBen Pos: (%.3f, %.3f, %.3f) | centerDist=%.3f studs",
	farmerBenPos.X, farmerBenPos.Y, farmerBenPos.Z, distCenterToBen))
print(string.format("  FarmerBen Clearance: Base=%.3f studs | XmasOverlay=%.3f studs (outerR=%.3f)",
	baseClearance, xmasClearance, xmasOuterR))
print("  WaterFX: 3 pools (6 discs w/ under-glow), 12 curved Beams (4 upper + 8 mid), 13 ParticleEmitters")
print("  ChristmasLights: 16 FairyLightOrbs + 1 StarGlowOrb (17 NightGlowOrb) + 6 NightLight PointLights")
print("==========================================================================")
