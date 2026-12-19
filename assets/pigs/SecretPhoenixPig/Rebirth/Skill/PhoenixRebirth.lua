-- Server-only, one scheduler per farm. No Studio services or remotes.
-- Pass authoritative records and fractional Unix seconds on each step.
local PhoenixRebirth = {}
PhoenixRebirth.__index = PhoenixRebirth

local PERIOD = 600
local RELEASE = 33
local IMPACT = { 41, 49, 57 }
local function cue(start, frame)
    return start + (frame - 1) / 24
end

local function available(pig)
    return pig.Id ~= nil and not pig.InStorage and not pig.ExpeditionId
        and pig.State ~= "Expedition" and not pig.IsTutorialLocked
end

local function mature(pig)
    local growth = pig.GrowthState
    return growth and growth.IsMature == true and (growth.Stage or pig.Stage) == "Adult"
end

function PhoenixRebirth.new(config)
    assert(config.ownerId ~= nil and type(config.isPhoenix) == "function")
    assert(type(config.sickHealth) == "number", "Pass PigConfig.StateThresholds.SickHealth")
    return setmetatable({
        owner = config.ownerId,
        isPhoenix = config.isPhoenix,
        threshold = config.sickHealth,
        random = config.random or math.random,
        canTarget = config.canTarget,
        clocks = {},
    }, PhoenixRebirth)
end

local function need(self, pig, now)
    if not pig or not available(pig) or (self.canTarget and not self.canTarget(pig)) then
        return nil
    end
    local health = tonumber(pig.Health)
    if pig.IsSick or pig.IsPoisoned or (health and health <= self.threshold) then
        return "Heal"
    end
    if (tonumber(pig.ExpRestUntil) or 0) > now then
        return "ResetRest"
    end
    return nil
end

-- Stable order, with illness taking priority over rest on every hop.
local function selectTarget(self, ids, farm, cast, now)
    local resting
    for _, id in ipairs(ids) do
        if not cast.used[id] then
            local effect = need(self, farm[id], now)
            if effect == "Heal" then
                return id
            elseif effect == "ResetRest" and not resting then
                resting = id
            end
        end
    end
    return resting
end

local function advance(self, events, id, timer, ids, farm, now)
    local cast = timer.cast
    if not cast and now >= timer.nextAt then
        -- A delayed update starts one animation, never a backlog of casts.
        timer.nextAt = now + PERIOD
        cast = { start = now, used = { [id] = true }, from = id, hop = 1 }
        timer.cast = cast
        table.insert(events, { kind = "Cast", source = id, at = now, action = "Phoenix_Rebirth" })
    end
    if not cast then return end
    if not cast.limit and now >= cue(cast.start, RELEASE) then
        if self.random() >= 0.10 then
            table.insert(events, { kind = "Miss", source = id, at = cue(cast.start, RELEASE) })
            timer.cast = nil
            return
        end
        cast.limit = if self.random() < 0.05 then 3 else 1
    end
    while cast.limit do
        local hop = cast.hop
        if not cast.target then
            cast.target = selectTarget(self, ids, farm, cast, now)
            if not cast.target then
                table.insert(events, { kind = "NoTarget", source = id, hop = hop, at = now })
                break
            end
            table.insert(events, {
                kind = "Wave", source = id, from = cast.from, target = cast.target, hop = hop,
                at = cue(cast.start, IMPACT[hop] - 8), hitAt = cue(cast.start, IMPACT[hop]),
            })
        end
        if now < cue(cast.start, IMPACT[hop]) then return end
        local pig = farm[cast.target]
        local effect = need(self, pig, now)
        if effect == "Heal" then
            pig.IsSick, pig.IsPoisoned, pig.Health = false, false, 100
        elseif effect == "ResetRest" then
            pig.ExpRestUntil = nil
        end
        table.insert(events, {
            kind = effect or "Skipped", source = id, target = cast.target,
            hop = hop, at = cue(cast.start, IMPACT[hop]),
        })
        if not effect or hop >= cast.limit then break end
        cast.used[cast.target] = true
        cast.from, cast.target, cast.hop = cast.target, nil, hop + 1
    end
    if cast.limit then timer.cast = nil end
end

function PhoenixRebirth:step(now, pigs)
    local farm, ids, active, events = {}, {}, {}, {}
    for _, pig in pairs(pigs) do
        if pig.Id ~= nil and (pig.OwnerUserId == nil or pig.OwnerUserId == self.owner) then
            if not farm[pig.Id] then table.insert(ids, pig.Id) end
            farm[pig.Id] = pig
        end
    end
    table.sort(ids, function(a, b) return tostring(a) < tostring(b) end)
    for _, id in ipairs(ids) do
        local pig = farm[id]
        if available(pig) and mature(pig) and self.isPhoenix(pig) then
            local timer = self.clocks[id] or { nextAt = now + PERIOD }
            active[id] = timer
            advance(self, events, id, timer, ids, farm, now)
        end
    end
    self.clocks = active
    return events
end

return PhoenixRebirth
