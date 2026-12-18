-- ExpeditionChestFXClient [ExpeditionsChests 2026-12-18]
-- Client-only polish for the farm-entrance expedition chests (workspace.ExpeditionChests):
-- Rainbow chest = PointLight slowly cycling through pastel rainbow hues (done here so the server never
-- replicates a per-frame colour change). Gold / Silver keep their fixed slight glow from the template.
local RunService = game:GetService("RunService")

local lights: { PointLight } = {}

local function track(m: Instance)
	if not m:IsA("Model") then return end
	task.defer(function()
		if m:GetAttribute("Tier") ~= "Rainbow" then return end
		local fx = m:WaitForChild("Chest", 5) and m.Chest:WaitForChild("FX", 5)
		local l = fx and fx:FindFirstChild("Glow")
		if l and l:IsA("PointLight") then table.insert(lights, l) end
	end)
end

local folder = workspace:WaitForChild("ExpeditionChests", math.huge)
for _, m in ipairs(folder:GetChildren()) do track(m) end
folder.ChildAdded:Connect(track)

local acc = 0
RunService.Heartbeat:Connect(function(dt)
	acc += dt
	if acc < 1 / 20 then return end -- 20 Hz is plenty for a slow colour cycle
	acc = 0
	local h = (os.clock() * 0.12) % 1
	for i = #lights, 1, -1 do
		local l = lights[i]
		if l.Parent == nil then
			table.remove(lights, i)
		else
			l.Color = Color3.fromHSV(h, 0.45, 1)
		end
	end
end)
