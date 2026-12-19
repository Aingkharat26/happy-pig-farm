--!strict
local Players = game:GetService("Players")
local CollectionService = game:GetService("CollectionService")
local MarketplaceService = game:GetService("MarketplaceService")
local Config = require(game:GetService("ReplicatedStorage").Shared.Config.GameConfig)
local PlayerDataStore = require(script.Parent.Parent.Data.PlayerDataStore)
local PigStore = require(script.Parent.Parent.Data.PigDataStore)
local FarmService = require(script.Parent.FarmService)
local PigService = require(script.Parent.PigService)
-- [AdminSlots 2026-12-13] 6 ผู้เล่นทั่วไป + 2 ช่องสำรองแอดมิน (Max 8)
local RunService = game:GetService("RunService")
local TeleportService = game:GetService("TeleportService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local AdminConfig = require(game:GetService("ServerStorage").Modules.AdminConfig)
local AdminJoinService = require(script.Parent.AdminJoinService)

local SERVER_FULL_KICK = "Server is full (6/6). The remaining 2 slots are reserved for Staff."
local REDIRECT_TIMEOUT = 15

type Session = {
    CharacterConnection: RBXScriptConnection?,
    DeathConnection: RBXScriptConnection?,
    VipConnections: { RBXScriptConnection }?,
}

local sessions: {[Player]: Session} = {}
local PlayerService = {}

-- ===== [AdminSlots 2026-12-13] Reserved slots + ReplicatedStorage.ServerSlots status =====
export type SlotDecision = "Admit" | "Spectate" | "Redirect"

-- Pure decision (unit-testable). nonAdminCount includes the joining player when they are not an admin.
function PlayerService.DecideSlot(isAdmin: boolean, nonAdminCount: number, hasFreePlot: boolean, cap: number?): SlotDecision
    local normalCap = cap or AdminConfig.NORMAL_PLAYER_CAP
    if isAdmin then
        return if hasFreePlot then "Admit" else "Spectate"
    end
    if nonAdminCount > normalCap or not hasFreePlot then
        return "Redirect"
    end
    return "Admit"
end

local function countPlayers(): (number, number)
    local normal, admins = 0, 0
    for _, p in Players:GetPlayers() do
        if p:GetAttribute("SlotRejected") ~= true then
            if p:GetAttribute("IsAdmin") == true then
                admins += 1
            else
                normal += 1
            end
        end
    end
    return normal, admins
end

local slotStatus: Configuration? = nil
local function updateSlotStatus()
    local status = slotStatus
    if not status then
        local found = ReplicatedStorage:FindFirstChild("ServerSlots")
        if found and found:IsA("Configuration") then
            status = found
        else
            local cfg = Instance.new("Configuration")
            cfg.Name = "ServerSlots"
            cfg.Parent = ReplicatedStorage
            status = cfg
        end
        slotStatus = status
    end
    local s = status :: Configuration
    local normal, admins = countPlayers()
    local cap, maxSlots = AdminConfig.NORMAL_PLAYER_CAP, AdminConfig.MAX_SERVER_SLOTS
    local total = normal + admins
    s:SetAttribute("NormalPlayers", normal)
    s:SetAttribute("AdminPlayers", admins)
    s:SetAttribute("TotalPlayers", total)
    s:SetAttribute("NormalCap", cap)
    s:SetAttribute("MaxSlots", maxSlots)
    s:SetAttribute("StatusText", if admins == 0
        then ("Players: %d/%d (+%d Admin Slots)"):format(normal, cap, maxSlots - cap)
        else ("Players: %d/%d (%d Admin)"):format(total, maxSlots, admins))
end

local function redirectOrKick(player: Player)
    player:SetAttribute("SlotRejected", true)
    updateSlotStatus()
    if RunService:IsStudio() then
        player:Kick(SERVER_FULL_KICK)
        return
    end
    local ok, err = pcall(function()
        TeleportService:TeleportAsync(game.PlaceId, { player })
    end)
    if not ok then
        warn(("[SlotGuard] Redirect failed for %s: %s"):format(player.Name, tostring(err)))
        player:Kick(SERVER_FULL_KICK)
        return
    end
    task.delay(REDIRECT_TIMEOUT, function()
        if player.Parent == Players then
            player:Kick(SERVER_FULL_KICK)
        end
    end)
end

local function isPlayerVIP(player: Player): boolean
    return player:GetAttribute("Pass_VIPFarmPass") == true or player:GetAttribute("IsVIP") == true
end

local function updateVipOverheadTag(player: Player, character: Model?)
    local char = character or player.Character
    if not char then return end
    local head = char:FindFirstChild("Head")
    if not head or not head:IsA("BasePart") then return end

    local existing = head:FindFirstChild("VIPOverheadTag")
    local existingAura = head:FindFirstChild("VIPTagAura")
    if not isPlayerVIP(player) then
        if existing then existing:Destroy() end
        if existingAura then existingAura:Destroy() end
        return
    end
    if not existingAura then
        local att = Instance.new("Attachment")
        att.Name = "VIPTagAura"
        att.Position = Vector3.new(0, 2.35, 0)
        att.Parent = head

        local pe = Instance.new("ParticleEmitter")
        pe.Name = "VIPSparkles"
        pe.Texture = "rbxasset://textures/particles/sparkles_main.dds"
        pe.Color = ColorSequence.new({
            ColorSequenceKeypoint.new(0, Color3.fromRGB(255, 248, 195)),
            ColorSequenceKeypoint.new(1, Color3.fromRGB(255, 212, 92)),
        })
        pe.Size = NumberSequence.new({
            NumberSequenceKeypoint.new(0, 0),
            NumberSequenceKeypoint.new(0.4, 0.09),
            NumberSequenceKeypoint.new(1, 0),
        })
        pe.Transparency = NumberSequence.new({
            NumberSequenceKeypoint.new(0, 1),
            NumberSequenceKeypoint.new(0.3, 0.25),
            NumberSequenceKeypoint.new(1, 1),
        })
        pe.Rate = 2
        pe.Lifetime = NumberRange.new(0.8, 1.3)
        pe.Speed = NumberRange.new(0.15, 0.38)
        pe.SpreadAngle = Vector2.new(60, 60)
        pe.RotSpeed = NumberRange.new(-45, 45)
        pe.LightEmission = 0.85
        pe.Acceleration = Vector3.new(0, 0.25, 0)
        pe.Parent = att
    end
    if existing then return end

    -- Hybrid Scale+Offset sizing so the VIP badge stays clean and legible across zoom distances without fixed-size clutter
    local bb = Instance.new("BillboardGui")
    bb.Name = "VIPOverheadTag"
    bb.Adornee = head
    bb.Size = UDim2.new(1.5, 36, 0.72, 18)
    bb.StudsOffsetWorldSpace = Vector3.new(0, 2.35, 0)
    bb.MaxDistance = 75
    bb.AlwaysOnTop = false
    bb.ResetOnSpawn = false
    bb.Parent = head
    CollectionService:AddTag(bb, "VIPOverheadTag")

    local badge = Instance.new("ImageLabel")
    badge.Name = "Badge"
    badge.AnchorPoint = Vector2.new(0.5, 0.5)
    badge.Position = UDim2.fromScale(0.5, 0.5)
    badge.Size = UDim2.fromScale(1, 1)
    badge.BackgroundTransparency = 1
    badge.Image = "rbxassetid://109246061886455"
    badge.ScaleType = Enum.ScaleType.Fit
    badge.ZIndex = 2
    badge.Parent = bb

    local pulseScale = Instance.new("UIScale")
    pulseScale.Name = "PulseScale"
    pulseScale.Scale = 1
    pulseScale.Parent = badge

    local function makeTwinkle(name: string, pos: UDim2, sizeScale: number)
        local sp = Instance.new("TextLabel")
        sp.Name = name
        sp.AnchorPoint = Vector2.new(0.5, 0.5)
        sp.Position = pos
        sp.Size = UDim2.fromScale(sizeScale, sizeScale * 1.9)
        sp.BackgroundTransparency = 1
        sp.Font = Enum.Font.GothamBold
        sp.Text = "✦"
        sp.TextColor3 = Color3.fromRGB(255, 240, 155)
        sp.TextStrokeColor3 = Color3.fromRGB(190, 125, 20)
        sp.TextStrokeTransparency = 0.55
        sp.TextScaled = true
        sp.ZIndex = 3
        sp.Parent = badge
    end
    makeTwinkle("Sparkle1", UDim2.fromScale(0.24, 0.20), 0.11)
    makeTwinkle("Sparkle2", UDim2.fromScale(0.84, 0.24), 0.09)
end

local function checkRobloxVipGamePass(player: Player)
    local vipCfg = Config.VIP
    local passNum = vipCfg and vipCfg.GamePassId or 0
    if type(passNum) == "number" and passNum > 0 then
        task.spawn(function()
            local ok, owns = pcall(function()
                return MarketplaceService:UserOwnsGamePassAsync(player.UserId, passNum)
            end)
            if ok and owns and player.Parent == Players then
                player:SetAttribute("Pass_VIPFarmPass", true)
                player:SetAttribute("IsVIP", true)
            end
        end)
    end
end

local function removePlayer(player: Player)
    local session = sessions[player]
    if not session then
        return
    end
    sessions[player] = nil
    if session.CharacterConnection then
        session.CharacterConnection:Disconnect()
    end
    if session.DeathConnection then
        session.DeathConnection:Disconnect()
    end
    if session.VipConnections then
        for _, c in ipairs(session.VipConnections) do
            c:Disconnect()
        end
    end
    player.RespawnLocation = nil
    if player:GetAttribute("AdminSpectator") == true then
        -- [AdminSlots 2026-12-13] spectator admin never opened a farm or save data
        player:SetAttribute("AdminSpectator", nil)
        return
    end
    player:SetAttribute("FarmId", nil)
    PigService.RemovePlayer(player)
    PlayerDataStore.Close(player)
    FarmService.Remove(player)
    PigStore.Close(player)
end

local function loadCharacter(player: Player, session: Session)
    if sessions[player] ~= session or player.Parent ~= Players then
        return
    end
    local ok, message = pcall(function()
        player:LoadCharacterAsync()
    end)
    if not ok and sessions[player] == session and player.Parent == Players then
        warn(("Character load failed for %s: %s"):format(player.Name, tostring(message)))
        removePlayer(player)
        player:Kick("Could not load your character. Please rejoin.")
    end
end

local function addPlayer(player: Player)
    if sessions[player] or player.Parent ~= Players then
        return
    end

    -- [AdminReboot 2026-12-13] server reboot in progress, or this is the reboot holding (reserved) server:
    -- load no farm / save data; AdminServerOpsService moves the player to a fresh server.
    if ReplicatedStorage:GetAttribute("AdminRebootLock") == true or (game.PrivateServerId ~= "" and game.PrivateServerOwnerId == 0) then
        return
    end

    -- [AdminSlots 2026-12-13] Slot guard runs before a farm plot or any save data is loaded.
    local isAdmin = AdminConfig.Apply(player)
    if player.Parent ~= Players or sessions[player] then
        return
    end
    local normalCount = countPlayers()
    if PlayerService.DecideSlot(isAdmin, normalCount, true) == "Redirect" then
        redirectOrKick(player)
        return
    end
    updateSlotStatus()

    local session: Session = {}
    sessions[player] = session
    local ok, spawn = pcall(function()
        local farmSpawn = FarmService.Create(player)
        if farmSpawn then
            PlayerDataStore.Open(player)
            player.RespawnLocation = FarmService.GetCentralSpawn()
            local farmId = assert(farmSpawn.Parent):GetAttribute("FarmId")
            assert(type(farmId) == "number", "Farm is missing its FarmId")
            player:SetAttribute("FarmId", farmId)
            assert(PigStore.Open(player), "Pig inventory unavailable or already open")
            FarmService.SyncOwnerLikes(player)
            if sessions[player] ~= session then return nil end
            PigService.LoadOwnedPigs(player, farmId)
        end
        return farmSpawn
    end)
    if not ok then
        warn(("Farm setup failed for %s: %s"):format(player.Name, tostring(spawn)))
        removePlayer(player)
        player:Kick("Could not set up your farm. Please rejoin.")
        return
    end

    if not spawn then
        if PlayerService.DecideSlot(isAdmin, normalCount, false) == "Spectate" then
            -- [AdminSlots 2026-12-13] Admin in slot 7/8 (no free plot): no farm, no save data loaded.
            player:SetAttribute("AdminSpectator", true)
            player.RespawnLocation = FarmService.GetCentralSpawn()
            session.CharacterConnection = player.CharacterAdded:Connect(function(character)
                if session.DeathConnection then
                    session.DeathConnection:Disconnect()
                    session.DeathConnection = nil
                end
                local humanoid = character:WaitForChild("Humanoid") :: Humanoid
                if sessions[player] ~= session or player.Character ~= character then
                    return
                end
                session.DeathConnection = humanoid.Died:Once(function()
                    task.delay(Config.RespawnDelay, function()
                        if player.Character == character or player.Character == nil then
                            loadCharacter(player, session)
                        end
                    end)
                end)
            end)
            loadCharacter(player, session)
            return
        end
        removePlayer(player)
        redirectOrKick(player)
        return
    end

    session.VipConnections = {
        player:GetAttributeChangedSignal("Pass_VIPFarmPass"):Connect(function()
            updateVipOverheadTag(player, nil)
        end),
        player:GetAttributeChangedSignal("IsVIP"):Connect(function()
            updateVipOverheadTag(player, nil)
        end),
    }
    checkRobloxVipGamePass(player)

    session.CharacterConnection = player.CharacterAdded:Connect(function(character)
        if session.DeathConnection then
            session.DeathConnection:Disconnect()
            session.DeathConnection = nil
        end
        local humanoid = character:WaitForChild("Humanoid") :: Humanoid
        if sessions[player] ~= session or player.Character ~= character then
            return
        end
        character:WaitForChild("Head", 5)
        updateVipOverheadTag(player, character)
        session.DeathConnection = humanoid.Died:Once(function()
            task.delay(Config.RespawnDelay, function()
                if player.Character == character or player.Character == nil then
                    loadCharacter(player, session)
                end
            end)
        end)
    end)

    loadCharacter(player, session)
end

function PlayerService.Start()
    MarketplaceService.PromptGamePassPurchaseFinished:Connect(function(p, passId, wasPurchased)
        local vipCfg = Config.VIP
        if wasPurchased and vipCfg and vipCfg.GamePassId == passId and p.Parent == Players then
            p:SetAttribute("Pass_VIPFarmPass", true)
            p:SetAttribute("IsVIP", true)
        end
    end)
    AdminJoinService.Start()
    updateSlotStatus()
    Players.PlayerRemoving:Connect(function(player: Player)
        removePlayer(player)
        player:SetAttribute("SlotRejected", true) -- exclude the leaving player from counts
        updateSlotStatus()
    end)
    Players.PlayerAdded:Connect(addPlayer)
    for _, player in Players:GetPlayers() do
        task.spawn(addPlayer, player)
    end
end

return PlayerService
