--[[
    verify_fountain_qa.lua
    Happy Pig Farm — Automated Roblox Studio QA Audit for Permanent Plaza Fountain + Christmas Overlay
    Run in Edit mode after install_fountain.lua and patch_season_switcher.lua.
    Checks:
      1. Geometry grounding (minY == 3.481 +- 0.05), outer radius <= 8.0 studs, FarmerBen clearance >= 0.6 studs
      2. Zero PackageLink, 100% Anchored, valid SurfaceAppearance/TextureID on all meshes
      3. WaterFX integrity (pools, 12 curved Beams with valid Attachments & Texture, ParticleEmitters)
      4. Christmas overlay & DayNightService NightGlowOrb / NightLight attributes in BOTH active & preset template
      5. SeasonSwitcher round-trip: Apply("Default") -> overlay removed & permanent fountain+water intact & Default tint ->
         Apply("Christmas") -> overlay & lights 100% restored & Christmas tint
]]

local ServerStorage = game:GetService("ServerStorage")
local HttpService = game:GetService("HttpService")

local EXPECTED_CENTER = Vector3.new(-10.356, 3.481, 13.035)
local FARMER_BEN_FALLBACK = Vector3.new(-12.885, 3.496, 4.620)
local MIN_FARMER_CLEARANCE = 0.60
local MAX_GROUNDING_ERR = 0.05

local failures = {}
local warnings = {}
local report = {
	passed = true,
	checks = {},
}

local function check(name: string, cond: boolean, detail: string)
	report.checks[name] = { pass = cond, detail = detail }
	if cond then
		print(string.format("[QA PASS] %-36s | %s", name, detail))
	else
		report.passed = false
		table.insert(failures, name .. ": " .. detail)
		warn(string.format("[QA FAIL] %-36s | %s", name, detail))
	end
end

local function auditModel(model: Instance, label: string)
	local pkgLinks, unanchored, meshCount, missingTex = 0, 0, 0, 0
	for _, d in ipairs(model:GetDescendants()) do
		if d:IsA("PackageLink") then
			pkgLinks += 1
		elseif d:IsA("BasePart") then
			if not d.Anchored then
				unanchored += 1
			end
			if d:IsA("MeshPart") then
				meshCount += 1
				local sa = d:FindFirstChildOfClass("SurfaceAppearance")
				local hasTex = (d.TextureID ~= "") or (sa ~= nil and sa.ColorMap ~= "")
				if not hasTex then
					missingTex += 1
				end
			end
		end
	end
	check(label .. "_NoPackageLink", pkgLinks == 0, string.format("PackageLinks=%d", pkgLinks))
	check(label .. "_AllAnchored", unanchored == 0, string.format("Unanchored=%d", unanchored))
	check(label .. "_TexturesValid", meshCount > 0 and missingTex == 0, string.format("Meshes=%d, MissingTex=%d", meshCount, missingTex))
end

local function countNightTags(container: Instance): (number, number, number)
	local glowOrbs, nightLights, missingNightBrightness = 0, 0, 0
	for _, d in ipairs(container:GetDescendants()) do
		if d:IsA("BasePart") and d:GetAttribute("NightGlowOrb") == true then
			glowOrbs += 1
		elseif d:IsA("PointLight") and d:GetAttribute("NightLight") == true then
			nightLights += 1
			if type(d:GetAttribute("NightBrightness")) ~= "number" then
				missingNightBrightness += 1
			end
		end
	end
	return glowOrbs, nightLights, missingNightBrightness
end

--------------------------------------------------------------------------------
-- 1. LOCATE TARGETS
--------------------------------------------------------------------------------
local valley = workspace.World.FarmWorld.HappyPigValley
local plaza = valley.CommunityPlaza
local pigFountain = plaza:FindFirstChild("PigFountain")
local seasonPresets = ServerStorage:WaitForChild("SeasonPresets")
local defaultPreset = seasonPresets:WaitForChild("Default")
local christmasPreset = seasonPresets:WaitForChild("Christmas")
local switcherModule = seasonPresets:WaitForChild("SeasonSwitcher")

check("PigFountainExists", pigFountain ~= nil, pigFountain and pigFountain:GetFullName() or "missing")
if not pigFountain then
	return
end

-- Check legacy monument archive
local activeLegacy = pigFountain:FindFirstChild("GoldenPigMonument")
local archivedLegacy = defaultPreset:FindFirstChild("LegacyGoldenPigMonument")
check("LegacyMonumentArchived", activeLegacy == nil, string.format("active=%s, archived=%s", tostring(activeLegacy ~= nil), tostring(archivedLegacy ~= nil)))

-- Locate FarmerBen
local farmerBenPos = FARMER_BEN_FALLBACK
local npcFolder = plaza:FindFirstChild("VillageNPCs")
local farmerBen = npcFolder and npcFolder:FindFirstChild("FarmerBen")
if farmerBen then
	local root = farmerBen:FindFirstChild("RootPart") or farmerBen:FindFirstChild("HumanoidRootPart") or farmerBen.PrimaryPart
	if root and root:IsA("BasePart") then
		farmerBenPos = root.Position
	end
