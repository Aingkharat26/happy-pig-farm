--!strict
--[[
    ============================================================
    MAILBOX & GIFT / PASS NOTIFICATION SERVICE
    ============================================================
    - เก็บจดหมายลงใน session.Economy.Mailbox (เซฟลง DataStore อัตโนมัติ)
    - แจ้งเตือนแบบเรียลไทม์ผ่าน RemoteEvent "MailNotify" + อัปเดต Attribute "UnreadMailCount"
    - รองรับ:
      * แจ้งเตือนเมื่อแอดมินแจกของ (Coins, Items, Pigs)
      * ส่งของขวัญแบบกดรับได้ (AdminGift)
      * ส่ง Pass / แจ้งเตือนเมื่อมีคนส่ง Pass ให้ (PassGift)
]]

local Players = game:GetService("Players")
local HttpService = game:GetService("HttpService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local BreedRegistry = require(Shared.Config.PigBreedRegistry)
local ItemRegistry = require(Shared.Config.ItemRegistry)
local LaunchResetConfig = require(Shared.Config.LaunchResetConfig)

local PigDataStore = require(script.Parent.Parent.Data.PigDataStore)
local EconomyService = require(script.Parent.EconomyService)
local PigService = require(script.Parent.PigService)
local FarmUpgradeService = require(script.Parent.FarmUpgradeAndFactoryService)

export type MailRewards = {
    Coins: number?,
    Items: { [string]: number }?,
    PigBreedId: string?,
    PigQty: number?,
    PassId: string?,
    PassNameTH: string?,
    PassNameEN: string?,
    PassCompCoins: number?, -- [GiftSystem 2026-12-13] coins instead if the pass is already owned when claimed
}

export type MailEntry = {
    Id: string,
    Kind: "AdminGift" | "PassGift" | "PlayerGift" | "System",
    SenderName: string,
    SenderUserId: number?,
    TitleTH: string,
    TitleEN: string,
    BodyTH: string,
    BodyEN: string,
    Rewards: MailRewards?,
    GiftRef: string?, -- [GiftSystem 2026-12-13] PurchaseId of a Robux gift
    CreatedAt: number,
    Read: boolean,
    Claimed: boolean,
}

local MAX_MAIL = 40
local MAX_MAIL_HARD = 80 -- [GiftSystem 2026-12-13]
local MailService = {}
local started = false
local mailRemote: RemoteFunction? = nil
local mailNotify: RemoteEvent? = nil
local claimRate: { [number]: number } = {}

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

local function ensureMailbox(player: Player): ({ MailEntry }?, { [string]: boolean }?)
    local econ = PigDataStore.Economy(player)
    if not econ then return nil, nil end
    if type(econ.Mailbox) ~= "table" then
        econ.Mailbox = {}
    end
    if type(econ.GiftedPasses) ~= "table" then
        econ.GiftedPasses = {}
    end
    return econ.Mailbox :: { MailEntry }, econ.GiftedPasses :: { [string]: boolean }
end

local function countUnread(mailbox: { MailEntry }): number
    local n = 0
    for _, m in ipairs(mailbox) do
        if not m.Read or (not m.Claimed and m.Rewards ~= nil) then
            n += 1
        end
    end
    return n
end

function MailService.SyncAttributes(player: Player)
    local mailbox, passes = ensureMailbox(player)
    if mailbox then
        player:SetAttribute("UnreadMailCount", countUnread(mailbox))
    end
    if passes then
        for passId, active in pairs(passes) do
            if active == true then
                player:SetAttribute("Pass_" .. tostring(passId), true)
            end
        end
    end
end

function MailService.SendMail(target: Player, spec: {
    Kind: "AdminGift" | "PassGift" | "PlayerGift" | "System",
    GiftRef: string?,
    SenderName: string,
    SenderUserId: number?,
    TitleTH: string,
    TitleEN: string,
    BodyTH: string,
    BodyEN: string,
    Rewards: MailRewards?,
    AutoClaimed: boolean?,
}): MailEntry?
    local mailbox = ensureMailbox(target)
    if not mailbox then return nil end

    local entry: MailEntry = {
        Id = HttpService:GenerateGUID(false),
        Kind = spec.Kind,
        SenderName = spec.SenderName,
        SenderUserId = spec.SenderUserId,
        TitleTH = spec.TitleTH,
        TitleEN = spec.TitleEN,
        BodyTH = spec.BodyTH,
        BodyEN = spec.BodyEN,
        Rewards = spec.Rewards,
        GiftRef = spec.GiftRef,
        CreatedAt = os.time(),
        Read = false,
        Claimed = spec.AutoClaimed == true or spec.Rewards == nil,
    }
    table.insert(mailbox, 1, entry)
    -- [GiftSystem 2026-12-13] trim the oldest CLAIMED mail first so unclaimed gifts are not pushed out;
    -- only past MAX_MAIL_HARD is the oldest mail removed whatever it is
    while #mailbox > MAX_MAIL do
        local removed = false
        for i = #mailbox, 1, -1 do
            if mailbox[i].Claimed then
                table.remove(mailbox, i)
                removed = true
                break
            end
        end
        if not removed then
            if #mailbox > MAX_MAIL_HARD then
                table.remove(mailbox)
            else
                break
            end
        end
    end
    local unread = countUnread(mailbox)
    target:SetAttribute("UnreadMailCount", unread)
    if mailNotify then
        mailNotify:FireClient(target, entry, unread)
    end
    return entry
end

function MailService.NotifyAdminGrant(target: Player, adminPlayer: Player?, summaryTH: string, summaryEN: string, rewards: MailRewards?)
    local sender = if adminPlayer then adminPlayer.DisplayName else "Admin"
    local senderId = if adminPlayer then adminPlayer.UserId else nil
    return MailService.SendMail(target, {
        Kind = "AdminGift",
        SenderName = sender,
        SenderUserId = senderId,
        TitleTH = "แอดมินส่งของขวัญให้คุณ!",
        TitleEN = "Admin Sent You a Gift!",
        BodyTH = ("แอดมิน %s ส่ง: %s (เข้าบัญชีเรียบร้อยแล้ว)"):format(sender, summaryTH),
        BodyEN = ("Admin %s sent: %s (added to your account)"):format(sender, summaryEN),
        Rewards = rewards,
        AutoClaimed = true,
    })
end

function MailService.SendAdminGift(target: Player, adminPlayer: Player?, titleTH: string, titleEN: string, rewards: MailRewards)
    local sender = if adminPlayer then adminPlayer.DisplayName else "Admin"
    local senderId = if adminPlayer then adminPlayer.UserId else nil
    local partsTH, partsEN = {}, {}
    if rewards.Coins and rewards.Coins > 0 then
        table.insert(partsTH, ("%d เหรียญ"):format(rewards.Coins))
        table.insert(partsEN, ("%d Coins"):format(rewards.Coins))
    end
    if rewards.Items then
        for itemId, qty in pairs(rewards.Items) do
            local it = ItemRegistry[itemId]
            if it and qty > 0 then
                table.insert(partsTH, ("%s ×%d"):format(it.TH, qty))
                table.insert(partsEN, ("%s ×%d"):format(it.Name, qty))
            end
        end
    end
    if rewards.PigBreedId then
        local b = BreedRegistry.ById[rewards.PigBreedId]
        local qty = rewards.PigQty or 1
        if b then
            table.insert(partsTH, ("%s ×%d"):format(b.DisplayNameTH, qty))
            table.insert(partsEN, ("%s ×%d"):format(b.DisplayName, qty))
        end
    end
    local bodyTH = ("แอดมิน %s ส่งของขวัญ: %s กด 'รับของ' ได้เลย!"):format(sender, table.concat(partsTH, ", "))
    local bodyEN = ("Admin %s sent a gift: %s. Click Claim!"):format(sender, table.concat(partsEN, ", "))
    return MailService.SendMail(target, {
        Kind = "AdminGift",
        SenderName = sender,
        SenderUserId = senderId,
        TitleTH = titleTH,
        TitleEN = titleEN,
        BodyTH = bodyTH,
        BodyEN = bodyEN,
        Rewards = rewards,
        AutoClaimed = false,
    })
end

function MailService.SendPassGift(
    target: Player,
    senderName: string,
    passId: string,
    passNameTH: string,
    passNameEN: string,
    senderUserId: number?
)
    return MailService.SendMail(target, {
        Kind = "PassGift",
        SenderName = senderName,
        SenderUserId = senderUserId,
        TitleTH = ("คุณได้รับ Pass: %s!"):format(passNameTH),
        TitleEN = ("You Received a Pass: %s!"):format(passNameEN),
        BodyTH = ("%s ส่ง '%s' เป็นของขวัญให้คุณ กดรับสิทธิ์ได้เลย!"):format(senderName, passNameTH),
        BodyEN = ("%s gifted you '%s'! Click Claim to activate it!"):format(senderName, passNameEN),
        Rewards = {
            PassId = passId,
            PassNameTH = passNameTH,
            PassNameEN = passNameEN,
        },
        AutoClaimed = false,
    })
end

-- [GiftSystem 2026-12-13] Robux gift from another player (or returned to the buyer). gift = GiftConfig spec,
-- info = { Id = PurchaseId, FromUserId, FromName, ToName?, Returned? }
function MailService.SendGiftMail(target: Player, gift: any, info: any): MailEntry?
    local GiftConfig = require(Shared.Config.GiftConfig)
    local fromName = tostring(info.FromName or "Player")
    local rewards: MailRewards
    if gift.Kind == "Pass" then
        rewards = {
            PassId = gift.PassKey,
            PassNameTH = gift.NameTH,
            PassNameEN = gift.NameEN,
            PassCompCoins = math.floor((tonumber(gift.Price) or 0) * (tonumber(GiftConfig.PassAlreadyOwnedCoinsPerRobux) or 0)),
        }
    else
        rewards = { Items = { [gift.ItemId] = math.max(1, math.floor(tonumber(gift.Quantity) or 1)) } }
    end
    local titleTH, titleEN, bodyTH, bodyEN
    local returned = info.Returned
    if returned then
        local toName = tostring(info.ToName or "?")
        titleTH = "🎁 ของขวัญกลับมาหาคุณ"
        titleEN = "🎁 Your Gift Came Back to You"
        if returned == "AlreadyOwned" then
            bodyTH = ("%s มี '%s' อยู่แล้ว ของขวัญจึงกลับมาที่คุณ — เปิดกล่องรับเองได้เลย"):format(toName, gift.NameTH)
            bodyEN = ("%s already owns '%s', so the gift came back to you — open it to claim."):format(toName, gift.NameEN)
        elseif returned == "InboxFull" then
            bodyTH = ("กล่องของขวัญของ %s เต็ม ของขวัญ '%s' จึงกลับมาที่คุณ"):format(toName, gift.NameTH)
            bodyEN = ("%s's gift inbox is full, so '%s' came back to you."):format(toName, gift.NameEN)
        else
            bodyTH = ("ไม่พบผู้รับของขวัญ (หมดเวลาเลือก) '%s' จึงเข้ากล่องจดหมายของคุณเอง"):format(gift.NameTH)
            bodyEN = ("No recipient was found (selection expired), so '%s' went to your own mailbox."):format(gift.NameEN)
        end
    else
        titleTH = ("🎁 %s ส่งของขวัญให้คุณ!"):format(fromName)
        titleEN = ("🎁 %s sent you a gift!"):format(fromName)
        bodyTH = ("เปิดกล่องของขวัญเพื่อรับ: %s"):format(gift.NameTH)
        bodyEN = ("Open the gift box to get: %s"):format(gift.NameEN)
    end
    return MailService.SendMail(target, {
        Kind = if gift.Kind == "Pass" then "PassGift" else "PlayerGift",
        GiftRef = if type(info.Id) == "string" then info.Id else nil,
        SenderName = fromName,
        SenderUserId = if type(info.FromUserId) == "number" then info.FromUserId else nil,
        TitleTH = titleTH,
        TitleEN = titleEN,
        BodyTH = bodyTH,
        BodyEN = bodyEN,
        Rewards = rewards,
        AutoClaimed = false,
    })
end

local function grantMailRewards(player: Player, rewards: MailRewards): (boolean, string?)
    local _, passes = ensureMailbox(player)
    -- [GiftSystem 2026-12-13] check bag space first so items are never lost on a full stack
    if rewards.Items then
        local maxStack = require(Shared.Config.PigEconomyConfig).MaxStack
        for itemId, qty in pairs(rewards.Items) do
            if ItemRegistry[itemId] and qty > 0 and EconomyService.GetItemCount(player, itemId) + qty > maxStack then
                return false, "ItemStackFull"
            end
        end
    end
    if rewards.PigBreedId then
        local farmId = player:GetAttribute("FarmId")
        local qty = math.max(1, rewards.PigQty or 1)
        if type(farmId) ~= "number" then return false, "Unavailable" end
        local Breeding = require(script.Parent.Parent.Pigs.PigBreedingService)
        if Breeding.Available(player) < qty then
            return false, "FarmFull"
        end
        for _ = 1, qty do
            local m = PigService.CreateOwnedPig(player, farmId, rewards.PigBreedId, "MailGift", 1, rewards.PigGender)
            if not m then
                return false, "FarmFull"
            end
            FarmUpgradeService.MarkDiscovered(player, rewards.PigBreedId)
        end
        FarmUpgradeService.SyncPlayerFarmAttributes(player)
    end
    if rewards.Coins and rewards.Coins > 0 then
        EconomyService.AddCoins(player, rewards.Coins)
    end
    if rewards.Items then
        for itemId, qty in pairs(rewards.Items) do
            if ItemRegistry[itemId] and qty > 0 then
                EconomyService.AddItem(player, itemId, qty)
            end
        end
    end
    if rewards.PassId and rewards.PassId ~= "" then
        -- [GiftSystem 2026-12-13] a gifted pass opened by someone who already has it -> coins instead
        local comp = tonumber(rewards.PassCompCoins) or 0
        local alreadyOwned = player:GetAttribute("Pass_" .. rewards.PassId) == true or (passes ~= nil and passes[rewards.PassId] == true)
        if comp > 0 and alreadyOwned then
            EconomyService.AddCoins(player, comp)
        else
            if passes then
                passes[rewards.PassId] = true
            end
            player:SetAttribute("Pass_" .. rewards.PassId, true)
        end
    end
    return true, nil
end

function MailService.ProcessLaunchCompensation(player: Player)
    local comp = PigDataStore.ConsumeLegacyCompensation(player)
    if not comp or not comp.HadLegacy then
        return
    end

    local _, passes = ensureMailbox(player)
    if passes then
        for passId, owned in pairs(comp.GiftedPasses) do
            if owned == true then
                passes[passId] = true
            end
        end
    end

    local thankCoins = tonumber(LaunchResetConfig.BetaThankYouCoins) or 0
    local thankItems = LaunchResetConfig.BetaThankYouItems
    if thankCoins > 0 or (type(thankItems) == "table" and next(thankItems) ~= nil) then
        MailService.SendMail(player, {
            Kind = "System",
            SenderName = "Happy Pig Farm",
            TitleTH = "ของขวัญเปิดเกมจริง (Beta Thank You!)",
            TitleEN = "Official Launch Gift (Beta Thank You!)",
            BodyTH = "ขอบคุณที่ร่วมทดสอบ Beta! รับเหรียญและไอเทมเริ่มต้นสำหรับวันเปิดจริงได้เลย",
            BodyEN = "Thank you for playing our Beta! Claim your launch bonus coins and items!",
            Rewards = {
                Coins = if thankCoins > 0 then thankCoins else nil,
                Items = thankItems,
            },
            AutoClaimed = false,
        })
    end

    if type(comp.RobuxItems) == "table" and next(comp.RobuxItems) ~= nil then
        MailService.SendMail(player, {
            Kind = "System",
            SenderName = "Happy Pig Farm",
            TitleTH = "คืนไอเทม Robux จากช่วง Beta",
            TitleEN = "Restored Robux Items from Beta",
            BodyTH = "ระบบได้คืนไอเทมที่ซื้อด้วย Robux จากช่วงทดสอบให้คุณเรียบร้อยแล้ว กดรับได้เลย!",
            BodyEN = "Your Robux-purchased items from Beta have been restored. Click Claim!",
            Rewards = {
                Items = comp.RobuxItems,
            },
            AutoClaimed = false,
        })
    end

    if type(comp.LimitedPigs) == "table" then
        for breedId, qty in pairs(comp.LimitedPigs) do
            local b = BreedRegistry.ById[breedId]
            if b and qty > 0 then
                MailService.SendMail(player, {
                    Kind = "System",
                    SenderName = "Happy Pig Farm",
                    TitleTH = ("คืนหมู Limited: %s"):format(b.DisplayNameTH),
                    TitleEN = ("Restored Limited Pig: %s"):format(b.DisplayName),
                    BodyTH = ("ระบบได้คืนหมู Limited (%s ×%d) จากช่วงทดสอบให้คุณแล้ว!"):format(b.DisplayNameTH, qty),
                    BodyEN = ("Your Limited Pig (%s ×%d) from Beta has been restored!"):format(b.DisplayName, qty),
                    Rewards = {
                        PigBreedId = breedId,
                        PigQty = qty,
                    },
                    AutoClaimed = false,
                })
            end
        end
    end
end

function MailService.Start()
    if started then return end
    started = true

    mailRemote = getOrCreateRemote("MailAction", "RemoteFunction") :: RemoteFunction
    mailNotify = getOrCreateRemote("MailNotify", "RemoteEvent") :: RemoteEvent

    Players.PlayerAdded:Connect(function(p)
        task.delay(1.5, function()
            if p.Parent == Players then
                MailService.ProcessLaunchCompensation(p)
                MailService.SyncAttributes(p)
            end
        end)
    end)
    Players.PlayerRemoving:Connect(function(p)
        claimRate[p.UserId] = nil
    end)
    for _, p in ipairs(Players:GetPlayers()) do
        task.defer(MailService.SyncAttributes, p)
    end

    (mailRemote :: RemoteFunction).OnServerInvoke = function(player: Player, action: string, mailId: string?)
        local mailbox = ensureMailbox(player)
        if not mailbox then
            return false, "Unavailable"
        end

        if action == "List" then
            MailService.SyncAttributes(player)
            return true, {
                Mail = mailbox,
                UnreadCount = countUnread(mailbox),
            }
        elseif action == "Read" and type(mailId) == "string" then
            for _, entry in ipairs(mailbox) do
                if entry.Id == mailId then
                    entry.Read = true
                    MailService.SyncAttributes(player)
                    return true, countUnread(mailbox)
                end
            end
            return false, "Unavailable"
        elseif action == "Claim" and type(mailId) == "string" then
            local now = os.clock()
            if now - (claimRate[player.UserId] or -math.huge) < 0.25 then
                return false, "Wait"
            end
            claimRate[player.UserId] = now
            for _, entry in ipairs(mailbox) do
                if entry.Id == mailId then
                    if entry.Claimed then
                        entry.Read = true
                        MailService.SyncAttributes(player)
                        return true, "AlreadyClaimed"
                    end
                    if entry.Rewards then
                        local ok, err = grantMailRewards(player, entry.Rewards)
                        if not ok then
                            return false, err or "Unavailable"
                        end
                    end
                    entry.Claimed = true
                    entry.Read = true
                    MailService.SyncAttributes(player)
                    return true, "Claimed"
                end
            end
            return false, "Unavailable"
        elseif action == "ClaimAll" then
            local now = os.clock()
            if now - (claimRate[player.UserId] or -math.huge) < 0.35 then
                return false, "Wait"
            end
            claimRate[player.UserId] = now
            local claimedCount = 0
            local blockedErr: string? = nil
            for _, entry in ipairs(mailbox) do
                if not entry.Claimed and entry.Rewards then
                    local ok, err = grantMailRewards(player, entry.Rewards)
                    if ok then
                        entry.Claimed = true
                        entry.Read = true
                        claimedCount += 1
                    else
                        blockedErr = err
                    end
                elseif not entry.Read and entry.Claimed then
                    entry.Read = true
                end
            end
            MailService.SyncAttributes(player)
            if claimedCount == 0 and blockedErr then
                return false, blockedErr
            end
            return true, { Claimed = claimedCount, Blocked = blockedErr }
        elseif action == "DeleteRead" then
            for i = #mailbox, 1, -1 do
                local entry = mailbox[i]
                if entry.Read and entry.Claimed then
                    table.remove(mailbox, i)
                end
            end
            MailService.SyncAttributes(player)
            return true, countUnread(mailbox)
        end

        return false, "Invalid"
    end
end

return MailService
