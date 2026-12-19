--!strict
-- [ForageMap 2026-12-19 v2] แมพหาของป่าที่ 1 "ทุ่งหญ้าชนบท" (ForageMap_1_Meadow) — โมเดลจาก Blender ทั้งหมด
-- ทุกอย่างที่มองเห็นเป็น MeshPart ที่ปั้นใน Blender (assets/forage_maps/meadow/scripts) แล้วอัปโหลดเป็น Model 4 ชุด:
--   Kit (พร็อพ 35 แบบ ใช้ซ้ำด้วย Clone), Terrain (พื้น 64 แผ่น + ทางเดิน + น้ำ), Scenery (ภูเขา + ป่า), Detail (ขอบหิน + ของประดับ + เมฆ)
-- Part ของ Roblox เหลือเฉพาะของเล่นที่มองไม่เห็น: InvisibleWall x4, TeleportTarget, จุดวาง Prompt/ป้ายข้อความ
-- ตำแหน่งทั้งหมดมาจาก MeadowMapData (สร้างจาก meadow_manifest.json ด้วย meadow_to_luau.py)
--
-- ใช้ใน Command Bar (Edit):
--   local B = require(game.ServerScriptService.World.BuildForageMap_Meadow:Clone()) ; B.Build() ; B.Validate()
-- ครั้งแรกจะ LoadAsset ไปเก็บไว้ที่ ServerStorage.ForageMapAssets.Meadow (ครั้งต่อไปใช้ของที่เก็บไว้)

local CollectionService = game:GetService("CollectionService")
local InsertService = game:GetService("InsertService")
local ServerStorage = game:GetService("ServerStorage")

local Data = require(script.Parent:WaitForChild("MeadowMapData"))

local M = {}
M.MapName = "ForageMap_1_Meadow"
M.Origin = Vector3.new(8000, 0, 0)
M.WallHalf = 252
M.ZoneId = "Meadow"
M.NodeTag = "ForageNode"

local O = M.Origin
local CREAM = Color3.fromRGB(250, 243, 228)
local WOOD = Color3.fromRGB(150, 98, 56)
local LAMP = Color3.fromRGB(255, 214, 140)
local GOLD = Color3.fromRGB(255, 200, 48)
local SPARKLE = "rbxassetid://114723886601966" -- T_GoldSparkle (generated, assets/forage_maps/meadow/scripts/make_sparkle.py)

local function v3(t: { number }): Vector3
	return Vector3.new(t[1], t[2], t[3])
end

-- ------------------------------------------------------------ assets
local function assetFolder(): Folder
	local root = ServerStorage:FindFirstChild("ForageMapAssets")
	if not root then
		root = Instance.new("Folder")
		root.Name = "ForageMapAssets"
		root.Parent = ServerStorage
	end
	local f = root:FindFirstChild("Meadow")
	if not f then
		f = Instance.new("Folder")
		f.Name = "Meadow"
		f.Parent = root
	end
	return f :: Folder
end

local function meshIndex(): { [string]: MeshPart }
	local f = assetFolder()
	local idx: { [string]: MeshPart } = {}
	for key, id in pairs(Data.Assets) do
		local m = f:FindFirstChild(key)
		if not m or m:GetAttribute("AssetId") ~= id then
			if m then m:Destroy() end
			m = InsertService:LoadAsset(id)
			m.Name = key
			m:SetAttribute("AssetId", id)
			m.Parent = f
		end
		for _, d in ipairs(m:GetDescendants()) do
			if d:IsA("MeshPart") then idx[d.Name] = d end
		end
	end
	return idx
end

-- ------------------------------------------------------------ helpers
local function folder(parent: Instance, name: string): Folder
	local f = parent:FindFirstChild(name)
	if f and f:IsA("Folder") then return f end
	local n = Instance.new("Folder")
	n.Name = name
	n.Parent = parent
	return n
end

local function invisible(name: string, size: Vector3, cf: CFrame, parent: Instance): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Size = size
	p.CFrame = cf
	p.Anchored = true
	p.CanCollide = false
	p.CanTouch = false
	p.CanQuery = false
	p.CastShadow = false
	p.Transparency = 1
	p.Parent = parent
	return p
