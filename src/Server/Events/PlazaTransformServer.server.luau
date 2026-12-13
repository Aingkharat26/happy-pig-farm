--!strict
--[[
	PlazaTransformServer (Script, ServerScriptService) - bootstrap for PlazaTransformService (its child).

	Triggers:
	  * Santa Sleigh Event loop (30 min): ChristmasEventServer publishes ReplicatedStorage attribute
	    SantaEvent_State = Waiting | Warning | Active | Cleanup.
	      Warning / Active -> Christmas tree      Cleanup / Waiting -> fountain
	    (the tree rises with the 60 s warning and turns back into the fountain as soon as the event ends,
	     including an admin stop)
	  * Studio test: toggle this Script's attribute TestChristmasMode in the Properties panel while playing.
	  * Admin chat: "/plaza on", "/plaza off", "/plaza toggle" (players with attribute IsGameAdmin, or anyone in Studio).
	  * Other server code: require(ServerScriptService.PlazaTransformServer.PlazaTransformService).SetPlazaState(bool)
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local Service = require(script:WaitForChild("PlazaTransformService"))
Service.Init()

local SANTA_ON: { [string]: boolean } = { Warning = true, Active = true }

local function onSantaState()
	local st = ReplicatedStorage:GetAttribute("SantaEvent_State")
	if typeof(st) ~= "string" then
		return
	end
	Service.SetPlazaState(SANTA_ON[st] == true)
end
ReplicatedStorage:GetAttributeChangedSignal("SantaEvent_State"):Connect(onSantaState)
task.defer(onSantaState)

-- Studio / admin test trigger
if script:GetAttribute("TestChristmasMode") == nil then
	script:SetAttribute("TestChristmasMode", false)
end
script:GetAttributeChangedSignal("TestChristmasMode"):Connect(function()
	Service.SetPlazaState(script:GetAttribute("TestChristmasMode") == true)
end)

local function hookChat(plr: Player)
	plr.Chatted:Connect(function(msg: string)
		local cmd, arg = string.match(string.lower(msg), "^/(plaza)%s*(%a*)")
		if cmd == nil then
			return
		end
		if not (plr:GetAttribute("IsGameAdmin") == true or RunService:IsStudio()) then
			return
		end
		if arg == "on" then
			Service.SetPlazaState(true)
		elseif arg == "off" then
			Service.SetPlazaState(false)
		else
			Service.SetPlazaState(not Service.GetState())
		end
	end)
end
for _, p in Players:GetPlayers() do
	hookChat(p)
end
Players.PlayerAdded:Connect(hookChat)
