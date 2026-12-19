--[[
    UIBorderGuard (StarterPlayer.StarterPlayerScripts.UIBorderGuard)  [UIAlphaBleed 2026-12-19]
    Most HUD/panels are built by scripts with Instance.new(), which leaves the
    engine default border: BorderSizePixel = 1, BorderColor3 = (27,42,53).
    That 1-px dark line shows as a faint black outline around panels, toasts,
    buttons and badges. This guard removes only that untouched default border
    on every GuiObject in PlayerGui (now and when added later).
    A border with any other colour/size is treated as intentional and kept.
    Opt-out: set attribute KeepBorder = true on the GuiObject.
]]
local Players = game:GetService("Players")
local player = Players.LocalPlayer
local playerGui = player:WaitForChild("PlayerGui")

local function isDefaultBorderColor(c: Color3): boolean
    return math.abs(c.R * 255 - 27) < 1.5 and math.abs(c.G * 255 - 42) < 1.5 and math.abs(c.B * 255 - 53) < 1.5
end

local function fix(o: Instance)
    if o:IsA("GuiObject") and o.BorderSizePixel == 1 and not o:GetAttribute("KeepBorder")
        and isDefaultBorderColor(o.BorderColor3) then
        o.BorderSizePixel = 0
    end
end

for _, d in ipairs(playerGui:GetDescendants()) do
    fix(d)
end
playerGui.DescendantAdded:Connect(function(d)
    fix(d)
    -- some builders set the border after parenting in the same frame
    task.defer(fix, d)
end)