end
local distToBen = (Vector2.new(farmerBenPos.X, farmerBenPos.Z) - Vector2.new(EXPECTED_CENTER.X, EXPECTED_CENTER.Z)).Magnitude

--------------------------------------------------------------------------------
-- 2. AUDIT PERMANENT PlazaFountain_Base
--------------------------------------------------------------------------------
local baseModel = pigFountain:FindFirstChild("PlazaFountain_Base")
check("BaseModelExists", baseModel ~= nil and baseModel:IsA("Model"), baseModel and baseModel:GetFullName() or "missing")
if baseModel and baseModel:IsA("Model") then
	auditModel(baseModel, "Base")
	local cf, sz = baseModel:GetBoundingBox()
	local minY = cf.Position.Y - sz.Y * 0.5
	local errY = math.abs(minY - EXPECTED_CENTER.Y)
	local outerR = math.max(sz.X, sz.Z) * 0.5
	local clearance = distToBen - outerR
	check("Base_GroundingY", errY <= MAX_GROUNDING_ERR, string.format("minY=%.3f (target=%.3f, err=%.4f)", minY, EXPECTED_CENTER.Y, errY))
	check("Base_OuterRadius", outerR <= 7.95, string.format("outerR=%.3f studs (size=%.2fx%.2fx%.2f)", outerR, sz.X, sz.Y, sz.Z))
	check("Base_FarmerBenClearance", clearance >= MIN_FARMER_CLEARANCE, string.format("clearance=%.3f studs (dist=%.3f, r=%.3f)", clearance, distToBen, outerR))
end

--------------------------------------------------------------------------------
-- 3. AUDIT FountainWaterFX
--------------------------------------------------------------------------------
local waterFX = pigFountain:FindFirstChild("FountainWaterFX")
check("WaterFXExists", waterFX ~= nil, waterFX and waterFX:GetFullName() or "missing")
if waterFX then
	local waterSurfaces, beams, validBeams, emitters = 0, 0, 0, 0
	for _, d in ipairs(waterFX:GetDescendants()) do
		if d:IsA("BasePart") and d:GetAttribute("FountainWaterSurface") == true then
			waterSurfaces += 1
		elseif d:IsA("Beam") then
			beams += 1
			if d.Attachment0 and d.Attachment1 and d.Texture ~= "" then
				validBeams += 1
			end
		elseif d:IsA("ParticleEmitter") then
			emitters += 1
		end
	end
	check("WaterFX_Pools", waterSurfaces >= 3, string.format("FountainWaterSurface parts=%d", waterSurfaces))
	check("WaterFX_Beams", beams == 12 and validBeams == 12, string.format("beams=%d, valid=%d (expected 12)", beams, validBeams))
	check("WaterFX_Particles", emitters >= 12, string.format("ParticleEmitters=%d", emitters))
end

--------------------------------------------------------------------------------
-- 4. AUDIT CHRISTMAS OVERLAY (ACTIVE + PRESET TEMPLATE)
--------------------------------------------------------------------------------
local function auditOverlay(container: Instance?, label: string)
	check(label .. "_ContainerExists", container ~= nil, container and container:GetFullName() or "missing")
	if not container then return end
	local xmasModel = container:FindFirstChild("PlazaFountain_ChristmasOverlay")
	local lightsFolder = container:FindFirstChild("ChristmasFountainLights")
	check(label .. "_XmasModelExists", xmasModel ~= nil and xmasModel:IsA("Model"), xmasModel and xmasModel:GetFullName() or "missing")
	check(label .. "_LightsFolderExists", lightsFolder ~= nil, lightsFolder and lightsFolder:GetFullName() or "missing")

	if xmasModel and xmasModel:IsA("Model") then
		auditModel(xmasModel, label .. "_Xmas")
		local cf, sz = xmasModel:GetBoundingBox()
		local minY = cf.Position.Y - sz.Y * 0.5
		local errY = math.abs(minY - EXPECTED_CENTER.Y)
		local outerR = math.max(sz.X, sz.Z) * 0.5
		local clearance = distToBen - outerR
		check(label .. "_XmasGroundingY", errY <= MAX_GROUNDING_ERR, string.format("minY=%.3f (err=%.4f)", minY, errY))
		check(label .. "_XmasFarmerClearance", clearance >= MIN_FARMER_CLEARANCE, string.format("clearance=%.3f studs (outerR=%.3f)", clearance, outerR))
	end

	if lightsFolder then
		local orbs, lights, missingNB = countNightTags(lightsFolder)
		check(label .. "_NightGlowOrbs", orbs >= 17, string.format("NightGlowOrb=%d (expected >=17)", orbs))
		check(label .. "_NightLights", lights >= 2 and missingNB == 0, string.format("NightLight=%d, missingNightBrightness=%d", lights, missingNB))
	end
end

