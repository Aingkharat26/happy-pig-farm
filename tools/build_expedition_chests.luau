-- build_expedition_chests.luau  [ExpeditionsChests 2026-12-18]
-- Run in Studio (Edit, command bar / MCP execute_luau). Rebuilds ServerStorage.ExpeditionChestModels with one
-- template Model per loot tier, modelled after the owner's 5 chest pictures
-- (assets/ui/expeditions_2026-12-17/owner_chests/chest_*.png):
--   Wood    = plank chest, dark iron end bands, iron corner plates, square iron lock
--   Bronze  = darker planks, wide copper bands/posts/rim, copper corner caps, big keyhole plate
--   Silver  = blue-grey planks, 4 silver arch bands, ornate corner plates with light-blue diamond gems, shield lock, side handles
--   Gold    = all-gold body, gold bands with red gems, crown lock, claw feet, side handles
--   Rainbow = pastel rainbow panels in a gold frame, little wings, crystal star lock, side handles
-- Each template: pivot = ground centre, front = -Z. Child Model "Lid" holds every part that swings open.
-- Attribute HingeRel (CFrame, relative to the pivot, unscaled) = back top edge of the body.
-- Part "FX" (invisible) carries the tier lights / particles: Rainbow aura, Gold + Silver slight glow, Bronze/Wood none.
-- ExpeditionChestService clones, ScaleTo()s and PivotTo()s the template.

local GS = game:GetService("GeometryService")
local SS = game:GetService("ServerStorage")

local W, H, D = 3.4, 1.8, 2.4
local R = D / 2
local function C(r, g, b) return Color3.fromRGB(r, g, b) end
local SPARK_TEX = "rbxasset://textures/particles/sparkles_main.dds"
local SMOKE_TEX = "rbxasset://textures/particles/smoke_main.dds"

local scratch = Instance.new("Folder")
scratch.Name = "_ChestBuildScratch"
scratch.Parent = workspace

local function P(parent, name, size, cf, color, mat, shape, refl)
	local p = Instance.new("Part")
	p.Name = name
	if shape then p.Shape = shape end
	p.Size = size
	p.CFrame = cf
	p.Color = color
	p.Material = mat or Enum.Material.SmoothPlastic
	p.Anchored = true
	p.CanCollide = false
	p.CanTouch = false
	p.CanQuery = false
	p.CastShadow = true
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	if refl then p.Reflectance = refl end
	p.Parent = parent
	return p
end

local function ball(parent, name, d, pos, color, mat)
	return P(parent, name, Vector3.new(d, d, d), CFrame.new(pos), color, mat or Enum.Material.Metal, Enum.PartType.Ball)
end

-- solid half cylinder along X, flat side down on y = baseY (lid shell and arch bands)
local function halfCyl(parent, name, len, r, x, baseY, color, mat, refl)
	local cyl = P(scratch, name, Vector3.new(len, 2 * r, 2 * r), CFrame.new(x, baseY, 0), color, mat, Enum.PartType.Cylinder, refl)
	local cut = P(scratch, "cut", Vector3.new(len + 0.4, r + 0.2, 2 * r + 0.4), CFrame.new(x, baseY - (r + 0.2) / 2, 0), C(0, 0, 0))
	local res = GS:SubtractAsync(cyl, { cut }, {
		CollisionFidelity = Enum.CollisionFidelity.Box,
		RenderFidelity = Enum.RenderFidelity.Precise,
		SplitApart = false,
	})
	cyl:Destroy()
	cut:Destroy()
	local u = res[1]
	u.Name = name
	u.UsePartColor = true
	u.Color = color
	u.Material = mat or Enum.Material.SmoothPlastic
	u.Reflectance = refl or 0
	u.Anchored = true
	u.CanCollide = false
	u.CanTouch = false
	u.CanQuery = false
	u.Parent = parent
	return u
end

