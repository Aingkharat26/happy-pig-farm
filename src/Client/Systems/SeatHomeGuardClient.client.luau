--[[
    SeatHomeGuardClient (SitBugFix 2026-12-14)
    Studio path: StarterPlayer.StarterPlayerScripts.SeatHomeGuardClient (LocalScript)

    Client half of ServerScriptService.World.SeatHomeGuard. A client-side teleport of a
    seated character (char:PivotTo) also moves the anchored Seat locally. If the seat this
    player sits on drifts from its home spot, stand the player up and put the seat back.
]]

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local player = Players.LocalPlayer
local MAX_DRIFT = 0.5
local homes: { [BasePart]: CFrame } = {}

local function track(inst: Instance)
	if (inst:IsA("Seat") or inst:IsA("VehicleSeat")) and inst.Anchored and not homes[inst] then
		homes[inst] = inst.CFrame
		inst.Destroying:Connect(function()
			homes[inst] = nil
		end)
	end
end

for _, d in ipairs(workspace:GetDescendants()) do
	track(d)
end
workspace.DescendantAdded:Connect(function(d)
	task.defer(track, d)
end)

local acc = 0
RunService.Heartbeat:Connect(function(dt)
	acc += dt
	if acc < 0.2 then
		return
	end
	acc = 0
	for seat, home in pairs(homes) do
		if seat.Parent and (seat.Position - home.Position).Magnitude > MAX_DRIFT then
			local char = player.Character
			local hum = char and char:FindFirstChildOfClass("Humanoid")
			if hum and hum.SeatPart == seat then
				local weld = seat:FindFirstChild("SeatWeld")
				if weld then
					weld:Destroy()
				end
				hum.Sit = false
			end
			seat.CFrame = home
		end
	end
end)
