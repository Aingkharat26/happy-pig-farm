--!strict
--[[
    ============================================================
    ADMIN SERVER OPS (2026-12-13) — BROADCAST + REBOOT SERVER
    ============================================================
    Location : ServerScriptService.Services.AdminServerOpsService (ModuleScript)
    Started  : RewardsAndAdminService.Start()  ->  AdminServerOps.Start()
    Used by  : Remotes.AdminPanelAction actions "Broadcast" / "RebootServer" (admin-checked there via AdminConfig.IsAdmin)

    BROADCAST
      - text 1..200 chars, 1 per 5 s per admin
      - TextService:FilterStringAsync(..., PublicChat):GetNonChatStringForBroadcastAsync()
      - Remotes.AdminAnnouncement:FireAllClients({ Kind = "Broadcast", ... })  -> AdminAnnouncementUI banner + system chat line
      - AllServers = true  -> MessagingService topic "AdminBroadcast_RaiseAPiggy" (every live server shows it)

    REBOOT (soft shutdown)
      1) ReserveServer (holding server)  2) countdown banner N s (5..60, default 10)
      3) PigDataStore.SaveAll()  4) TeleportAsync everyone -> reserved holding server
      5) holding server waits HOLD_SECONDS, then TeleportAsync each player back to a fresh public server
      - ReplicatedStorage attribute AdminRebootLock = true: PlayerService.addPlayer loads no farm/data for new joiners,
        and they are sent to the holding server too (max MAX_BOUNCES hops, then kick with "please rejoin").
      - ANY reserved server (PrivateServerId ~= "" and PrivateServerOwnerId == 0) is treated as the holding server.
        If reserved servers are ever used for something else, give them TeleportData and check it here.
      - Studio: countdown + save only, teleport skipped (logged "Studio: skipped teleport").
      - game:BindToClose already saves in PigDataStore.Start() and PlayerSettingsService.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TextService = game:GetService("TextService")
local MessagingService = game:GetService("MessagingService")
local TeleportService = game:GetService("TeleportService")

local PigDataStore = require(script.Parent.Parent.Data.PigDataStore)

local TOPIC = "AdminBroadcast_RaiseAPiggy"
local MAX_LEN = 200
local COOLDOWN = 5
local BANNER_SECONDS = 8
local HOLD_SECONDS = 10
local MAX_BOUNCES = 3
local REJOIN_MSG = "เซิร์ฟเวอร์กำลังรีบูต กรุณาเข้าเกมใหม่อีกครั้ง (Server is rebooting - please rejoin)"

local Ops = {}
local started = false
local announceRemote: RemoteEvent? = nil
local lastBroadcastAt: { [number]: number } = {}
local rebooting = false
local teleportPhase = false
local holdingCode: string? = nil
local isStudio = RunService:IsStudio()

local function isHoldingServer(): boolean
	return game.PrivateServerId ~= "" and game.PrivateServerOwnerId == 0
end
Ops.IsHoldingServer = isHoldingServer

function Ops.IsRebooting(): boolean
	return rebooting or isHoldingServer()
end

local function remote(): RemoteEvent
	if announceRemote then
		return announceRemote
	end
	local remotes = ReplicatedStorage:FindFirstChild("Remotes")
	if not remotes then
		remotes = Instance.new("Folder")
		remotes.Name = "Remotes"
		remotes.Parent = ReplicatedStorage
	end
	local r = remotes:FindFirstChild("AdminAnnouncement")
	if not r then
		r = Instance.new("RemoteEvent")
		r.Name = "AdminAnnouncement"
		r.Parent = remotes
	end
	announceRemote = r :: RemoteEvent
	return r :: RemoteEvent
end

local function fireAll(payload: { [string]: any })
	remote():FireAllClients(payload)
end

local function status(text: string, ok: boolean?)
	print("[AdminReboot] " .. text)
	fireAll({ Kind = "RebootStatus", Text = text, Ok = ok ~= false })
end

local function cleanText(text: any): string?
	if type(text) ~= "string" then
		return nil
	end
	local t = string.gsub(text, "%c", " ")
	t = string.gsub(t, "%s+", " ")
	return string.match(t, "^%s*(.-)%s*$")
end

local function bounceOf(p: Player): number
	local ok, data = pcall(function()
		return p:GetJoinData()
	end)
	local td = if ok and type(data) == "table" then data.TeleportData else nil
	if type(td) == "table" and type(td.Bounce) == "number" then
		return td.Bounce
	end
	return 0
