--!strict
--[[
    ============================================================
    ADMIN CONFIG — single source of truth for "who is admin" + server slots
    Location: ServerStorage.Modules.AdminConfig  (server-only ModuleScript)
    ============================================================
    ใช้ร่วมกันโดย:
      - ServerScriptService.Services.AdminCommandService   (คำสั่งแชท /admin, !givecoins ...)
      - ServerScriptService.Services.RewardsAndAdminService (Remotes.AdminPanelAction, IsGameAdmin)
      - ServerScriptService.Services.PlayerService          (6 ผู้เล่น + 2 ช่องแอดมิน, ServerSlots status)
      - ServerScriptService.Services.AdminJoinService       (JoinPlayerServer + 8/8 make-room)

    เพิ่มแอดมิน: ใส่ UserId ใน ADMIN_USER_IDS ด้านล่าง (ที่เดียว ไม่ต้องแก้สคริปต์อื่น)
    ใช้กลุ่ม Roblox: ตั้ง GROUP_ID (0 = ปิด) และ MIN_STAFF_RANK

    IsAdmin(player) = true เมื่อ:
      1) รันใน Roblox Studio (พฤติกรรมเดิม: ทุกคนที่ทดสอบใน Studio เป็นแอดมิน)
      2) เป็นเจ้าของเกม (CreatorType User -> UserId == CreatorId,
         CreatorType Group -> rank 255 ในกลุ่มเจ้าของเกม)
      3) อยู่ใน ADMIN_USER_IDS
      4) GROUP_ID > 0 และ rank ในกลุ่มนั้น >= MIN_STAFF_RANK
    ผลการเช็คกลุ่มถูก cache ต่อผู้เล่น (ล้างตอนออกจากเกม)
]]

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local AdminConfig = {}

-- ===== Server slots =====
AdminConfig.NORMAL_PLAYER_CAP = 6 -- ผู้เล่นทั่วไปสูงสุด (= จำนวน FarmPlots)
AdminConfig.MAX_SERVER_SLOTS = 8 -- ต้องตรงกับ Creator Dashboard > Places > Max Players

-- ===== Admin whitelist (UserId) =====
AdminConfig.ADMIN_USER_IDS = {
	[1224025393] = true, -- DarkReconCH
	[124810140] = true, -- ColarBear
} :: { [number]: boolean }

-- ===== Optional Roblox group staff =====
AdminConfig.GROUP_ID = 0 -- 0 = ปิด
AdminConfig.MIN_STAFF_RANK = 250

local OWNER_GROUP_RANK = 255

local rankCache: { [number]: { [number]: number } } = {} -- [userId][groupId] = rank

local function getRank(player: Player, groupId: number): number
	local byGroup = rankCache[player.UserId]
	if not byGroup then
		byGroup = {}
		rankCache[player.UserId] = byGroup
	end
	local cached = byGroup[groupId]
	if cached ~= nil then
		return cached
	end
	local ok, rank = pcall(function()
		return player:GetRankInGroup(groupId)
	end)
	local value = if ok and type(rank) == "number" then rank else 0
	if ok then
		byGroup[groupId] = value -- cache only successful lookups
	end
	return value
end

-- Admin by UserId only (no yields): Studio, user-owned creator, whitelist.
function AdminConfig.IsAdminUserId(userId: number): boolean
	if RunService:IsStudio() then
		return true
	end
	if game.CreatorType == Enum.CreatorType.User and userId == game.CreatorId then
		return true
	end
	return AdminConfig.ADMIN_USER_IDS[userId] == true
end

-- Full check (may yield once per player for group rank; cached afterwards).
function AdminConfig.IsAdmin(player: Player): boolean
	if AdminConfig.IsAdminUserId(player.UserId) then
		return true
	end
	if game.CreatorType == Enum.CreatorType.Group and game.CreatorId > 0 then
		if getRank(player, game.CreatorId) >= OWNER_GROUP_RANK then
			return true
		end
	end
	local groupId = AdminConfig.GROUP_ID
	if groupId > 0 and getRank(player, groupId) >= AdminConfig.MIN_STAFF_RANK then
		return true
	end
	return false
end

-- Sets player:GetAttribute("IsAdmin") for client/UI checks. Returns the result.
function AdminConfig.Apply(player: Player): boolean
	local isAdmin = AdminConfig.IsAdmin(player)
	if player.Parent == Players then
		player:SetAttribute("IsAdmin", isAdmin)
	end
	return isAdmin
end

Players.PlayerRemoving:Connect(function(player: Player)
	rankCache[player.UserId] = nil
end)

return AdminConfig
