--!strict
--[[ [NewSystems 2026-12-13] NPC ORDER BOARD   (Studio path: ServerScriptService.Services.NPCOrderService)
  - 3 order slots per player. Orders want a Common/Uncommon pig (specific breed or "any Common/Uncommon")
    at a minimum weight of 35-50 kg. Payout is ITEMS only (value budget = PigPrices x 3.0 x (kg/30)^1.5).
  - Delivered pig: adult, not in storage / expedition / breeding, owned >= 10 minutes, weight >= required.
    It is removed the same way the factory removes pigs (PigService.RemoveOwnedPig + fallback).
  - Completed slot refreshes after 20 minutes; free "refresh all" every 20 minutes; 15 completed orders per day.
  - Saved in PigDataStore Economy.NPCOrders = { Slots = {..}, RefreshAllAt, Day, Done }.
  - Remote: ReplicatedStorage.Remotes.NPCOrderAction (RemoteFunction) "Get" | "Deliver"(slot, pigId) | "RefreshAll"
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local CollectionService = game:GetService("CollectionService")
local HttpService = game:GetService("HttpService")
local Shared = ReplicatedStorage:WaitForChild("Shared")
local Cfg = require(Shared.Config.NewSystemsConfig).Orders
local BreedRegistry = require(Shared.Config.PigBreedRegistry)
local ItemRegistry = require(Shared.Config.ItemRegistry)
local EconomyConfig = require(Shared.Config.PigEconomyConfig)
local PigConfig = require(Shared.Config.PigConfig)
local PigDataStore = require(script.Parent.Parent.Data.PigDataStore)
local EconomyService = require(script.Parent.EconomyService)

local Service = {}
local started = false
local rng = Random.new()
local rate: { [Player]: number } = {}

local function itemPrice(id: string): number
    local it = ItemRegistry[id]
    return if it and type(it.Price) == "number" and it.Price > 0 then it.Price else math.huge
end

local function rarityOf(breedId: string?): string
    local b = breedId and BreedRegistry.ById[breedId]
    return (b and b.Rarity) or "Common"
end

local function minPriceForRarity(rarity: string): number
    local best = math.huge
    for _, id in ipairs(Cfg.BreedPool) do
        if rarityOf(id) == rarity then
            best = math.min(best, EconomyConfig.PigPrices[id] or math.huge)
        end
    end
    return if best == math.huge then 200 else best
end

-- value budget -> up to 3 item types, total coin-shop value <= budget
function Service.BuildRewards(budget: number): ({ [string]: number }, number)
    local candidates = {}
    for _, e in ipairs(Cfg.ItemPool) do
        if itemPrice(e.Id) <= budget then table.insert(candidates, e) end
    end
    local chosen = {}
    for _ = 1, Cfg.MaxItemTypes do
        local totalW = 0
        for _, e in ipairs(candidates) do
            if not table.find(chosen, e) then totalW += e.W end
        end
        if totalW <= 0 then break end
        local roll = rng:NextNumber() * totalW
        for _, e in ipairs(candidates) do
            if not table.find(chosen, e) then
                roll -= e.W
                if roll <= 0 then table.insert(chosen, e) break end
            end
        end
    end
    local items: { [string]: number } = {}
    local remaining = budget
    if #chosen == 0 then
        items.I004 = 1
        return items, itemPrice("I004")
    end
    table.sort(chosen, function(a, b) return itemPrice(a.Id) > itemPrice(b.Id) end)
    for _, e in ipairs(chosen) do
        local p = itemPrice(e.Id)
        if p <= remaining then
            items[e.Id] = 1
            remaining -= p
        end
    end
    while true do
        local fits = {}
        for _, e in ipairs(chosen) do
            if itemPrice(e.Id) <= remaining then table.insert(fits, e) end
        end
        if #fits == 0 then break end
        local e = fits[rng:NextInteger(1, #fits)]
        items[e.Id] = (items[e.Id] or 0) + 1
        remaining -= itemPrice(e.Id)
    end
    return items, budget - remaining
end

function Service.MakeOrder(player: Player?)
    local owned = {}
    local records = if player then PigDataStore.List(player) else nil
    for _, pig in records or {} do
        if pig.BreedId and table.find(Cfg.BreedPool, pig.BreedId) then
            table.insert(owned, pig.BreedId)
        end
    end
    local steps = math.floor((Cfg.MaxKg - Cfg.MinKg) / Cfg.KgStep)
    local kg = Cfg.MinKg + Cfg.KgStep * rng:NextInteger(0, steps)
    local order: { [string]: any } = {
        Id = HttpService:GenerateGUID(false),
        Kg = kg,
        Customer = rng:NextInteger(1, #Cfg.Customers),
    }
    local base
    if rng:NextNumber() < Cfg.AnyRarityChance then
        order.Rarity = if rng:NextNumber() < 0.6 then "Common" else "Uncommon"
        base = minPriceForRarity(order.Rarity)
    else
        local breedId = if #owned > 0 and rng:NextNumber() < 0.6 then owned[rng:NextInteger(1, #owned)] else Cfg.BreedPool[rng:NextInteger(1, #Cfg.BreedPool)]
        order.BreedId = breedId
        order.Rarity = rarityOf(breedId)
        base = EconomyConfig.PigPrices[breedId] or 200
    end
    order.Budget = math.floor(base * Cfg.ValueMult * (kg / 30) ^ 1.5)
    order.Items, order.Value = Service.BuildRewards(order.Budget)
    return order
end

local function getState(player: Player)
    local econ = PigDataStore.Economy(player)
    if not econ then return nil end
    local st = econ.NPCOrders
    if type(st) ~= "table" then
        st = {}
        econ.NPCOrders = st
    end
    if type(st.Slots) ~= "table" then st.Slots = {} end
    local today = PigDataStore.DayKey()
    if st.Day ~= today then
        st.Day = today
        st.Done = 0
    end
    st.Done = tonumber(st.Done) or 0
    st.RefreshAllAt = tonumber(st.RefreshAllAt) or 0
    local now = PigDataStore.Now()
    for i = 1, Cfg.Slots do
        local slot = st.Slots[i]
        if type(slot) ~= "table" or (slot.ReadyAt and now >= slot.ReadyAt) or (not slot.ReadyAt and type(slot.Kg) ~= "number") then
            st.Slots[i] = Service.MakeOrder(player)
        end
    end
    return st
end
Service.GetState = getState

local function ownedSeconds(pig: any): number
    local at = tonumber(pig.AcquisitionTimestamp) or 0
    return PigDataStore.Now() - at
end

local function pendingBirth(player: Player, pig: any): boolean
    local pregs = PigDataStore.Pregnancies(player)
    return pig.BirthPregnancyId ~= nil and pregs ~= nil and pregs[pig.BirthPregnancyId] ~= nil
end

function Service.CheckPig(player: Player, pig: any, order: any): (boolean, string?)
    if not pig then return false, "Unavailable" end
    if pig.InStorage then return false, "InStorage" end
    if pig.Locked == true then return false, "PigLocked" end -- [PigLock 2026-12-15]
    if pig.ExpeditionId or pig.State == "Expedition" then return false, "OnExpedition" end
    if pig.PregnancyId or pendingBirth(player, pig) then return false, "BreedReserved" end
    local stage = pig.GrowthState and pig.GrowthState.Stage or "Baby"
    if stage ~= "Adult" then return false, "NotAdult" end
    if order.BreedId then
        if pig.BreedId ~= order.BreedId then return false, "WrongBreed" end
    elseif order.Rarity and rarityOf(pig.BreedId) ~= order.Rarity then
        return false, "WrongBreed"
    end
    if not table.find(Cfg.BreedPool, pig.BreedId or "") then return false, "WrongBreed" end
    if (tonumber(pig.CurrentWeight) or 0) + 1e-6 < order.Kg then return false, "TooLight" end
    if ownedSeconds(pig) < Cfg.MinOwnedSeconds then return false, "TooNew" end
    return true, nil
end

local function serialize(player: Player, st: any)
    local now = PigDataStore.Now()
    local slots = {}
    for i = 1, Cfg.Slots do
        local s = st.Slots[i]
        if s.ReadyAt then
            slots[i] = { Index = i, Waiting = true, Remaining = math.max(0, s.ReadyAt - now) }
        else
            local breed = s.BreedId and BreedRegistry.ById[s.BreedId]
            local c = Cfg.Customers[s.Customer] or Cfg.Customers[1]
            slots[i] = {
                Index = i, Id = s.Id, BreedId = s.BreedId, Rarity = s.Rarity, Kg = s.Kg,
                Items = s.Items, Value = s.Value,
                BreedNameTH = breed and breed.DisplayNameTH, BreedNameEN = breed and breed.DisplayName,
                CustomerTH = c.TH, CustomerEN = c.EN,
            }
        end
    end
    local PigService = require(script.Parent.PigService)
    local pigs = {}
    for id, pig in PigDataStore.List(player) or {} do
        if not pig.InStorage then
            pcall(PigService.SyncState, player, id)
        end
        local breed = BreedRegistry.ById[pig.BreedId or "P001"]
        table.insert(pigs, {
            Id = id,
            Name = pig.Name,
            BreedId = pig.BreedId,
            BreedNameTH = breed and breed.DisplayNameTH,
            BreedNameEN = breed and breed.DisplayName,
            Rarity = rarityOf(pig.BreedId),
            Weight = math.floor((tonumber(pig.CurrentWeight) or 0) * 10) / 10,
            Stage = pig.GrowthState and pig.GrowthState.Stage or "Baby",
            InStorage = pig.InStorage == true,
            Reserved = (pig.PregnancyId ~= nil) or (pig.ExpeditionId ~= nil) or pendingBirth(player, pig),
            OwnedSeconds = math.floor(ownedSeconds(pig)),
            Locked = pig.Locked == true, -- [PigLock 2026-12-15]
        })
    end
    return {
        Slots = slots,
        Done = st.Done,
        DailyCap = Cfg.DailyCap,
        RefreshAllIn = math.max(0, st.RefreshAllAt - now),
        MinOwnedSeconds = Cfg.MinOwnedSeconds,
        Pigs = pigs,
    }
end

local function removePig(player: Player, id: string): boolean
    local PigService = require(script.Parent.PigService)
    if PigService.RemoveOwnedPig(player, id) then return true end
    -- same fallback as the factory (HANDOFF_FACTORY_SLOT_BUGFIX)
    if not PigDataStore.Remove(player, id) then return false end
    for _, model in ipairs(CollectionService:GetTagged(PigConfig.Tag)) do
        if model:GetAttribute("PigId") == id and model:GetAttribute("OwnerUserId") == player.UserId then
            model:Destroy()
            break
        end
    end
    return true
end

local function grantItems(player: Player, items: { [string]: number })
    local leftover: { [string]: number } = {}
    for id, n in pairs(items) do
        if not EconomyService.AddItem(player, id, n) then leftover[id] = n end
    end
    if next(leftover) then
        local ok, MailService = pcall(require, script.Parent.MailService)
        if ok and MailService then
            MailService.SendMail(player, {
                Kind = "System", SenderName = "Happy Pig Valley",
                TitleTH = "ของรางวัลออร์เดอร์", TitleEN = "Order Reward",
                BodyTH = "กระเป๋าเต็ม ส่งของรางวัลมาทางจดหมาย", BodyEN = "Bag full - reward items sent by mail",
                Rewards = { Items = leftover },
            })
        end
    end
end

function Service.Deliver(player: Player, slotIndex: unknown, pigId: unknown)
    if type(slotIndex) ~= "number" or slotIndex % 1 ~= 0 or slotIndex < 1 or slotIndex > Cfg.Slots then return false, "Invalid" end
    if type(pigId) ~= "string" or #pigId ~= 36 then return false, "Invalid" end
    local st = getState(player)
    local records = PigDataStore.List(player)
    if not st or not records then return false, "Unavailable" end
    if st.Done >= Cfg.DailyCap then return false, "DailyCap" end
    local order = st.Slots[slotIndex]
    if not order or order.ReadyAt then return false, "Unavailable" end
    local pig = records[pigId]
    if not pig then return false, "Unavailable" end
    local count = 0
    for _ in records do count += 1 end
    if EconomyConfig.ProtectLastPig and count <= 1 then return false, "LastPig" end
    if not pig.InStorage then
        local PigService = require(script.Parent.PigService)
        pcall(PigService.SyncState, player, pigId)
    end
    local ok, why = Service.CheckPig(player, pig, order)
    if not ok then return false, why end
    if not removePig(player, pigId) then return false, "Unavailable" end
    local items = order.Items or {}
    st.Slots[slotIndex] = { ReadyAt = PigDataStore.Now() + Cfg.RefreshSeconds }
    st.Done += 1
    grantItems(player, items)
    pcall(PigDataStore.RecordMetric, player, "NPCOrdersDone", 1)
    do -- [FarmLevel 2026-12-15] EXP เลเวลฟาร์ม
        local okFL, FL = pcall(require, script.Parent.FarmLevelService)
        if okFL and FL then (FL :: any).AddExp(player, nil, "NPCOrder") end
    end
    return true, { Items = items, Value = order.Value, State = serialize(player, st) }
end

function Service.RefreshAll(player: Player)
    local st = getState(player)
    if not st then return false, "Unavailable" end
    local now = PigDataStore.Now()
    if now < st.RefreshAllAt then
        return false, "Cooldown:" .. tostring(math.ceil(st.RefreshAllAt - now))
    end
    for i = 1, Cfg.Slots do
        if not st.Slots[i].ReadyAt then
            st.Slots[i] = Service.MakeOrder(player)
        end
    end
    st.RefreshAllAt = now + Cfg.RefreshAllCooldown
    return true, serialize(player, st)
end

function Service.Start()
    if started then return end
    started = true
    local remotes = ReplicatedStorage:WaitForChild("Remotes")
    local remote = remotes:FindFirstChild("NPCOrderAction") :: RemoteFunction?
    if not remote then
        local r = Instance.new("RemoteFunction")
        r.Name = "NPCOrderAction"
        r.Parent = remotes
        remote = r
    end
    (remote :: RemoteFunction).OnServerInvoke = function(player: Player, action: unknown, a: unknown, b: unknown)
        local now = os.clock()
        if now - (rate[player] or -math.huge) < 0.4 then return false, "Wait" end
        rate[player] = now
        if action == "Get" then
            local st = getState(player)
            if not st then return false, "Unavailable" end
            return true, serialize(player, st)
        elseif action == "Deliver" then
            return Service.Deliver(player, a, b)
        elseif action == "RefreshAll" then
            return Service.RefreshAll(player)
        end
        return false, "Invalid"
    end
    Players.PlayerRemoving:Connect(function(p) rate[p] = nil end)
end

return Service