end

-- ============================================================
-- BROADCAST
-- ============================================================
function Ops.Broadcast(admin: Player, text: any, allServers: boolean?): (boolean, string)
	local raw = cleanText(text)
	if not raw or raw == "" then
		return false, "พิมพ์ข้อความก่อนกดประกาศ"
	end
	local len = utf8.len(raw) or #raw
	if len > MAX_LEN then
		return false, ("ข้อความยาวเกิน %d ตัวอักษร (%d)"):format(MAX_LEN, len)
	end
	local now = os.clock()
	local last = lastBroadcastAt[admin.UserId]
	if last and now - last < COOLDOWN then
		return false, ("ส่งถี่เกินไป รออีก %d วินาที"):format(math.ceil(COOLDOWN - (now - last)))
	end
	local okF, filtered = pcall(function()
		local result = TextService:FilterStringAsync(raw, admin.UserId, Enum.TextFilterContext.PublicChat)
		return result:GetNonChatStringForBroadcastAsync()
	end)
	if not okF or type(filtered) ~= "string" then
		return false, "กรองข้อความไม่สำเร็จ: " .. tostring(filtered)
	end
	lastBroadcastAt[admin.UserId] = now
	fireAll({
		Kind = "Broadcast",
		Text = filtered,
		By = admin.DisplayName,
		Duration = BANNER_SECONDS,
		Scope = if allServers then "All" else "Server",
	})
	local scope = "this server"
	if allServers then
		local okP, err = pcall(function()
			MessagingService:PublishAsync(TOPIC, { Text = filtered, By = admin.DisplayName, JobId = game.JobId })
		end)
		scope = if okP then "all servers" else ("this server only - publish failed: " .. tostring(err))
	end
	print(("[AdminBroadcast] %s (%s): %s"):format(admin.Name, scope, filtered))
	return true, ("Broadcast (%s): %s"):format(scope, filtered)
end

-- ============================================================
-- REBOOT
-- ============================================================
local function clearRebootState()
	rebooting = false
	teleportPhase = false
	ReplicatedStorage:SetAttribute("AdminRebootLock", nil)
	ReplicatedStorage:SetAttribute("AdminRebootEndsAt", nil)
end

local function sendToHolding(list: { Player }, bounce: number)
	local targets = {}
	for _, p in list do
		if p.Parent == Players then
			if bounce > MAX_BOUNCES then
				p:Kick(REJOIN_MSG)
			else
				table.insert(targets, p)
			end
		end
	end
	if #targets == 0 or not holdingCode then
		return
	end
	local options = Instance.new("TeleportOptions")
	options.ReservedServerAccessCode = holdingCode :: string
	options:SetTeleportData({ AdminReboot = true, Bounce = bounce, From = game.JobId })
	local ok, err = pcall(function()
		TeleportService:TeleportAsync(game.PlaceId, targets, options)
	end)
	if not ok then
		warn("[AdminReboot] teleport to holding failed: " .. tostring(err))
		for _, p in targets do
			if p.Parent == Players then
				p:Kick(REJOIN_MSG)
			end
		end
	end
end