-- small diamond gem lying on a surface whose outward normal is `normal`
local function gem(parent, pos, normal, s, color)
	local cf = CFrame.lookAt(pos, pos + normal) * CFrame.Angles(0, 0, math.rad(45))
	-- blue (silver) gems = Glass; red (gold) gems = plastic (Glass reflects the sky and turns them pink)
	local mat = if color.R > color.B then Enum.Material.SmoothPlastic else Enum.Material.Glass
	local g = P(parent, "Gem", Vector3.new(s, s, 0.07), cf, color, mat, nil, if color.R > color.B then 0.15 else 0.25)
	return g
end

local function rivetsOnArch(parent, x, r, baseY, n, color, a0, a1)
	for i = 0, n - 1 do
		local a = math.rad(a0 + (a1 - a0) * i / math.max(1, n - 1))
		ball(parent, "Rivet", 0.13, Vector3.new(x, baseY + (r + 0.02) * math.sin(a), -(r + 0.02) * math.cos(a)), color)
	end
end

local function cornerPlates(parent, y, s, color, mat, refl, deco, decoColor)
	for _, sx in ipairs({ -1, 1 }) do
		for _, sz in ipairs({ -1, 1 }) do
			local fx = sx * (W / 2 - s / 2 + 0.03)
			local fz = sz * (D / 2 + 0.035)
			P(parent, "CornerPlate", Vector3.new(s, s, 0.07), CFrame.new(fx, y, fz), color, mat, nil, refl)
			local sxp = sx * (W / 2 + 0.035)
			local szp = sz * (D / 2 - s / 2 + 0.03)
			P(parent, "CornerPlate", Vector3.new(0.07, s, s), CFrame.new(sxp, y, szp), color, mat, nil, refl)
			if deco == "gem" then
				gem(parent, Vector3.new(fx, y, fz + sz * 0.05), Vector3.new(0, 0, sz), s * 0.32, decoColor)
				gem(parent, Vector3.new(sxp + sx * 0.05, y, szp), Vector3.new(sx, 0, 0), s * 0.32, decoColor)
			else
				ball(parent, "Rivet", 0.13, Vector3.new(fx, y, fz + sz * 0.05), decoColor)
				ball(parent, "Rivet", 0.13, Vector3.new(sxp + sx * 0.05, y, szp), decoColor)
			end
		end
	end
end

local function sideHandles(parent, y, color, refl)
	for _, sx in ipairs({ -1, 1 }) do
		P(parent, "Handle", Vector3.new(0.1, 0.11, 0.72), CFrame.new(sx * (W / 2 + 0.24), y, 0), color, Enum.Material.Metal, nil, refl)
		for _, z in ipairs({ -0.31, 0.31 }) do
			P(parent, "HandlePost", Vector3.new(0.24, 0.1, 0.1), CFrame.new(sx * (W / 2 + 0.12), y, z), color, Enum.Material.Metal, nil, refl)
			P(parent, "HandleMount", Vector3.new(0.06, 0.26, 0.2), CFrame.new(sx * (W / 2 + 0.04), y, z), color, Enum.Material.Metal, nil, refl)
		end
	end
end

local function keyhole(parent, y, z)
	local dark = C(30, 22, 18)
	ball(parent, "Keyhole", 0.17, Vector3.new(0, y + 0.05, z), dark, Enum.Material.SmoothPlastic)
	P(parent, "KeySlot", Vector3.new(0.08, 0.2, 0.05), CFrame.new(0, y - 0.06, z), dark)
end

local function emitter(parent, name, props)
	local e = Instance.new("ParticleEmitter")
	e.Name = name
	for k, v in pairs(props) do (e :: any)[k] = v end
	e.Parent = parent
	return e
end

local function NS(a, b) return NumberSequence.new({ NumberSequenceKeypoint.new(0, a), NumberSequenceKeypoint.new(1, b) }) end

