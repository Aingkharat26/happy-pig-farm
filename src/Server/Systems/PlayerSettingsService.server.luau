--!strict
--[[
	PlayerSettingsService (Script, ServerScriptService)

	Saves each player's Settings menu choices (audio, graphics, battery saver, FOV, badges) so they
	survive a rejoin. Before this, every setting reset to default on each join, so phones had to turn
	"Battery Saver" on again every time.

	DataStore "PlayerSettings_v1", key "u_<UserId>" (one small table per player).
	  join   : player attributes SavedSettingsJSON (string, "" if none) and SettingsLoaded = true
	  save   : ReplicatedStorage.Events.SaveSettings:FireServer(table) from GameHUD
	           -> validated against a whitelist, written at most once per 8 s, on leave and on shutdown
]]

local DataStoreService = game:GetService("DataStoreService")
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local STORE_NAME = "PlayerSettings_v1"
local MIN_WRITE_GAP = 8

local store: DataStore? = nil
do
	local ok, ds = pcall(function()
		return DataStoreService:GetDataStore(STORE_NAME)
	end)
	if ok then
		store = ds
	else
		warn("[PlayerSettings] DataStore unavailable - settings will not persist: " .. tostring(ds))
	end
end

local events = ReplicatedStorage:FindFirstChild("Events")
if not events then
	local f = Instance.new("Folder")
	f.Name = "Events"
	f.Parent = ReplicatedStorage
	events = f
end
local remote = (events :: Instance):FindFirstChild("SaveSettings")
if not (remote and remote:IsA("RemoteEvent")) then
	local r = Instance.new("RemoteEvent")
	r.Name = "SaveSettings"
	r.Parent = events
	remote = r
end
local saveRemote = remote :: RemoteEvent

type Rule = { kind: string, min: number?, max: number?, maxLen: number? }
local RULES: { [string]: Rule } = {
	bgmEnabled = { kind = "boolean" },
	bgmVolume = { kind = "number", min = 0, max = 1 },
	bgmMode = { kind = "string", maxLen = 40 },
	ambienceEnabled = { kind = "boolean" },
	ambienceVolume = { kind = "number", min = 0, max = 1 },
	sfxEnabled = { kind = "boolean" },
	sfxVolume = { kind = "number", min = 0, max = 1 },
	lightingFX = { kind = "boolean" },
	shadows = { kind = "boolean" },
	lowDetail = { kind = "boolean" },
	cameraFOV = { kind = "number", min = 40, max = 100 },
	showBadges = { kind = "boolean" },
	autoChecked = { kind = "boolean" },
	limitedPigSfx = { kind = "boolean" },
	limitedPigSfxVolume = { kind = "number", min = 0, max = 1 },
}

local function sanitize(input: any): { [string]: any }?
	if typeof(input) ~= "table" then
		return nil
	end
	local out: { [string]: any } = {}
	for key, rule in RULES do
		local v = input[key]
		if typeof(v) == rule.kind then
			if rule.kind == "number" then
				if v ~= v then -- NaN
					continue
				end
				v = math.clamp(v, rule.min or -math.huge, rule.max or math.huge)
			elseif rule.kind == "string" then
				if #v > (rule.maxLen or 40) then
					continue
				end
			end
			out[key] = v
		end
	end
	return out
end

type State = { json: string, saved: string, lastWrite: number, timer: boolean }
local states: { [Player]: State } = {}

local function keyOf(plr: Player): string
	return "u_" .. tostring(plr.UserId)
end

local function write(plr: Player, st: State)
	if not store or st.json == st.saved or plr.UserId <= 0 then
		return
	end
	local json = st.json
	local ok, err = pcall(function()
		(store :: DataStore):SetAsync(keyOf(plr), json, { plr.UserId })
	end)
	st.lastWrite = os.clock()
	if ok then
		st.saved = json
	else
		warn("[PlayerSettings] save failed for " .. plr.UserId .. ": " .. tostring(err))
	end
end

local function scheduleWrite(plr: Player, st: State)
	if st.timer then
		return
	end
	local wait = math.max(0, MIN_WRITE_GAP - (os.clock() - st.lastWrite))
	st.timer = true
	task.delay(wait, function()
		st.timer = false
		if states[plr] == st then
			write(plr, st)
		end
	end)
end

local function onJoin(plr: Player)
	local st: State = { json = "", saved = "", lastWrite = 0, timer = false }
	states[plr] = st
	local raw = ""
	if store and plr.UserId > 0 then
		for attempt = 1, 3 do
			local ok, res = pcall(function()
				return (store :: DataStore):GetAsync(keyOf(plr))
			end)
			if ok then
				if typeof(res) == "string" then
					local okD, data = pcall(HttpService.JSONDecode, HttpService, res)
					local clean = okD and sanitize(data) or nil
					if clean then
						raw = HttpService:JSONEncode(clean)
					end
				end
				break
			end
			task.wait(attempt)
		end
	end
	st.json, st.saved = raw, raw
	if plr.Parent then
		plr:SetAttribute("SavedSettingsJSON", raw)
		plr:SetAttribute("SettingsLoaded", true)
	end
end

saveRemote.OnServerEvent:Connect(function(plr: Player, data: any)
	local st = states[plr]
	if not st then
		return
	end
	local clean = sanitize(data)
	if not clean then
		return
	end
	local ok, json = pcall(HttpService.JSONEncode, HttpService, clean)
	if not ok or #json > 2000 or json == st.json then
		return
	end
	st.json = json
	plr:SetAttribute("SavedSettingsJSON", json)
	scheduleWrite(plr, st)
end)

Players.PlayerAdded:Connect(onJoin)
for _, p in Players:GetPlayers() do
	task.spawn(onJoin, p)
end
Players.PlayerRemoving:Connect(function(plr: Player)
	local st = states[plr]
	if st then
		write(plr, st)
		states[plr] = nil
	end
end)
game:BindToClose(function()
	for plr, st in states do
		task.spawn(write, plr, st)
	end
	task.wait(2)
end)