local function runReboot(admin: Player, secs: number)
	local endsAt = workspace:GetServerTimeNow() + secs
	while workspace:GetServerTimeNow() < endsAt do
		task.wait(0.25)
	end
	status("กำลังบันทึกข้อมูลผู้เล่นทุกคน...", true)
	local okSave, saved, total = pcall(PigDataStore.SaveAll)
	if okSave then
		status(("บันทึกข้อมูลแล้ว %d/%d คน"):format(saved, total), saved == total)
	else
		status("บันทึกข้อมูลผิดพลาด: " .. tostring(saved) .. " (BindToClose จะเซฟอีกรอบ)", false)
	end
	if isStudio then
		status("Studio: skipped teleport (นับถอยหลัง + เซฟเสร็จ ไม่ย้ายเซิร์ฟเวอร์)", true)
		fireAll({ Kind = "RebootDone", Text = "Studio: ข้ามการย้ายเซิร์ฟเวอร์" })
		clearRebootState()
		return
	end
	teleportPhase = true
	fireAll({ Kind = "RebootTeleport" })
	status(("ย้ายผู้เล่น %d คนไปเซิร์ฟเวอร์ใหม่..."):format(#Players:GetPlayers()), true)
	sendToHolding(Players:GetPlayers(), 1)
	-- anyone still here after 30 s (teleport stuck): kick, data is saved again on PlayerRemoving
	task.delay(30, function()
		for _, p in Players:GetPlayers() do
			p:Kick(REJOIN_MSG)
		end
	end)
	_ = admin
end

function Ops.Reboot(admin: Player, seconds: any): (boolean, string)
	if isHoldingServer() then
		return false, "นี่คือเซิร์ฟเวอร์พักระหว่างรีบูต"
	end
	if rebooting then
		return false, "กำลังรีบูตอยู่แล้ว"
	end
	local secs = math.clamp(math.floor(tonumber(seconds) or 10), 5, 60)
	rebooting = true
	if not isStudio then
		local ok, code = pcall(function()
			return TeleportService:ReserveServer(game.PlaceId)
		end)
		if not ok or type(code) ~= "string" then
			clearRebootState()
			return false, "ReserveServer ไม่สำเร็จ ยกเลิกรีบูต: " .. tostring(code)
		end
		holdingCode = code
	end
	local endsAt = workspace:GetServerTimeNow() + secs
	ReplicatedStorage:SetAttribute("AdminRebootLock", true)
	ReplicatedStorage:SetAttribute("AdminRebootEndsAt", endsAt)
	fireAll({ Kind = "Reboot", Seconds = secs, EndsAt = endsAt, By = admin.DisplayName })
	print(("[AdminReboot] %s started a %d s reboot countdown"):format(admin.Name, secs))
	task.spawn(runReboot, admin, secs)
	return true, ("Reboot countdown %d s started%s"):format(secs, if isStudio then " (Studio: teleport will be skipped)" else "")
end

-- ============================================================
-- START
-- ============================================================
local function holdPlayer(p: Player)
	local bounce = bounceOf(p)
	task.delay(HOLD_SECONDS, function()
		if p.Parent ~= Players then
			return
		end
		local options = Instance.new("TeleportOptions")
		options:SetTeleportData({ AdminRebootReturn = true, Bounce = bounce })
		local ok, err = pcall(function()
			TeleportService:TeleportAsync(game.PlaceId, { p }, options)
		end)
		if not ok then
			warn("[AdminReboot] return teleport failed: " .. tostring(err))
			p:Kick(REJOIN_MSG)
		end
	end)
	task.delay(HOLD_SECONDS + 30, function()
		if p.Parent == Players then
			p:Kick(REJOIN_MSG)
		end
	end)
end

local function onPlayerAdded(p: Player)
	if isHoldingServer() then
		holdPlayer(p)
	elseif rebooting and teleportPhase then
		sendToHolding({ p }, bounceOf(p) + 1)
	end
	-- joined during the countdown: no farm is loaded (AdminRebootLock); goes with everyone at the end
end

function Ops.Start()
	if started then
		return
	end
	started = true
	remote()
	if isHoldingServer() then
		ReplicatedStorage:SetAttribute("AdminRebootHolding", true)
		ReplicatedStorage:SetAttribute("AdminRebootLock", true)
	end
	Players.PlayerAdded:Connect(onPlayerAdded)
	for _, p in Players:GetPlayers() do
		task.spawn(onPlayerAdded, p)
	end
	TeleportService.TeleportInitFailed:Connect(function(p: Player, result, msg)
		if (rebooting or isHoldingServer()) and p.Parent == Players then
			warn(("[AdminReboot] TeleportInitFailed %s: %s %s"):format(p.Name, tostring(result), tostring(msg)))
			p:Kick(REJOIN_MSG)
		end
	end)
	if isHoldingServer() then
		return
	end
	task.spawn(function()
		for attempt = 1, 3 do
			local ok, err = pcall(function()
				MessagingService:SubscribeAsync(TOPIC, function(message)
					local d = message.Data
					if type(d) ~= "table" or type(d.Text) ~= "string" or d.JobId == game.JobId then
						return
					end
					fireAll({
						Kind = "Broadcast",
						Text = string.sub(d.Text, 1, 800),
						By = tostring(d.By or "Admin"),
						Duration = BANNER_SECONDS,
						Scope = "All",
					})
				end)
			end)
			if ok then
				return
			end
			warn(("[AdminBroadcast] SubscribeAsync failed (%d/3): %s"):format(attempt, tostring(err)))
			task.wait(5 * attempt)
		end
	end)
end

return Ops