local SPEC = {
	Wood = { wood = C(176, 112, 62), woodDark = C(126, 78, 42), metal = C(108, 104, 98), rivet = C(74, 71, 68), refl = 0, posts = "wood", arches = { -1.52, 1.52 }, archW = 0.3, plateDeco = "rivet", scale = 1 },
	Bronze = { wood = C(140, 92, 56), woodDark = C(110, 70, 42), metal = C(226, 150, 92), rivet = C(244, 186, 128), refl = 0.1, posts = "metal", arches = { -1.48, 1.48 }, archW = 0.4, plateDeco = "rivet", scale = 1 },
	Silver = { wood = C(112, 132, 160), woodDark = C(92, 110, 136), metal = C(206, 212, 224), rivet = C(170, 176, 190), refl = 0.12, posts = "metal", arches = { -1.52, -0.56, 0.56, 1.52 }, archW = 0.3, plateDeco = "gem", gemColor = C(160, 214, 250), handles = true, scale = 1 },
	Gold = { wood = C(204, 146, 50), woodDark = C(178, 124, 40), metal = C(250, 206, 92), rivet = C(255, 226, 130), refl = 0.1, posts = "metal", arches = { -1.52, -0.5, 0.5, 1.52 }, archW = 0.32, plateDeco = "gem", gemColor = C(170, 20, 22), handles = true, feet = 0.34, bodyMat = Enum.Material.Metal, lidMat = Enum.Material.Metal, scale = 1 },
	Rainbow = { wood = C(255, 236, 246), woodDark = C(232, 190, 90), metal = C(236, 192, 92), rivet = C(250, 214, 120), refl = 0.08, posts = "metal", arches = { -1.52, 1.52 }, archW = 0.34, plateDeco = "rivet", handles = true, rainbow = true, scale = 1 },
}

local LID_RAINBOW = { C(255, 166, 212), C(222, 246, 160), C(166, 198, 255) }

