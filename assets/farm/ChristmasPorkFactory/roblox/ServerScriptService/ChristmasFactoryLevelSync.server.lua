-- Mirrors each farm owner's FactoryLevel onto that farm's Christmas Pork Factory model.
-- Clients (ChristmasFactoryClient) read the "FactoryLevel" attribute to show the right level
-- and to play the upgrade animation when it goes up.
local Players = game:GetService("Players")
local CollectionService = game:GetService("CollectionService")

local TAG = "ChristmasPorkFactory"
local MAX_LEVEL = 5

local function farmOf(factory: Instance): Instance?
	local node = factory.Parent
	while node and node ~= workspace do
		if node:GetAttribute("FarmId") ~= nil then
			return node
		end
		node = node.Parent
	end
	return nil
end

local function levelFor(farm: Instance): number
	local userId = tonumber(farm:GetAttribute("OwnerUserId")) or 0
	local owner = userId > 0 and Players:GetPlayerByUserId(userId)
	if not owner then
		return 1
	end
	return math.clamp(math.floor(tonumber(owner:GetAttribute("FactoryLevel")) or 1), 1, MAX_LEVEL)
end

local function refresh(factory: Instance)
	local farm = farmOf(factory)
	if farm then
		factory:SetAttribute("FactoryLevel", levelFor(farm))
	end
end

local function refreshAll()
	for _, factory in CollectionService:GetTagged(TAG) do
		refresh(factory)
	end
end

local function watchFactory(factory: Instance)
	local farm = farmOf(factory)
	if not farm then
		return
	end
	farm:GetAttributeChangedSignal("OwnerUserId"):Connect(function()
		refresh(factory)
	end)
	refresh(factory)
end

for _, factory in CollectionService:GetTagged(TAG) do
	watchFactory(factory)
end
CollectionService:GetInstanceAddedSignal(TAG):Connect(watchFactory)

local function watchPlayer(player: Player)
	player:GetAttributeChangedSignal("FactoryLevel"):Connect(refreshAll)
	refreshAll()
end
for _, player in Players:GetPlayers() do
	watchPlayer(player)
end
Players.PlayerAdded:Connect(watchPlayer)
Players.PlayerRemoving:Connect(function()
	task.defer(refreshAll)
end)
