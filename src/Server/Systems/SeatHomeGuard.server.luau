--[[
    SeatHomeGuard (SitBugFix 2026-12-14)
    Studio path: ServerScriptService.World.SeatHomeGuard (Script)

    Anchored Seats (plaza benches) must never leave their spot. If anything teleports a
    seated character with PivotTo / CFrame, the SeatWeld drags the invisible Seat along and
    leaves it at the destination (e.g. a farm gate), where players then "sit on nothing".
    This guard remembers each anchored Seat's home CFrame and, if a Seat moves away,
    unseats the occupant and snaps the Seat back home.
]]

local RunService = game:GetService("RunService")

local CHECK_EVERY = 0.25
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

local function restore(seat: BasePart, home: CFrame)
	local occ = (seat :: any).Occupant :: Humanoid?
	local weld = seat:FindFirstChild("SeatWeld")
	if weld then
		weld:Destroy()
	end
	if occ then
		occ.Sit = false
	end
	seat.CFrame = home
	warn(("[SeatHomeGuard] %s was moved away from home; unseated occupant and restored it"):format(seat:GetFullName()))
end

local acc = 0
RunService.Heartbeat:Connect(function(dt)
	acc += dt
	if acc < CHECK_EVERY then
		return
	end
	acc = 0
	for seat, home in pairs(homes) do
		if seat.Parent and (seat.Position - home.Position).Magnitude > MAX_DRIFT then
			restore(seat, home)
		end
	end
end)
