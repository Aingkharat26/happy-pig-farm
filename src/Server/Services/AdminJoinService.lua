--!strict
--[[
    ============================================================
    ADMIN JOIN SERVICE — แอดมินตามไปเซิร์ฟเวอร์ของผู้เล่น + ทำที่ว่างตอน 8/8
    Location: ServerScriptService.Services.AdminJoinService (ModuleScript)
    ============================================================
    - Start() เรียกจาก PlayerService.Start() (ทุกเซิร์ฟเวอร์ต้อง Subscribe หัวข้อ MakeRoom + ติดตาม AFK)
    - JoinPlayerServer(admin, target) เรียกจาก RewardsAndAdminService
      (Remotes.AdminPanelAction action "JoinPlayerServer") — ไม่มี RemoteEvent ใหม่
    - ติดตามความเคลื่อนไหวของผู้เล่น (ตำแหน่ง/MoveDirection + RemoteEvent ที่ยิงมา) -> attribute "LastActiveAt"
    - 8/8: TeleportInitFailed (GameFull) -> MessagingService "AdminMakeRoom_RaiseAPiggy"
      {targetJobId, adminUserId} -> เซิร์ฟเวอร์ปลายทางเตะผู้เล่นทั่วไปที่ AFK นานสุด 1 คน
      -> รอ 1.5 วิ แล้ว TeleportAsync อีกครั้ง (ครั้งเดียว)
]]

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local TeleportService = game:GetService("TeleportService")
local MessagingService = game:GetService("MessagingService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local AdminConfig = require(game:GetService("ServerStorage").Modules.AdminConfig)

export type JoinResult = {
	Status: string, -- "Teleporting" | "SameServer" | "Offline" | "NotFound" | "Invalid" | "RateLimited" | "Studio" | "Failed" | "Denied"
	Message: string,
	TargetUserId: number?,
	PlaceId: number?,
	JobId: string?,
}

type PendingJoin = { PlaceId: number, JobId: string, TargetUserId: number, Retried: boolean }

local TOPIC = "AdminMakeRoom_RaiseAPiggy"
local RATE_LIMIT_SECONDS = 10
local RETRY_DELAY = 1.5
local ACTIVITY_POLL = 2
local MOVE_EPSILON = 0.5
local MAKE_ROOM_KICK_MESSAGE = "A staff member needed this slot. Please rejoin — sorry!"

local AdminJoinService = {}
local started = false

local lastRequestAt: { [number]: number } = {}
local pending: { [Player]: PendingJoin } = {}
local lastActiveAt: { [Player]: number } = {}
local lastPosition: { [Player]: Vector3 } = {}

local function result(status: string, message: string, extra: { TargetUserId: number?, PlaceId: number?, JobId: string? }?): JoinResult
	return {
		Status = status,
		Message = message,
		TargetUserId = extra and extra.TargetUserId,
		PlaceId = extra and extra.PlaceId,
		JobId = extra and extra.JobId,
	}
end

-- ===== Activity / AFK tracking =====
local function markActive(player: Player)
	local now = os.time()
	if lastActiveAt[player] ~= now then
		lastActiveAt[player] = now
		if player.Parent == Players then
			player:SetAttribute("LastActiveAt", now)
		end
	end
end

local function pollActivity()
	for _, player in Players:GetPlayers() do
		local character = player.Character
		local root = character and character:FindFirstChild("HumanoidRootPart")
		local humanoid = character and character:FindFirstChildOfClass("Humanoid")
		if root and root:IsA("BasePart") then
			local pos = root.Position
			local prev = lastPosition[player]
			lastPosition[player] = pos
			local moved = prev ~= nil and (pos - prev).Magnitude > MOVE_EPSILON
			local walking = humanoid ~= nil and humanoid.MoveDirection.Magnitude > 0.05
			if moved or walking then
				markActive(player)
			end
		end
	end
end

local hookedRemotes: { [RemoteEvent]: boolean } = {}
local function hookRemote(inst: Instance)
	if inst:IsA("RemoteEvent") and not hookedRemotes[inst] then
		hookedRemotes[inst] = true
		inst.OnServerEvent:Connect(function(player: Player)
			markActive(player)
		end)
	end
end

function AdminJoinService.GetLastActiveAt(player: Player): number
	return lastActiveAt[player] or 0
end

-- Longest-AFK non-admin in this server (nil if none).
function AdminJoinService.PickAfkNonAdmin(): Player?
	local best: Player? = nil
	local bestAt = math.huge
	for _, p in Players:GetPlayers() do
		if p:GetAttribute("IsAdmin") ~= true and p:GetAttribute("SlotRejected") ~= true then
			local at = lastActiveAt[p] or 0
			if at < bestAt then
				bestAt = at
				best = p
			end
		end
	end
	return best
end

local function onMakeRoom(message: any)
	local data = if type(message) == "table" then message.Data else nil
	if type(data) ~= "table" or data.targetJobId ~= game.JobId then
		return
	end
	if #Players:GetPlayers() < AdminConfig.MAX_SERVER_SLOTS then
		return -- already has a free slot, nobody needs to leave
	end
	local victim = AdminJoinService.PickAfkNonAdmin()
	if victim then
		warn(("[AdminJoin] Making room for admin %s: kicking %s (LastActiveAt=%d)"):format(
			tostring(data.adminUserId), victim.Name, lastActiveAt[victim] or 0))
		victim:Kick(MAKE_ROOM_KICK_MESSAGE)
	end
end

-- ===== Teleport =====
local function teleportTo(admin: Player, placeId: number, jobId: string): (boolean, string?)
	local options = Instance.new("TeleportOptions")
	options.ServerInstanceId = jobId
	local ok, err = pcall(function()
		TeleportService:TeleportAsync(placeId, { admin }, options)
	end)
	return ok, if ok then nil else tostring(err)
end

local function onTeleportInitFailed(player: Player, teleportResult: Enum.TeleportResult, errorMessage: string)
	local job = pending[player]
	if not job then
		return
	end
	if teleportResult ~= Enum.TeleportResult.GameFull or job.Retried then
		pending[player] = nil
		warn(("[AdminJoin] Teleport failed for %s: %s %s"):format(player.Name, teleportResult.Name, errorMessage))
		return
	end
	job.Retried = true
	local ok, err = pcall(function()
		MessagingService:PublishAsync(TOPIC, { targetJobId = job.JobId, adminUserId = player.UserId })
	end)
	if not ok then
		pending[player] = nil
		warn("[AdminJoin] MakeRoom publish failed: " .. tostring(err))
		return
	end
	task.delay(RETRY_DELAY, function()
		if player.Parent ~= Players or pending[player] ~= job then
			return
		end
		local okTp, tpErr = teleportTo(player, job.PlaceId, job.JobId)
		if not okTp then
			pending[player] = nil
			warn("[AdminJoin] Retry teleport failed: " .. tostring(tpErr))
		end
	end)
end

local function resolveUserId(target: any): number?
	if type(target) == "number" then
		return if target > 0 then math.floor(target) else nil
	end
	if type(target) ~= "string" then
		return nil
	end
	local text = string.match(target, "^%s*@?(.-)%s*$") or ""
	if text == "" then
		return nil
	end
	local asNumber = tonumber(text)
	if asNumber and asNumber > 0 then
		return math.floor(asNumber)
	end
	if #text < 3 or #text > 20 or string.find(text, "[^%w_]") then
		return nil
	end
	local ok, userId = pcall(function()
		return Players:GetUserIdFromNameAsync(text)
	end)
	if ok and type(userId) == "number" then
		return userId
	end
	return nil
end

-- adminPlayer: ผู้เรียก (เช็ค IsAdmin ซ้ำที่นี่เสมอ), target: ชื่อผู้ใช้ (Username) หรือ UserId
function AdminJoinService.JoinPlayerServer(adminPlayer: Player, target: any): (boolean, JoinResult)
	if not AdminConfig.IsAdmin(adminPlayer) then
		return false, result("Denied", "Admins only.")
	end
	local now = os.clock()
	local last = lastRequestAt[adminPlayer.UserId]
	if last and now - last < RATE_LIMIT_SECONDS then
		return false, result("RateLimited", ("Please wait %d s before trying again."):format(math.ceil(RATE_LIMIT_SECONDS - (now - last))))
	end
	lastRequestAt[adminPlayer.UserId] = now

	local userId = resolveUserId(target)
	if not userId then
		return false, result(if type(target) == "string" and target ~= "" then "NotFound" else "Invalid", "Player not found. Enter a Username or UserId.")
	end
	if userId == adminPlayer.UserId then
		return false, result("Invalid", "That is you.", { TargetUserId = userId })
	end
	if Players:GetPlayerByUserId(userId) then
		return false, result("SameServer", "That player is already in this server.", { TargetUserId = userId })
	end

	local ok, isCurrent, err, placeId, jobId = pcall(function()
		return TeleportService:GetPlayerPlaceInstanceAsync(userId)
	end)
	if not ok then
		return false, result("Failed", "Could not look up that player: " .. tostring(isCurrent), { TargetUserId = userId })
	end
	if isCurrent then
		return false, result("SameServer", "That player is already in this server.", { TargetUserId = userId })
	end
	if type(placeId) ~= "number" or placeId == 0 or type(jobId) ~= "string" or jobId == "" then
		local why = if type(err) == "string" and err ~= "" then (" (" .. err .. ")") else ""
		return false, result("Offline", "That player is offline or not in a joinable game" .. why .. ".", { TargetUserId = userId })
	end
	local extra = { TargetUserId = userId, PlaceId = placeId, JobId = jobId }
	if RunService:IsStudio() then
		return false, result("Studio", "Found the player's server, but teleport does not work in Studio.", extra)
	end

	local job: PendingJoin = { PlaceId = placeId, JobId = jobId, TargetUserId = userId, Retried = false }
	pending[adminPlayer] = job
	local okTp, tpErr = teleportTo(adminPlayer, placeId, jobId)
	if not okTp then
		pending[adminPlayer] = nil
		return false, result("Failed", "Teleport failed: " .. tostring(tpErr), extra)
	end
	return true, result("Teleporting", "Teleporting to the player's server...", extra)
end

function AdminJoinService.Start()
	if started then
		return
	end
	started = true

	Players.PlayerAdded:Connect(markActive)
	for _, p in Players:GetPlayers() do
		markActive(p)
	end
	Players.PlayerRemoving:Connect(function(p: Player)
		lastActiveAt[p] = nil
		lastPosition[p] = nil
		pending[p] = nil
	end)

	local remotes = ReplicatedStorage:FindFirstChild("Remotes")
	if remotes then
		for _, d in remotes:GetDescendants() do
			hookRemote(d)
		end
		remotes.DescendantAdded:Connect(hookRemote)
	end

	task.spawn(function()
		while true do
			task.wait(ACTIVITY_POLL)
			pollActivity()
		end
	end)

	TeleportService.TeleportInitFailed:Connect(onTeleportInitFailed)

	task.spawn(function()
		local ok, err = pcall(function()
			return MessagingService:SubscribeAsync(TOPIC, onMakeRoom)
		end)
		if not ok then
			warn("[AdminJoin] SubscribeAsync failed: " .. tostring(err))
		end
	end)
end

return AdminJoinService