local function build(tierId: string, spec)
	local m = Instance.new("Model")
	m.Name = tierId
	local lid = Instance.new("Model")
	lid.Name = "Lid"
	lid.Parent = m
	local lift = spec.feet or 0
	local by = lift -- body base y
	local top = by + H -- seam (hinge height)
	local woodMat = Enum.Material.WoodPlanks
	local bodyMat = spec.bodyMat or (if spec.rainbow then Enum.Material.SmoothPlastic else woodMat)
	local metalMat = Enum.Material.Metal

	-- body
	local body = P(m, "Body", Vector3.new(W - 0.04, H, D - 0.04), CFrame.new(0, by + H / 2, 0), spec.wood, bodyMat, nil, if spec.rainbow then 0.05 else 0)
	body.CanQuery = true -- ClickDetector target
	-- no PrimaryPart: PivotTo / ScaleTo must use WorldPivot (ground centre), not the body centre
	P(m, "Base", Vector3.new(W + 0.1, 0.22, D + 0.1), CFrame.new(0, by + 0.11, 0), if spec.posts == "wood" then spec.woodDark else spec.metal, if spec.posts == "wood" then woodMat else metalMat, nil, spec.refl)
	P(m, "BodyRim", Vector3.new(W + 0.07, 0.24, D + 0.07), CFrame.new(0, top - 0.14, 0), if spec.posts == "wood" then spec.woodDark else spec.metal, if spec.posts == "wood" then woodMat else metalMat, nil, spec.refl)
	if spec.posts == "wood" then
		-- wood chest: horizontal plank rail mid-body
		P(m, "Rail", Vector3.new(W + 0.05, 0.2, D + 0.05), CFrame.new(0, by + H * 0.52, 0), spec.woodDark, woodMat)
	end
	for _, sx in ipairs({ -1, 1 }) do
		for _, sz in ipairs({ -1, 1 }) do
			P(m, "Post", Vector3.new(0.3, H, 0.3), CFrame.new(sx * (W / 2 - 0.13), by + H / 2, sz * (D / 2 - 0.13)),
				if spec.posts == "wood" then spec.woodDark else spec.metal, if spec.posts == "wood" then woodMat else metalMat, nil, spec.refl)
		end
	end
	-- vertical straps under each inner arch (silver / gold)
	for _, x in ipairs(spec.arches) do
		if math.abs(x) < 1 then
			for _, sz in ipairs({ -1, 1 }) do
				P(m, "Strap", Vector3.new(spec.archW, H, 0.07), CFrame.new(x, by + H / 2, sz * (D / 2 + 0.03)), spec.metal, metalMat, nil, spec.refl)
				for _, yy in ipairs({ 0.45, 0.9, 1.35 }) do
					ball(m, "Rivet", 0.12, Vector3.new(x, by + yy, sz * (D / 2 + 0.08)), spec.rivet)
				end
			end
		end
	end
	-- corner plates top + bottom
	local ps = if spec.plateDeco == "gem" then 0.62 else 0.56
	cornerPlates(m, by + 0.42, ps, spec.metal, metalMat, spec.refl, spec.plateDeco, if spec.plateDeco == "gem" then spec.gemColor else spec.rivet)
	cornerPlates(m, top - 0.5, ps, spec.metal, metalMat, spec.refl, spec.plateDeco, if spec.plateDeco == "gem" then spec.gemColor else spec.rivet)

	-- lid shell
	if spec.rainbow then
		local seg = (W - 0.04) / 3
		for i = 1, 3 do
			halfCyl(lid, "LidShell" .. i, seg, R, -W / 2 + 0.02 + seg * (i - 0.5), top, LID_RAINBOW[i], Enum.Material.SmoothPlastic, 0.08)
		end
	else
		halfCyl(lid, "LidShell", W - 0.04, R, 0, top, spec.wood, spec.lidMat or woodMat, if spec.lidMat then spec.refl else 0)
	end
	-- lid rim = 4 strips (a full box would show a flat plate under the open lid)
	local rimCol = if spec.posts == "wood" then spec.woodDark else spec.metal
	local rimMat = if spec.posts == "wood" then woodMat else metalMat
	for _, sz in ipairs({ -1, 1 }) do
		P(lid, "LidRim", Vector3.new(W + 0.07, 0.18, 0.12), CFrame.new(0, top + 0.09, sz * (D / 2 - 0.025)), rimCol, rimMat, nil, spec.refl)
	end
	for _, sx in ipairs({ -1, 1 }) do
		P(lid, "LidRim", Vector3.new(0.12, 0.18, D + 0.07), CFrame.new(sx * (W / 2 - 0.025), top + 0.09, 0), rimCol, rimMat, nil, spec.refl)
	end
	-- treasure inside (hidden by the solid lid until it opens)
	local tf = Instance.new("Model")
	tf.Name = "Treasure"
	tf.Parent = m
	P(tf, "CoinBed", Vector3.new(W - 0.5, 0.1, D - 0.5), CFrame.new(0, top + 0.03, 0), C(255, 204, 64), metalMat, nil, 0.2)
	for _, c in ipairs({ { -0.9, 0.2, 8 }, { -0.45, -0.35, -14 }, { 0, 0.15, 20 }, { 0.5, -0.25, -6 }, { 0.95, 0.25, 12 }, { 0.25, 0.45, -22 }, { -0.3, 0.5, 5 } }) do
		P(tf, "Coin", Vector3.new(0.06, 0.42, 0.42), CFrame.new(c[1], top + 0.11, c[2]) * CFrame.Angles(math.rad(c[3]), 0, math.rad(90)), C(255, 214, 80), metalMat, Enum.PartType.Cylinder, 0.25)
	end
	for _, x in ipairs(spec.arches) do
		halfCyl(lid, "Arch", spec.archW, R + 0.08, x, top, spec.metal, metalMat, spec.refl)
		rivetsOnArch(lid, x, R + 0.08, top, if spec.plateDeco == "gem" then 5 else 4, spec.rivet, 18, 162)
		if tierId == "Gold" and math.abs(x) < 1 then
			for _, a in ipairs({ 55, 125 }) do
				local ar = math.rad(a)
				local n = Vector3.new(0, math.sin(ar), -math.cos(ar))
				gem(lid, Vector3.new(x, top, 0) + n * (R + 0.13), n, 0.2, spec.gemColor)
			end
		end
	end

	-- front lock
	local fz = -(D / 2)
	if tierId == "Wood" then
		P(m, "LockPlate", Vector3.new(0.82, 0.72, 0.08), CFrame.new(0, top - 0.5, fz - 0.04), spec.metal, metalMat)
		P(lid, "Hasp", Vector3.new(0.72, 0.42, 0.08), CFrame.new(0, top + 0.02, fz - 0.1), spec.metal, metalMat)
		for _, x in ipairs({ -0.27, 0.27 }) do
			ball(lid, "Rivet", 0.11, Vector3.new(x, top + 0.1, fz - 0.15), spec.rivet)
			ball(m, "Rivet", 0.11, Vector3.new(x, top - 0.75, fz - 0.09), spec.rivet)
		end
		keyhole(m, top - 0.52, fz - 0.1)
	elseif tierId == "Bronze" then
		P(m, "LockPlate", Vector3.new(0.9, 0.95, 0.09), CFrame.new(0, top - 0.4, fz - 0.045), spec.metal, metalMat, nil, spec.refl)
		P(lid, "Hasp", Vector3.new(0.7, 0.34, 0.08), CFrame.new(0, top + 0.05, fz - 0.11), spec.metal, metalMat, nil, spec.refl)
		for _, p in ipairs({ Vector2.new(-0.32, -0.75), Vector2.new(0.32, -0.75), Vector2.new(-0.32, -0.12), Vector2.new(0.32, -0.12) }) do
			ball(m, "Rivet", 0.11, Vector3.new(p.X, top + p.Y, fz - 0.1), spec.rivet)
		end
		keyhole(m, top - 0.46, fz - 0.1)
	elseif tierId == "Silver" or tierId == "Gold" then
		-- shield lock
		P(m, "LockPlate", Vector3.new(0.78, 0.62, 0.08), CFrame.new(0, top - 0.42, fz - 0.04), spec.metal, metalMat, nil, spec.refl)
		P(m, "LockPoint", Vector3.new(0.5, 0.5, 0.08), CFrame.new(0, top - 0.75, fz - 0.04) * CFrame.Angles(0, 0, math.rad(45)), spec.metal, metalMat, nil, spec.refl)
		P(lid, "Hasp", Vector3.new(0.36, 0.5, 0.08), CFrame.new(0, top + 0.02, fz - 0.11), spec.metal, metalMat, nil, spec.refl)
		keyhole(m, top - 0.5, fz - 0.1)
		if tierId == "Gold" then
			-- crown on the hasp
			P(lid, "CrownBase", Vector3.new(0.78, 0.16, 0.1), CFrame.new(0, top + 0.3, fz - 0.12), spec.metal, metalMat, nil, spec.refl)
			for _, x in ipairs({ -0.27, 0, 0.27 }) do
				local s = if x == 0 then 0.24 else 0.18
				P(lid, "CrownSpike", Vector3.new(s, s, 0.09), CFrame.new(x, top + 0.42 + (if x == 0 then 0.04 else 0), fz - 0.12) * CFrame.Angles(0, 0, math.rad(45)), spec.metal, metalMat, nil, spec.refl)
			end
			gem(lid, Vector3.new(0, top + 0.31, fz - 0.18), Vector3.new(0, 0, -1), 0.14, spec.gemColor)
		else
			P(lid, "HaspLoop", Vector3.new(0.42, 0.1, 0.16), CFrame.new(0, top + 0.27, fz - 0.14), spec.metal, metalMat, nil, spec.refl)
		end
	else -- Rainbow: gold star + crystal
		local starCf = CFrame.new(0, top - 0.25, fz - 0.05)
		P(m, "Star1", Vector3.new(0.82, 0.82, 0.08), starCf, spec.metal, metalMat, nil, spec.refl)
		P(m, "Star2", Vector3.new(0.82, 0.82, 0.08), starCf * CFrame.Angles(0, 0, math.rad(45)), spec.metal, metalMat, nil, spec.refl)
		local crystal = P(m, "Crystal", Vector3.new(0.1, 0.6, 0.6), starCf * CFrame.new(0, 0, -0.08) * CFrame.Angles(0, math.rad(90), 0), C(236, 226, 255), Enum.Material.Glass, Enum.PartType.Cylinder, 0.35)
		crystal.Transparency = 0.05
		keyhole(m, top - 0.27, fz - 0.17)
	end

	if spec.handles then sideHandles(m, by + H * 0.55, spec.metal, spec.refl) end

	-- gold claw feet
	if spec.feet then
		for _, sx in ipairs({ -1, 1 }) do
			for _, sz in ipairs({ -1, 1 }) do
				local c = Vector3.new(sx * (W / 2 - 0.22), 0.2, sz * (D / 2 - 0.22))
				ball(m, "Foot", 0.48, c, spec.metal)
				for k = -1, 1 do
					ball(m, "Toe", 0.2, c + Vector3.new(k * 0.15 + sx * 0.08, -0.12, sz * 0.2), spec.rivet)
				end
				P(m, "FootScroll", Vector3.new(0.42, 0.3, 0.42), CFrame.new(c + Vector3.new(0, 0.2, 0)), spec.metal, metalMat, nil, spec.refl)
			end
		end
	end

	-- rainbow: pastel gradient panels + wings
	if spec.rainbow then
		local grad = ColorSequence.new({
			ColorSequenceKeypoint.new(0, C(255, 156, 208)), ColorSequenceKeypoint.new(0.3, C(255, 230, 140)),
			ColorSequenceKeypoint.new(0.55, C(150, 238, 204)), ColorSequenceKeypoint.new(0.8, C(150, 188, 255)),
			ColorSequenceKeypoint.new(1, C(204, 164, 255)),
		})
		for _, face in ipairs({ Enum.NormalId.Front, Enum.NormalId.Back, Enum.NormalId.Left, Enum.NormalId.Right }) do
			local sg = Instance.new("SurfaceGui")
			sg.Name = "Panel_" .. face.Name
			sg.Face = face
			sg.LightInfluence = 1
			sg.PixelsPerStud = 24
			sg.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
			local f = Instance.new("Frame")
			f.Size = UDim2.fromScale(1, 1)
			f.BorderSizePixel = 0
			f.BackgroundColor3 = Color3.new(1, 1, 1)
			f.Parent = sg
			local g = Instance.new("UIGradient")
			g.Color = grad
			g.Rotation = 25
			g.Parent = f
			sg.Parent = body
		end
		local cream = C(255, 249, 234)
		for _, sx in ipairs({ -1, 1 }) do
			local at = Vector3.new(sx * (W / 2 + 0.08), top + 0.05, -(D / 2 - 0.45))
			ball(m, "WingRoot", 0.24, at, spec.metal)
			-- 4 fanned feathers (outer one gold-edged), swept slightly back
			for i, spec2 in ipairs({ { 1.0, 18 }, { 0.88, 38 }, { 0.72, 58 }, { 0.54, 78 } }) do
				local L, a = spec2[1], spec2[2]
				local fcf = CFrame.new(at) * CFrame.Angles(0, 0, sx * math.rad(a)) * CFrame.Angles(0, sx * math.rad(-12), 0)
				P(m, "Feather" .. i, Vector3.new(L, 0.26, 0.06), fcf * CFrame.new(sx * L / 2, 0, (i - 1) * 0.015), if i == 1 then spec.metal else cream, Enum.Material.SmoothPlastic)
			end
		end
	end

	-- effects carrier
	local fx = P(m, "FX", Vector3.new(W + 0.6, H + R + 0.4, D + 0.6), CFrame.new(0, by + (H + R) / 2, 0), C(255, 255, 255))
	fx.Transparency = 1
	fx.CastShadow = false
	local burstColor = ({ Wood = C(230, 190, 140), Bronze = C(240, 170, 110), Silver = C(225, 235, 255), Gold = C(255, 214, 90), Rainbow = C(255, 200, 240) })[tierId]
	emitter(fx, "OpenBurst", {
		Enabled = false, Texture = SPARK_TEX, Color = ColorSequence.new(burstColor, Color3.new(1, 1, 1)), LightEmission = 0.7,
		Size = NS(0.45, 0), Transparency = NS(0.05, 1), Lifetime = NumberRange.new(0.6, 1.2), Speed = NumberRange.new(3, 6),
		SpreadAngle = Vector2.new(50, 50), EmissionDirection = Enum.NormalId.Top, Rate = 0,
	})
	if tierId == "Silver" then
		local l = Instance.new("PointLight")
		l.Name = "Glow"
		l.Color = C(225, 235, 255)
		l.Brightness = 0.8
		l.Range = 7
		l.Shadows = false
		l.Parent = fx
		emitter(fx, "Sparkle", {
			Texture = SPARK_TEX, Color = ColorSequence.new(C(235, 242, 255)), LightEmission = 0.6,
			Size = NS(0.22, 0), Transparency = NS(0.25, 1), Lifetime = NumberRange.new(0.8, 1.3), Speed = NumberRange.new(0.2, 0.6),
			Rate = 1.5, Shape = Enum.ParticleEmitterShape.Box, ShapeStyle = Enum.ParticleEmitterShapeStyle.Surface,
		})
	elseif tierId == "Gold" then
		local l = Instance.new("PointLight")
		l.Name = "Glow"
		l.Color = C(255, 204, 100)
		l.Brightness = 1.2
		l.Range = 9
		l.Shadows = false
		l.Parent = fx
		emitter(fx, "Sparkle", {
			Texture = SPARK_TEX, Color = ColorSequence.new(C(255, 226, 120), C(255, 246, 200)), LightEmission = 0.8,
			Size = NS(0.28, 0), Transparency = NS(0.1, 1), Lifetime = NumberRange.new(0.8, 1.4), Speed = NumberRange.new(0.3, 0.8),
			Rate = 3, Shape = Enum.ParticleEmitterShape.Box, ShapeStyle = Enum.ParticleEmitterShapeStyle.Surface,
		})
	elseif tierId == "Rainbow" then
		local l = Instance.new("PointLight")
		l.Name = "Glow"
		l.Color = C(255, 200, 240)
		l.Brightness = 2
		l.Range = 14
		l.Shadows = false
		l.Parent = fx
		local rainbow = ColorSequence.new({
			ColorSequenceKeypoint.new(0, C(255, 120, 170)), ColorSequenceKeypoint.new(0.2, C(255, 190, 110)),
			ColorSequenceKeypoint.new(0.4, C(255, 240, 120)), ColorSequenceKeypoint.new(0.6, C(130, 240, 170)),
			ColorSequenceKeypoint.new(0.8, C(120, 190, 255)), ColorSequenceKeypoint.new(1, C(200, 140, 255)),
		})
		emitter(fx, "Aura", {
			Texture = SMOKE_TEX, Color = rainbow, LightEmission = 1, LightInfluence = 0,
			Size = NS(1.8, 3.2), Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1), NumberSequenceKeypoint.new(0.25, 0.45), NumberSequenceKeypoint.new(1, 1) }),
			Lifetime = NumberRange.new(1.6, 2.4), Speed = NumberRange.new(0.3, 0.7), Rotation = NumberRange.new(0, 360), RotSpeed = NumberRange.new(-30, 30),
			Rate = 9, Shape = Enum.ParticleEmitterShape.Box, ShapeStyle = Enum.ParticleEmitterShapeStyle.Surface, EmissionDirection = Enum.NormalId.Top,
		})
		emitter(fx, "Sparkle", {
			Texture = SPARK_TEX, Color = rainbow, LightEmission = 1,
			Size = NS(0.36, 0), Transparency = NS(0, 1), Lifetime = NumberRange.new(0.9, 1.5), Speed = NumberRange.new(0.4, 1.2),
			Rate = 6, Shape = Enum.ParticleEmitterShape.Box, ShapeStyle = Enum.ParticleEmitterShapeStyle.Surface, RotSpeed = NumberRange.new(-90, 90),
		})
	end

	m:SetAttribute("HingeRel", CFrame.new(0, top, D / 2))
	m:SetAttribute("TopY", top + R)
	m.WorldPivot = CFrame.new(0, 0, 0)
	return m
end

local holder = SS:FindFirstChild("ExpeditionChestModels")
if holder then holder:Destroy() end
holder = Instance.new("Folder")
holder.Name = "ExpeditionChestModels"
local counts = {}
for _, id in ipairs({ "Wood", "Bronze", "Silver", "Gold", "Rainbow" }) do
	local m = build(id, SPEC[id])
	m.Parent = holder
	local n = 0
	for _, d in ipairs(m:GetDescendants()) do if d:IsA("BasePart") then n += 1 end end
	table.insert(counts, id .. "=" .. n)
	task.wait()
end
holder.Parent = SS
scratch:Destroy()
return table.concat(counts, " ")
