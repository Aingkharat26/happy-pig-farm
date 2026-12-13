--!strict
--[[
    [GiftSystem 2026-12-13] ROBUX GIFTING
    - Buyer picks a gift (GiftConfig) + a recipient (player in this server or any Roblox username)
    - Remotes.GiftRequest (RemoteFunction):
        "Lookup", text            -> ok, {UserId, Name, DisplayName, InServer}
        "Request", giftKey, userId -> validates, saves Economy.PendingGift (in the BUYER's save), prompts the gift product
        "Cancel"                   -> clears the pending gift
    - RobuxShopService.ProcessReceipt (the only handler) calls GiftService.ProcessReceipt for gift products.
    - Delivery: recipient online here -> MailService directly; otherwise -> DataStore GiftInbox (UpdateAsync append)
      + MessagingService ping; the recipient's server moves inbox entries into MailService mail on join / on ping.
      Inbox entries are only marked Delivered (pruned after InboxKeepDays); Economy.GiftRefs dedups, so a crash
      before the recipient's profile saves just re-delivers on the next join.
    - Missing/expired pending gift, recipient already owns the pass, or inbox full -> gift goes to the BUYER's mailbox
      (Robux is never lost).
    - Never writes into another player's session-locked profile.
]]

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local MarketplaceService = game:GetService("MarketplaceService")
local DataStoreService = game:GetService("DataStoreService")
local MessagingService = game:GetService("MessagingService")
local UserService = game:GetService("UserService")
local RunService = game:GetService("RunService")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local GiftConfig = require(Shared.Config.GiftConfig)
local PigDataStore = require(script.Parent.Parent.Data.PigDataStore)
local MailService = require(script.Parent.MailService)

local GiftService = {}
local started = false
local notifyRemote: RemoteEvent? = nil
local requestRate: { [number]: number } = {}
local lookupRate: { [number]: number } = {}
local draining: { [number]: boolean } = {}

local isStudio = RunService:IsStudio()
local inboxStore: DataStore? = nil
local function getInbox(): DataStore?
	if inboxStore then return inboxStore end
	local ok, store = pcall(function()
		return DataStoreService:GetDataStore(if isStudio then GiftConfig.InboxStoreNameStudio else GiftConfig.InboxStoreName)
	end)
	if ok then inboxStore = store end
	return inboxStore
end

local function inboxKey(userId: number): string
	return "u_" .. tostring(userId)
end

local function getOrCreateRemote(name: string, className: string): Instance
	local remotes = ReplicatedStorage:FindFirstChild("Remotes")
	if not remotes then
		remotes = Instance.new("Folder")
		remotes.Name = "Remotes"
		remotes.Parent = ReplicatedStorage
	end
	local existing = remotes:FindFirstChild(name)
	if existing then return existing end
	local r = Instance.new(className)
	r.Name = name
	r.Parent = remotes
	return r
end

local function validUserId(v: any): boolean
	return type(v) == "number" and v == v and v % 1 == 0 and v > 0 and v < 1e15
end

local function lookupUser(userId: number): (boolean, string?, string?)
	local online = Players:GetPlayerByUserId(userId)
	if online then return true, online.Name, online.DisplayName end
	local okName, name = pcall(function() return Players:GetNameFromUserIdAsync(userId) end)
	if not okName or type(name) ~= "string" or name == "" then return false, nil, nil end
	local display = name
	local okInfo, infos = pcall(function() return UserService:GetUserInfosByUserIdsAsync({ userId }) end)
	if okInfo and type(infos) == "table" and type(infos[1]) == "table" and type(infos[1].DisplayName) == "string" then
		display = infos[1].DisplayName
	end
	return true, name, display
end

-- does userId already have this pass (real game pass, or gifted flag when they are in this server)?
local function ownsPass(userId: number, gift: GiftConfig.GiftSpec): boolean
	local online = Players:GetPlayerByUserId(userId)
	if online and gift.PassKey then
		if online:GetAttribute("Pass_" .. gift.PassKey) == true then return true end
		local econ = PigDataStore.Economy(online)
		if econ and type(econ.GiftedPasses) == "table" and econ.GiftedPasses[gift.PassKey] == true then return true end
	end
	if gift.GamePassId and gift.GamePassId > 0 then
		local ok, owns = pcall(function() return MarketplaceService:UserOwnsGamePassAsync(userId, gift.GamePassId :: number) end)
		if ok and owns then return true end
	end
	return false
end

local function rememberRef(econ: any, ref: string)
	if type(econ.GiftRefs) ~= "table" then econ.GiftRefs = {} end
	econ.GiftRefs[ref] = os.time()
	-- prune refs well past the inbox keep window
	local cutoff = os.time() - (GiftConfig.InboxKeepDays + 7) * 86400
	for id, at in pairs(econ.GiftRefs) do
		if type(at) ~= "number" or at < cutoff then econ.GiftRefs[id] = nil end
	end
end

-- move GiftInbox entries for this player into their mailbox (safe to call repeatedly)
function GiftService.DrainInbox(player: Player)
	local uid = player.UserId
	if draining[uid] then return end
	draining[uid] = true
	local okRun, err = pcall(function()
		local econ = nil
		for _ = 1, 60 do
			if player.Parent ~= Players then return end
			econ = PigDataStore.Economy(player)
			if econ then break end
			task.wait(1)
		end
		if not econ then return end
		local store = getInbox()
		if not store then return end
		local ok, data = pcall(function() return (store :: DataStore):GetAsync(inboxKey(uid)) end)
		if not ok or type(data) ~= "table" or type(data.Entries) ~= "table" then return end
		if player.Parent ~= Players or PigDataStore.Economy(player) ~= econ then return end
		if type(econ.GiftRefs) ~= "table" then econ.GiftRefs = {} end
		local delivered: { [string]: boolean } = {}
		local newCount = 0
		for _, entry in ipairs(data.Entries) do
			if type(entry) == "table" and type(entry.Id) == "string" then
				if not econ.GiftRefs[entry.Id] then
					local gift = GiftConfig.Gifts[entry.GiftKey]
					if gift then
						MailService.SendGiftMail(player, gift, entry)
						newCount += 1
					end
					rememberRef(econ, entry.Id)
				end
				if not entry.Delivered then delivered[entry.Id] = true end
			end
		end
		if newCount > 0 then
			print(("[GiftService] delivered %d inbox gift(s) to %s"):format(newCount, player.Name))
		end
		-- mark delivered + prune old delivered entries (never removes undelivered ones)
		local cutoff = os.time() - GiftConfig.InboxKeepDays * 86400
		pcall(function()
			(store :: DataStore):UpdateAsync(inboxKey(uid), function(old)
				if type(old) ~= "table" or type(old.Entries) ~= "table" then return nil end
				local keep = {}
				for _, e in ipairs(old.Entries) do
					if type(e) == "table" then
						if delivered[e.Id] and not e.Delivered then e.Delivered = os.time() end
						if not (type(e.Delivered) == "number" and e.Delivered < cutoff) then
							table.insert(keep, e)
						end
					end
				end
				old.Entries = keep
				return old
			end)
		end)
	end)
	draining[uid] = nil
	if not okRun then warn("[GiftService] DrainInbox failed: " .. tostring(err)) end
end

-- append a gift to the recipient's GiftInbox. returns "ok" | "full" | "error"
local function inboxAppend(targetUserId: number, entry: { [string]: any }): string
	local store = getInbox()
	if not store then return "error" end
	local result = "error"
	local ok = pcall(function()
		(store :: DataStore):UpdateAsync(inboxKey(targetUserId), function(old)
			local data = if type(old) == "table" and type(old.Entries) == "table" then old else { Entries = {} }
			for _, e in ipairs(data.Entries) do
				if type(e) == "table" and e.Id == entry.Id then
					result = "ok"
					return nil -- already there (retry of the same receipt)
				end
			end
			local pendingCount = 0
			for _, e in ipairs(data.Entries) do
				if type(e) == "table" and not e.Delivered then pendingCount += 1 end
			end
			if pendingCount >= GiftConfig.InboxMaxEntries then
				result = "full"
				return nil
			end
			-- drop delivered entries first if the list is long
			while #data.Entries >= GiftConfig.InboxMaxEntries do
				local removed = false
				for i, e in ipairs(data.Entries) do
					if type(e) ~= "table" or e.Delivered then
						table.remove(data.Entries, i)
						removed = true
						break
					end
				end
				if not removed then break end
			end
			table.insert(data.Entries, entry)
			result = "ok"
			return data
		end)
	end)
	if not ok then return "error" end
	return result
end

local function fireNotify(player: Player, payload: { [string]: any })
	if notifyRemote and player.Parent == Players then
		(notifyRemote :: RemoteEvent):FireClient(player, payload)
	end
end

-- called by RobuxShopService.ProcessReceipt (the only ProcessReceipt) for gift products
function GiftService.ProcessReceipt(receiptInfo: any, gift: GiftConfig.GiftSpec, remember: (any, string) -> ()): Enum.ProductPurchaseDecision
	local buyer = Players:GetPlayerByUserId(receiptInfo.PlayerId)
	if not buyer then return Enum.ProductPurchaseDecision.NotProcessedYet end
	local econ = PigDataStore.Economy(buyer)
	if not econ then return Enum.ProductPurchaseDecision.NotProcessedYet end
	if type(econ.Receipts) ~= "table" then econ.Receipts = {} end
	local purchaseId = tostring(receiptInfo.PurchaseId)
	if econ.Receipts[purchaseId] then
		return Enum.ProductPurchaseDecision.PurchaseGranted -- already delivered (Roblox re-sent the receipt)
	end

	local pending = econ.PendingGift
	local targetId: number? = nil
	local targetName: string? = nil
	local returnReason: string? = nil
	local pendingMatches = type(pending) == "table" and pending.GiftKey == gift.Key
	if pendingMatches and validUserId(pending.TargetUserId) and pending.TargetUserId ~= buyer.UserId
		and type(pending.At) == "number" and os.time() - pending.At <= GiftConfig.PendingSeconds then
		targetId = pending.TargetUserId
		targetName = if type(pending.TargetName) == "string" then pending.TargetName else tostring(pending.TargetUserId)
	else
		returnReason = "NoPending"
	end
	if targetId and gift.Kind == "Pass" and ownsPass(targetId, gift) then
		returnReason = "AlreadyOwned"
	end

	local entry = {
		Id = purchaseId,
		GiftKey = gift.Key,
		FromUserId = buyer.UserId,
		FromName = buyer.DisplayName,
		ToName = targetName,
		At = os.time(),
	}

	local status = "Sent"
	if not returnReason and targetId then
		local recipient = Players:GetPlayerByUserId(targetId)
		local recipientEcon = recipient and PigDataStore.Economy(recipient)
		if recipient and recipientEcon then
			MailService.SendGiftMail(recipient, gift, entry)
			rememberRef(recipientEcon, purchaseId)
		else
			local res = inboxAppend(targetId, entry)
			if res == "error" then
				return Enum.ProductPurchaseDecision.NotProcessedYet -- Roblox retries later; nothing delivered yet
			elseif res == "full" then
				returnReason = "InboxFull"
			else
				status = "Queued"
				task.spawn(function()
					pcall(function()
						MessagingService:PublishAsync(GiftConfig.MessagingTopic, { UserId = targetId })
					end)
				end)
			end
		end
	end

	if returnReason then
		status = "Returned"
		entry.Returned = returnReason
		MailService.SendGiftMail(buyer, gift, entry)
	end

	if pendingMatches then econ.PendingGift = nil end
	remember(econ, purchaseId)
	fireNotify(buyer, { Status = status, GiftKey = gift.Key, TargetName = targetName, Reason = returnReason })
	print(("[GiftService] receipt %s %s: %s -> %s (%s)"):format(purchaseId, gift.Key, buyer.Name, tostring(targetName or targetId or "self"), status .. (if returnReason then "/" .. returnReason else "")))
	return Enum.ProductPurchaseDecision.PurchaseGranted
end

local function handleRequest(player: Player, action: any, a: any, b: any): (boolean, any)
	if action == "Lookup" then
		local now = os.clock()
		if now - (lookupRate[player.UserId] or -math.huge) < GiftConfig.LookupCooldown then return false, "Wait" end
		lookupRate[player.UserId] = now
		if type(a) ~= "string" then return false, "Invalid" end
		local text = a:gsub("^%s+", ""):gsub("%s+$", ""):gsub("^@", "")
		if #text < 3 or #text > 20 then return false, "NotFound" end
		local userId: number? = nil
		if text:match("^%d+$") then
			userId = tonumber(text)
		elseif text:match("^[%w_]+$") then
			local okId, id = pcall(function() return Players:GetUserIdFromNameAsync(text) end)
			if okId and type(id) == "number" then userId = id end
		end
		if not userId or not validUserId(userId) then return false, "NotFound" end
		local okUser, name, display = lookupUser(userId)
		if not okUser then return false, "NotFound" end
		return true, { UserId = userId, Name = name, DisplayName = display, InServer = Players:GetPlayerByUserId(userId) ~= nil, IsSelf = userId == player.UserId }

	elseif action == "Request" then
		local now = os.clock()
		if now - (requestRate[player.UserId] or -math.huge) < GiftConfig.RequestCooldown then return false, "Wait" end
		requestRate[player.UserId] = now
		local gift = if type(a) == "string" then GiftConfig.Gifts[a] else nil
		if not gift or gift.ProductId <= 0 then return false, "Invalid" end
		if not validUserId(b) then return false, "Invalid" end
		local targetId = b :: number
		if targetId == player.UserId then return false, "GiftSelf" end
		local econ = PigDataStore.Economy(player)
		if not econ then return false, "Unavailable" end
		local okUser, name, display = lookupUser(targetId)
		if not okUser then return false, "NotFound" end
		if gift.Kind == "Pass" and ownsPass(targetId, gift) then return false, "GiftAlreadyOwned" end
		if player.Parent ~= Players then return false, "Unavailable" end
		econ.PendingGift = {
			GiftKey = gift.Key,
			TargetUserId = targetId,
			TargetName = display or name,
			At = os.time(),
		}
		local okPrompt = pcall(function()
			MarketplaceService:PromptProductPurchase(player, gift.ProductId)
		end)
		if not okPrompt then
			econ.PendingGift = nil
			return false, "Unavailable"
		end
		return true, { TargetName = display or name, GiftKey = gift.Key }

	elseif action == "Cancel" then
		local econ = PigDataStore.Economy(player)
		if econ then econ.PendingGift = nil end
		return true, nil
	end
	return false, "Invalid"
end

function GiftService.Start()
	if started then return end
	started = true

	local requestRemote = getOrCreateRemote("GiftRequest", "RemoteFunction") :: RemoteFunction
	notifyRemote = getOrCreateRemote("GiftNotify", "RemoteEvent") :: RemoteEvent

	requestRemote.OnServerInvoke = function(player: Player, action: any, a: any, b: any)
		local ok, r1, r2 = pcall(handleRequest, player, action, a, b)
		if not ok then
			warn("[GiftService] GiftRequest error: " .. tostring(r1))
			return false, "Unavailable"
		end
		return r1, r2
	end

	-- prompt closed without buying: forget the pending gift for that product
	MarketplaceService.PromptProductPurchaseFinished:Connect(function(userId: number, productId: number, isPurchased: boolean)
		if isPurchased then return end
		local gift = GiftConfig.ByProductId[productId]
		if not gift then return end
		local p = Players:GetPlayerByUserId(userId)
		local econ = p and PigDataStore.Economy(p)
		if econ and type(econ.PendingGift) == "table" and econ.PendingGift.GiftKey == gift.Key then
			econ.PendingGift = nil
		end
	end)

	Players.PlayerAdded:Connect(function(p)
		task.delay(3, GiftService.DrainInbox, p)
	end)
	for _, p in ipairs(Players:GetPlayers()) do
		task.delay(3, GiftService.DrainInbox, p)
	end
	Players.PlayerRemoving:Connect(function(p)
		requestRate[p.UserId] = nil
		lookupRate[p.UserId] = nil
	end)

	task.spawn(function()
		local ok, err = pcall(function()
			MessagingService:SubscribeAsync(GiftConfig.MessagingTopic, function(message)
				local data = message and message.Data
				local uid = type(data) == "table" and data.UserId
				if validUserId(uid) then
					local p = Players:GetPlayerByUserId(uid)
					if p then task.spawn(GiftService.DrainInbox, p) end
				end
			end)
		end)
		if not ok then warn("[GiftService] MessagingService subscribe failed: " .. tostring(err)) end
	end)
end

return GiftService
