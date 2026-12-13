--!strict
local MarketplaceService = game:GetService("MarketplaceService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local ItemRegistry = require(Shared.Config.ItemRegistry)
local PigEconomyConfig = require(Shared.Config.PigEconomyConfig) -- [StorageUpgrade 2026-12-13]
local EconomyService = require(script.Parent.EconomyService)
local PigDataStore = require(script.Parent.Parent.Data.PigDataStore)
local GiftConfig = require(Shared.Config.GiftConfig) -- [GiftSystem 2026-12-13]
local GiftService = require(script.Parent.GiftService) -- [GiftSystem 2026-12-13]
local RECEIPT_KEEP = 100 -- [GrowPotions 2026-12-13] จำ PurchaseId ล่าสุดไว้ใน Economy.Receipts กันให้ของซ้ำ

local RobuxShopService = {}
local started = false

function RobuxShopService.Start()
    if started then return end
    started = true

    local remotes = ReplicatedStorage:FindFirstChild("Remotes")
    if not remotes then
        remotes = Instance.new("Folder")
        remotes.Name = "Remotes"
        remotes.Parent = ReplicatedStorage
    end

    local doneEvent = remotes:FindFirstChild("RobuxPurchaseDone")
    if not doneEvent then
        doneEvent = Instance.new("RemoteEvent")
        doneEvent.Name = "RobuxPurchaseDone"
        doneEvent.Parent = remotes
    end

    local productToItem: { [number]: any } = {}
    for _, item in pairs(ItemRegistry) do
        if type(item) == "table" and type(item.DevProductId) == "number" and item.DevProductId > 0 then
            productToItem[item.DevProductId] = item
        end
    end

    -- [StorageUpgrade 2026-12-13] storage level products: ProductId -> storage tier (buys exactly the next level)
    local productToStorage: { [number]: any } = {}
    for _, tier in ipairs(PigEconomyConfig.StorageUpgrades) do
        if type(tier.DevProductId) == "number" and tier.DevProductId > 0 then
            productToStorage[tier.DevProductId] = tier
        end
    end

    local function rememberReceipt(economy: any, purchaseId: string)
        economy.Receipts[purchaseId] = os.time()
        local n, oldestId, oldestAt = 0, nil, math.huge
        for id, at in economy.Receipts do
            n += 1
            if type(at) ~= "number" or at < oldestAt then oldestId, oldestAt = id, (if type(at) == "number" then at else -1) end
        end
        if n > RECEIPT_KEEP and oldestId then economy.Receipts[oldestId] = nil end
    end

    local function processStorage(receiptInfo: any, tier: any)
        local player = Players:GetPlayerByUserId(receiptInfo.PlayerId)
        if not player or not EconomyService.Snapshot(player) then
            return Enum.ProductPurchaseDecision.NotProcessedYet
        end
        local economy = PigDataStore.Economy(player)
        if not economy then return Enum.ProductPurchaseDecision.NotProcessedYet end
        local purchaseId = tostring(receiptInfo.PurchaseId)
        if type(economy.Receipts) ~= "table" then economy.Receipts = {} end
        if economy.Receipts[purchaseId] then
            return Enum.ProductPurchaseDecision.PurchaseGranted
        end
        local tiers = PigEconomyConfig.StorageUpgrades
        local curLv = math.clamp(math.floor(tonumber(economy.StorageLevel) or 1), 1, #tiers)
        if tier.Level == curLv + 1 then
            economy.StorageLevel = tier.Level
            player:SetAttribute("StorageCapacity", tier.Capacity)
        else
            -- not the next level (bought twice / already upgraded): pay back the coin price of that level so Robux is never lost
            EconomyService.AddCoins(player, tonumber(tier.Cost) or 0)
            warn(("[RobuxShop] storage product Lv.%d bought at Lv.%d -> refunded %d coins"):format(tier.Level, curLv, tier.Cost or 0))
        end
        rememberReceipt(economy, purchaseId)
        return Enum.ProductPurchaseDecision.PurchaseGranted
    end

    MarketplaceService.ProcessReceipt = function(receiptInfo)
        -- [GiftSystem 2026-12-13] "Gift: ..." products -> GiftService (same receipt dedup via Economy.Receipts)
        local gift = GiftConfig.ByProductId[receiptInfo.ProductId]
        if gift then
            local ok, decision = pcall(GiftService.ProcessReceipt, receiptInfo, gift, rememberReceipt)
            if ok then return decision end
            warn("[RobuxShop] gift receipt error: " .. tostring(decision))
            return Enum.ProductPurchaseDecision.NotProcessedYet
        end
        local storageTier = productToStorage[receiptInfo.ProductId]
        if storageTier then
            return processStorage(receiptInfo, storageTier)
        end
        local item = productToItem[receiptInfo.ProductId]
        if not item then
            return Enum.ProductPurchaseDecision.NotProcessedYet
        end

        local player = Players:GetPlayerByUserId(receiptInfo.PlayerId)
        if not player or not EconomyService.Snapshot(player) then
            return Enum.ProductPurchaseDecision.NotProcessedYet
        end

        local economy = PigDataStore.Economy(player)
        local purchaseId = tostring(receiptInfo.PurchaseId)
        if type(economy.Receipts) ~= "table" then economy.Receipts = {} end
        if economy.Receipts[purchaseId] then
            return Enum.ProductPurchaseDecision.PurchaseGranted -- ให้ของไปแล้ว (Roblox ส่งใบเสร็จซ้ำ)
        end

        local grantId = if type(item.GrantItemId) == "string" and item.GrantItemId ~= "" then item.GrantItemId else item.Id
        local grantQty = if type(item.GrantQuantity) == "number" and item.GrantQuantity >= 1 then math.floor(item.GrantQuantity) else 1
        local granted = EconomyService.AddItem(player, grantId, grantQty)
        if not granted then
            return Enum.ProductPurchaseDecision.NotProcessedYet
        end
        economy.Receipts[purchaseId] = os.time()
        local n, oldestId, oldestAt = 0, nil, math.huge
        for id, at in economy.Receipts do
            n += 1
            if type(at) ~= "number" or at < oldestAt then oldestId, oldestAt = id, (if type(at) == "number" then at else -1) end
        end
        if n > RECEIPT_KEEP and oldestId then economy.Receipts[oldestId] = nil end

        (doneEvent :: RemoteEvent):FireClient(player, grantId, grantQty, item.Id)
        return Enum.ProductPurchaseDecision.PurchaseGranted
    end
end

return RobuxShopService
