--[[
    patch_season_switcher.lua
    Safely patches ServerStorage.SeasonPresets.SeasonSwitcher so SeasonSwitcher.Apply(seasonName)
    automatically harmonizes Plaza Fountain water pool & beam tints:
      - Christmas: sparkling icy turquoise (#4CE2F5)
      - Default:   warm sunlit sky blue   (#59C8F0)
    While SeasonOverlay_Christmas already toggles PlazaFountain_ChristmasOverlay + ChristmasFountainLights.

    Features:
    - 100% idempotent (checks marker `-- [FountainWaterFX-SeasonTint]`).
    - Saves original source backup in ServerStorage.SeasonPresets.SeasonSwitcher_BackupPreFountain.
    - Non-invasive post-hook wrapping `<module>.Apply`, zero fragile edits inside applyGroundStyle().
]]

local ServerStorage = game:GetService("ServerStorage")
local seasonPresets = ServerStorage:WaitForChild("SeasonPresets")
local switcher = seasonPresets:WaitForChild("SeasonSwitcher")
assert(switcher:IsA("ModuleScript"), "SeasonPresets.SeasonSwitcher must be a ModuleScript")

local MARKER = "-- [FountainWaterFX-SeasonTint]"
local src = switcher.Source

if string.find(src, MARKER, 1, true) then
	print("[PatchSeasonSwitcher] Already patched with FountainWaterFX season tint hook. No changes needed.")
	return
end

-- Save pristine backup once before modifying
if not seasonPresets:FindFirstChild("SeasonSwitcher_BackupPreFountain") then
	local backup = Instance.new("StringValue")
	backup.Name = "SeasonSwitcher_BackupPreFountain"
	backup.Value = src
	backup.Parent = seasonPresets
	print("[PatchSeasonSwitcher] Saved original SeasonSwitcher source to SeasonSwitcher_BackupPreFountain.")
end

-- Match final `return <moduleIdent>` (allowing trailing whitespace/newlines)
local prefix, retIdent = string.match(src, "^(.*)\nreturn%s+([%w_]+)%s*$")
if not prefix or not retIdent then
	error("[PatchSeasonSwitcher] Could not locate trailing `return <identifier>` in SeasonSwitcher.Source; aborting safely without modifying script.")
end

local hookBlock = string.format([[
%s
do
	local _origApply = %s.Apply
	if type(_origApply) == "function" then
		local function _applyFountainWaterTheme(isChristmas)
			local world = workspace:FindFirstChild("World")
			local farmWorld = world and world:FindFirstChild("FarmWorld")
			local valley = farmWorld and farmWorld:FindFirstChild("HappyPigValley")
			local plaza = valley and valley:FindFirstChild("CommunityPlaza")
			local fountain = plaza and plaza:FindFirstChild("PigFountain")
			if not fountain then
				return
			end

			local surfaceColor = isChristmas
				and Color3.fromRGB(76, 226, 245)  -- #4CE2F5 icy turquoise
				or Color3.fromRGB(89, 200, 240)   -- #59C8F0 sunlit sky blue
			local glowColor = isChristmas
				and Color3.fromRGB(130, 242, 255)
				or Color3.fromRGB(145, 224, 252)
			local beamColor = isChristmas
				and ColorSequence.new(Color3.fromRGB(190, 248, 255), Color3.fromRGB(110, 232, 255))
				or ColorSequence.new(Color3.fromRGB(220, 248, 255), Color3.fromRGB(125, 212, 250))

			for _, d in ipairs(fountain:GetDescendants()) do
				if d:IsA("BasePart") then
					if d:GetAttribute("FountainWaterGlow") == true then
						d.Color = glowColor
					elseif d:GetAttribute("FountainWaterSurface") == true then
						d.Color = surfaceColor
					end
				elseif d:IsA("Beam") and d:GetAttribute("FountainWaterBeam") == true then
					d.Color = beamColor
				end
			end
		end

		%s.Apply = function(seasonName, ...)
			local results = { _origApply(seasonName, ...) }
			local isChristmas = (tostring(seasonName) == "Christmas")
			pcall(_applyFountainWaterTheme, isChristmas)
			return table.unpack(results)
		end
	end
end
return %s
]], MARKER, retIdent, retIdent, retIdent)

local patchedSource = prefix .. "\n" .. hookBlock

-- Sanity check via loadstring if available in Studio context
if type(loadstring) == "function" then
	local fn, compileErr = loadstring(patchedSource)
	if not fn then
		error("[PatchSeasonSwitcher] Syntax verification failed; aborting without modifying SeasonSwitcher: " .. tostring(compileErr))
	end
end

switcher.Source = patchedSource
print("[PatchSeasonSwitcher] Successfully patched SeasonSwitcher.Apply for FountainWaterFX tinting (module ident: " .. retIdent .. ").")