auditOverlay(christmasPreset:FindFirstChild("SeasonOverlay_Christmas"), "Preset")
if workspace:GetAttribute("ActiveSeason") ~= "Default" then
	auditOverlay(valley:FindFirstChild("SeasonOverlay_Christmas"), "Active")
end

--------------------------------------------------------------------------------
-- 5. SEASON SWITCHER ROUND-TRIP TEST (Default -> Christmas)
--------------------------------------------------------------------------------
local function colorsMatch(a: Color3, b: Color3): boolean
	return math.abs(math.round(a.R * 255) - math.round(b.R * 255)) <= 1
		and math.abs(math.round(a.G * 255) - math.round(b.G * 255)) <= 1
		and math.abs(math.round(a.B * 255) - math.round(b.B * 255)) <= 1
end

-- Require a temporary clone parented under SeasonPresets (so `script.Parent` resolves)
-- to always test freshly patched Source even if SeasonSwitcher was cached earlier in Edit mode.
local tempSwitcherClone = switcherModule:Clone()
tempSwitcherClone.Name = "_TempSeasonSwitcherQA"
tempSwitcherClone.Parent = seasonPresets
local originalSeason = tostring(workspace:GetAttribute("ActiveSeason") or "Christmas")

local roundTripOk, roundTripErr = pcall(function()
	local switcher = require(tempSwitcherClone)

	-- Switch to Default
	switcher.Apply("Default")
	task.wait(0.1)
	local defaultOverlay = valley:FindFirstChild("SeasonOverlay_Christmas")
	local defaultBase = pigFountain:FindFirstChild("PlazaFountain_Base")
	local defaultWater = pigFountain:FindFirstChild("FountainWaterFX")
	local lowerWater = defaultWater and defaultWater:FindFirstChild("WaterPools") and defaultWater.WaterPools:FindFirstChild("LowerBasinWater")
	local defaultTintOk = lowerWater ~= nil and colorsMatch(lowerWater.Color, Color3.fromRGB(89, 200, 240))

	check("RoundTrip_Default_NoXmasOverlay", defaultOverlay == nil, string.format("SeasonOverlay_Christmas=%s", tostring(defaultOverlay)))
	check("RoundTrip_Default_BaseIntact", defaultBase ~= nil and defaultWater ~= nil, string.format("Base=%s, WaterFX=%s", tostring(defaultBase ~= nil), tostring(defaultWater ~= nil)))
	check("RoundTrip_Default_WaterTint", defaultTintOk, lowerWater and string.format("RGB=(%d,%d,%d)", math.round(lowerWater.Color.R*255), math.round(lowerWater.Color.G*255), math.round(lowerWater.Color.B*255)) or "missing")

	-- Switch back to Christmas
	switcher.Apply("Christmas")
	task.wait(0.1)
	local restoredOverlay = valley:FindFirstChild("SeasonOverlay_Christmas")
	local restoredXmas = restoredOverlay and restoredOverlay:FindFirstChild("PlazaFountain_ChristmasOverlay")
	local restoredLights = restoredOverlay and restoredOverlay:FindFirstChild("ChristmasFountainLights")
	local rOrbs, rLights, rMissingNB = 0, 0, 0
	if restoredLights then
		rOrbs, rLights, rMissingNB = countNightTags(restoredLights)
	end
	local xmasTintOk = lowerWater ~= nil and colorsMatch(lowerWater.Color, Color3.fromRGB(76, 226, 245))

	check("RoundTrip_Christmas_Restored", restoredXmas ~= nil and restoredLights ~= nil, string.format("XmasModel=%s, Lights=%s", tostring(restoredXmas ~= nil), tostring(restoredLights ~= nil)))
	check("RoundTrip_Christmas_NightTags", rOrbs >= 17 and rLights >= 2 and rMissingNB == 0, string.format("NightGlowOrb=%d, NightLight=%d, missingNightBrightness=%d", rOrbs, rLights, rMissingNB))
	check("RoundTrip_Christmas_WaterTint", xmasTintOk, lowerWater and string.format("RGB=(%d,%d,%d)", math.round(lowerWater.Color.R*255), math.round(lowerWater.Color.G*255), math.round(lowerWater.Color.B*255)) or "missing")

	-- Restore original season if it was Default before audit
	if originalSeason == "Default" then
		switcher.Apply("Default")
	end
end)

tempSwitcherClone:Destroy()
if not roundTripOk then
	check("RoundTrip_Execution", false, "Error during SeasonSwitcher round-trip: " .. tostring(roundTripErr))
end

--------------------------------------------------------------------------------
-- 6. FINAL SUMMARY
--------------------------------------------------------------------------------
print("==========================================================================")
if report.passed then
	print("[QA SUMMARY] ALL CHECKS PASSED (0 failures)")
else
	warn(string.format("[QA SUMMARY] FAILED (%d failures): %s", #failures, table.concat(failures, "; ")))
end
print("[QA JSON] " .. HttpService:JSONEncode(report))
print("==========================================================================")