end

local function fidelity(name: string?): Enum.CollisionFidelity
	if name == "PreciseConvexDecomposition" then return Enum.CollisionFidelity.PreciseConvexDecomposition end
	if name == "Hull" then return Enum.CollisionFidelity.Hull end
	if name == "Box" then return Enum.CollisionFidelity.Box end
	return Enum.CollisionFidelity.Default
end

local function prep(mp: MeshPart, collide: boolean, fid: string?)
	mp.Anchored = true
	mp.CanCollide = collide
	mp.CanTouch = false
	mp.CanQuery = collide
	mp.Material = Enum.Material.SmoothPlastic
	pcall(function() mp.CollisionFidelity = fidelity(fid) end)
	pcall(function() mp.RenderFidelity = Enum.RenderFidelity.Automatic end)
end

local function textGui(part: BasePart, face: Enum.NormalId, title: string, sub: string?)
	local sg = Instance.new("SurfaceGui")
	sg.Face = face
	sg.SizingMode = Enum.SurfaceGuiSizingMode.PixelsPerStud
	sg.PixelsPerStud = 50
	sg.LightInfluence = 0.4
	sg.Parent = part
	local bg = Instance.new("Frame")
	bg.Size = UDim2.new(1, -24, 1, -24)
	bg.Position = UDim2.fromOffset(12, 12)
	bg.BackgroundColor3 = CREAM
	bg.Parent = sg
	local c = Instance.new("UICorner")
	c.CornerRadius = UDim.new(0, 18)
	c.Parent = bg
	local s = Instance.new("UIStroke")
	s.Color = WOOD
	s.Thickness = 6
	s.Parent = bg
	local t = Instance.new("TextLabel")
	t.BackgroundTransparency = 1
	t.Size = UDim2.new(1, -20, if sub then 0.58 else 1, 0)
	t.Position = UDim2.fromOffset(10, 0)
	t.Font = Enum.Font.FredokaOne
	t.TextScaled = true
	t.TextColor3 = Color3.fromRGB(72, 38, 16)
	t.Text = title
	t.Parent = bg
	if sub then
		local st = t:Clone()
		st.Size = UDim2.new(1, -20, 0.36, 0)
		st.Position = UDim2.new(0, 10, 0.6, 0)
		st.TextColor3 = Color3.fromRGB(132, 86, 48)
		st.Text = sub
		st.Parent = bg
	end
end

local function prompt(parent: Instance, name: string, action: string, object: string)
	local pr = Instance.new("ProximityPrompt")
	pr.Name = name
	pr.ActionText = action
	pr.ObjectText = object
	pr.HoldDuration = 0
	pr.MaxActivationDistance = 12
	pr.RequiresLineOfSight = false
	pr.KeyboardKeyCode = Enum.KeyCode.E
	pr.Parent = parent
	return pr
end

local SPIN_SRC = [[-- [ForageMap 2026-12-19] หมุนใบพัดกังหันลม (ฝั่ง client เท่านั้น)
local RunService = game:GetService("RunService")
local blades = script.Parent
local hub = blades:WaitForChild("Hub", 30)
if not hub then return end
local pivot = CFrame.lookAt(hub.Position, hub.Position + Vector3.new(0, 0, 1))
local offsets = {}
for _, d in ipairs(blades:GetDescendants()) do
	if d:IsA("BasePart") then offsets[d] = pivot:ToObjectSpace(d.CFrame) end
end
local angle = 0
RunService.Heartbeat:Connect(function(dt)
	angle = (angle + dt * 0.55) % (math.pi * 2)
	local c = pivot * CFrame.Angles(0, 0, angle)
	for p, off in pairs(offsets) do p.CFrame = c * off end
end)
]]

-- ------------------------------------------------------------ build
function M.Build()
	local t0 = os.clock()
	local idx = meshIndex()
	local old = workspace:FindFirstChild(M.MapName)
	if old then old:Destroy() end
	local MAP = Instance.new("Model")
	MAP.Name = M.MapName
	MAP.WorldPivot = CFrame.new(O)
	MAP:SetAttribute("ForageZoneId", M.ZoneId)
	MAP:SetAttribute("BuiltBy", "BuildForageMap_Meadow v2 (Blender meshes) 2026-12-19")
	local F = {}
	for _, n in ipairs({ "Ground", "Paths", "Water", "Mountains", "Forest", "Landmarks", "Lamps", "Decor", "Sky", "AirshipDock", "ForageNodes", "InvisibleWalls" }) do
		F[n] = folder(MAP, n)
	end
	local stats = { meshes = 0, chunks = 0, props = 0, missing = {} :: { string } }

	-- merged world meshes {name, group, kind, cx,cy,cz, sx,sy,sz}
	local CHUNK_FID = { ground = "PreciseConvexDecomposition", path = "PreciseConvexDecomposition", mountain = "Hull" }
	for i, c in ipairs(Data.Chunks) do
		local name, group, kind = c[1], c[2], c[3]
		local src = idx[name]
		if not src then
			table.insert(stats.missing, name)
			continue
		end
		local mp = src:Clone()
		mp.Size = Vector3.new(c[7], c[8], c[9])
		mp.CFrame = CFrame.new(O + Vector3.new(c[4], c[5], c[6]))
		prep(mp, CHUNK_FID[kind] ~= nil, CHUNK_FID[kind])
		local k = kind
		if k == "water" then
			mp.Transparency = 0.22
			mp.Reflectance = 0.06
			mp.CastShadow = false
		elseif k == "sky" then
			mp.CastShadow = false
		elseif k == "ground" or k == "path" then
			mp.CastShadow = false
		end
		mp.Parent = F[group] or F.Landmarks
		stats.chunks += 1
		if i % 16 == 0 then task.wait() end
	end
	MAP.Parent = workspace

	-- prototypes placed by clone {proto, group, x,y,z, yaw, scale, name?, nodeType?}
	local named: { [string]: Instance } = {}
	local nodeCount: { [string]: number } = {}
	for i, row in ipairs(Data.Places) do
		local r = { p = row[1], g = row[2], n = row[8], nt = row[9] }
		local proto = Data.Protos[r.p]
		local src = idx[r.p]
		if not (proto and src) then
			table.insert(stats.missing, r.p)
			continue
		end
		local sc = row[7]
		local s = if type(sc) == "table" then v3(sc) else Vector3.one * sc
		local mp = src:Clone()
		mp.Size = v3(proto.s) * s
		local baseCF = CFrame.new(O + Vector3.new(row[3], row[4], row[5])) * CFrame.Angles(0, row[6], 0)
		mp.CFrame = baseCF * CFrame.new(v3(proto.c) * s)
		prep(mp, proto.col, proto.fid)
		if proto.light then
			local a = Instance.new("Attachment")
			a.Name = "Light"
			a.Position = (v3(proto.light) - v3(proto.c)) * s
			a.Parent = mp
			local pl = Instance.new("PointLight")
			pl.Color = LAMP
			pl.Range = if r.p == "Airship" then 14 else 16
			pl.Brightness = 1.1
			pl.Shadows = false
			pl.Parent = a
		end
		local parent = F[r.g] or F.Landmarks
		if r.g == "ForageNodes" then
			local m = Instance.new("Model")
			m.Name = r.n or r.p
			mp.Name = "Node"
			mp.Parent = m
			m.PrimaryPart = mp
			local nt = r.nt or "BerryBush"
			nodeCount[nt] = (nodeCount[nt] or 0) + 1
			m:SetAttribute("NodeType", nt)
			m:SetAttribute("Cooldown", if nt == "GoldenBerryBush" then 300 else 60)
			m:SetAttribute("ZoneId", M.ZoneId)
			m:SetAttribute("NodeId", ("Meadow_%s_%02d"):format(nt, nodeCount[nt]))
			if nt == "GoldenBerryBush" then m:SetAttribute("Secret", true) end
			if r.p == "Node_GoldenBerryBush" then
				-- glowing gold berries = separate Neon MeshPart sharing the bush base point
				local gbP, gsrc = Data.Protos.Node_GoldenBerries, idx.Node_GoldenBerries
				if gbP and gsrc then
					local b = gsrc:Clone()
					b.Name = "GoldenBerries"
					b.Size = v3(gbP.s) * s
					b.CFrame = baseCF * CFrame.new(v3(gbP.c) * s)
					prep(b, false, nil)
					b.Material = Enum.Material.Neon
					b.Color = GOLD
					b.TextureID = ""
					b.CastShadow = false
					b.Parent = m
				end
				local light = Instance.new("PointLight")
				light.Color = GOLD
				light.Range = 10
				light.Brightness = 0.8
				light.Shadows = false
				light.Parent = mp
				local pe = Instance.new("ParticleEmitter")
				pe.Name = "GoldSparkle"
				pe.Texture = SPARKLE
				pe.Color = ColorSequence.new(Color3.fromRGB(255, 236, 160))
				pe.LightEmission = 1
				pe.Rate = 3
				pe.Lifetime = NumberRange.new(1.2, 2)
				pe.Speed = NumberRange.new(0.3, 0.8)
				pe.SpreadAngle = Vector2.new(180, 180)
				pe.Rotation = NumberRange.new(0, 45)
				pe.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0), NumberSequenceKeypoint.new(0.3, 0.7), NumberSequenceKeypoint.new(1, 0) })
				pe.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.2), NumberSequenceKeypoint.new(1, 1) })
				pe.Parent = mp
			end
			m.Parent = parent
			CollectionService:AddTag(m, M.NodeTag)
		elseif r.n then
			local m = Instance.new("Model")
			m.Name = r.n
			mp.Parent = m
			m.PrimaryPart = mp
			m.Parent = parent
			named[r.n] = m
		else
			mp.Parent = parent
		end
		stats.props += 1
		if i % 25 == 0 then task.wait() end
	end

	-- windmill blades (spin on the client)
	local bladesModel = named.WindmillBlades
	if bladesModel then
		local hub = (bladesModel :: Model).PrimaryPart :: BasePart
		hub.Name = "Hub"
		bladesModel.Name = "Blades"
		bladesModel.Parent = named.Windmill or F.Landmarks
		local spin = Instance.new("Script")
		spin.Name = "SpinBlades"
		spin.RunContext = Enum.RunContext.Client
		spin.Source = SPIN_SRC
		spin.Parent = bladesModel
	end

	-- dock gameplay: TeleportTarget, return sign, buyer stall
	local dock = F.AirshipDock
	local tp = Data.Points.TeleportTarget
	local tpPos = O + Vector3.new(tp.x, tp.y, tp.z)
	invisible("TeleportTarget", Vector3.new(6, 1, 6), CFrame.lookAt(tpPos, tpPos + Vector3.new(tp.fx, 0, tp.fz)), dock)
	local sign = named.ReturnSign :: Model?
	if sign and sign.PrimaryPart then
		-- board centre is (0, 5.4, 0) in the proto (front = +Z), 9 x 4.2 x 0.6
		local base = sign.PrimaryPart.CFrame * CFrame.new(-v3(Data.Protos.SignBoard.c))
		local board = invisible("Board", Vector3.new(8.6, 3.9, 0.68), base * CFrame.new(0, 5.4, 0), sign)
		textGui(board, Enum.NormalId.Back, "กลับฟาร์ม", "Back to Farm")
		textGui(board, Enum.NormalId.Front, "กลับฟาร์ม", "Back to Farm")
		prompt(board, "ForageReturnPrompt", "วาร์ปกลับฟาร์ม", "กลับฟาร์ม")
	end
	local stall = named.ForageStall :: Model?
	if stall and stall.PrimaryPart then
		local base = stall.PrimaryPart.CFrame * CFrame.new(-v3(Data.Protos.ForageStall.c))
		local counter = invisible("Counter", Vector3.new(12, 3.4, 3.2), base * CFrame.new(0, 1.7, 0), stall)
		prompt(counter, "ForageShopPrompt", "ขายของป่า", "ร้านรับซื้อของป่า")
		local sb = invisible("SignText", Vector3.new(8.6, 2.0, 0.5), base * CFrame.new(0, 11.6, 2.3), stall)
		textGui(sb, Enum.NormalId.Back, "ร้านรับซื้อของป่า", "Forage Buyer")
		textGui(sb, Enum.NormalId.Front, "ร้านรับซื้อของป่า", "Forage Buyer")
	end

	-- invisible walls
	local h, th = 420, 4
	local L = M.WallHalf * 2 + th * 2
	for _, d in ipairs({ { 0, -1 }, { 0, 1 }, { -1, 0 }, { 1, 0 } }) do
		local pos = O + Vector3.new(d[1] * (M.WallHalf + th / 2), h / 2 - 20, d[2] * (M.WallHalf + th / 2))
		local size = if d[1] == 0 then Vector3.new(L, h, th) else Vector3.new(th, h, L)
		local p = Instance.new("Part")
		p.Name = "InvisibleWall"
		p.Size = size
		p.CFrame = CFrame.new(pos)
		p.Transparency = 1
		p.CanCollide = true
		p.Anchored = true
		p.CastShadow = false
		p.CanQuery = false
		p.CanTouch = false
		p.Parent = F.InvisibleWalls
	end

	for _, d in ipairs(MAP:GetDescendants()) do
		if d:IsA("MeshPart") then stats.meshes += 1 end
	end
	local msg = ("[ForageMap] %s built from Blender meshes: %d MeshParts (%d chunks, %d props), %d instances total, missing=%d (%.1fs)"):format(
		M.MapName, stats.meshes, stats.chunks, stats.props, #MAP:GetDescendants(), #stats.missing, os.clock() - t0)
	print(msg)
	for _, n in ipairs(stats.missing) do warn("  missing mesh", n) end
	return MAP, msg
end

-- ตรวจกฎของแมพ
function M.Validate(): { string }
	local issues = {}
	local map = workspace:FindFirstChild(M.MapName)
	if not map then return { "map missing" } end
	local dock = map:FindFirstChild("AirshipDock")
	if not (dock and dock:FindFirstChild("TeleportTarget")) then table.insert(issues, "TeleportTarget missing") end
	if not map:FindFirstChild("ForageReturnPrompt", true) then table.insert(issues, "ForageReturnPrompt missing") end
	if not map:FindFirstChild("ForageShopPrompt", true) then table.insert(issues, "ForageShopPrompt missing") end
	local n = 0
	local per: { [string]: number } = {}
	for _, m in ipairs(map.ForageNodes:GetChildren()) do
		n += 1
		if not m:IsA("Model") or not m.PrimaryPart then table.insert(issues, m.Name .. " no PrimaryPart") end
		if not CollectionService:HasTag(m, M.NodeTag) then table.insert(issues, m.Name .. " no tag") end
		local nt = m:GetAttribute("NodeType")
		if typeof(nt) ~= "string" or typeof(m:GetAttribute("Cooldown")) ~= "number" then table.insert(issues, m.Name .. " attrs") end
		per[nt or "?"] = (per[nt or "?"] or 0) + 1
	end
	if n < 25 or n > 35 then table.insert(issues, "node count " .. n) end
	local parts, meshes = 0, 0
	for _, d in ipairs(map:GetDescendants()) do
		if d:IsA("BasePart") then
			if not d.Anchored then table.insert(issues, "unanchored " .. d:GetFullName()) end
			if d:IsA("MeshPart") then
				meshes += 1
			elseif d.Transparency < 1 then
				parts += 1
				table.insert(issues, "visible Roblox Part " .. d:GetFullName())
			end
		end
	end
	local walls = 0
	for _, w in ipairs(map.InvisibleWalls:GetChildren()) do
		if w.Name == "InvisibleWall" and w.Transparency == 1 and w.CanCollide and w.Anchored then walls += 1 end
	end
	if walls ~= 4 then table.insert(issues, "walls " .. walls) end
	print(("[ForageMap] Validate: %d nodes (Berry %d, Carrot %d, Honey %d, Golden %d), %d MeshParts, %d visible Parts, %d issues"):format(
		n, per.BerryBush or 0, per.CarrotPatch or 0, per.HoneyHive or 0, per.GoldenBerryBush or 0, meshes, parts, #issues))
	for _, s in ipairs(issues) do warn("  -", s) end
	return issues
end

return M
