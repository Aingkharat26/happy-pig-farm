--!strict
--[[
    UIAssetPreloader (ReplicatedStorage.Shared.Modules.UIAssetPreloader)
    ------------------------------------------------------------------
    Used by ReplicatedFirst.LoadingScreen so the player only enters the farm
    after the images / UI assets they will see have been downloaded.

    Flow (UIAssetPreloader.run(opts)):
      1. wait for game:IsLoaded() and ContentProvider.RequestQueueSize == 0
         (the real map/asset download), bounded by opts.gameLoadTimeout;
         progress reported as (finished, most-seen-queued, "game")
      2. wait for PlayerGui to stop receiving new ScreenGuis (runtime-built HUD
         such as GameHUD), bounded by opts.settleMax
      3. collect asset ids:
           a) PlayerGui descendants (Image/HoverImage/PressedImage, Decal/Texture),
              skipping the loading screen itself; visible ones first
           b) every rbxassetid:// / rbxthumb:// string in the Shared.Config modules
              (GameIcons first), walked recursively; numeric ids only under keys
              that look like image keys (Icon/Image/Portrait/Thumb/Decal/Texture)
      4. ContentProvider:PreloadAsync in batches, reporting progress per asset;
         failures are counted, never block
      5. hard timeout (opts.preloadTimeout seconds after collection starts):
         returns anyway and warns how many were unfinished

    opts.onProgress(loaded: number, total: number, phase: string) is called on
    every change. phase = "game" | "ui" | "assets" | "done" | "timeout".
    Returns { total, loaded, failed, timedOut, elapsed }.

    Studio-only test hook: attribute "PreloadTimeoutOverride" (number of seconds)
    on this ModuleScript (set in Edit before Play) or on Players.LocalPlayer
    replaces preloadTimeout to exercise the timeout path. Ignored in live servers.
]]

local Players = game:GetService("Players")
local ContentProvider = game:GetService("ContentProvider")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local UIAssetPreloader = {}

export type Options = {
    onProgress: ((number, number, string) -> ())?,
    gameLoadTimeout: number?,
    settleQuiet: number?,
    settleMax: number?,
    preloadTimeout: number?,
    batchSize: number?,
    excludeGui: string?,
}

export type Result = {
    total: number,
    loaded: number,
    failed: number,
    timedOut: boolean,
    elapsed: number,
}

local DEFAULTS = {
    gameLoadTimeout = 20,
    settleQuiet = 1.25,
    settleMax = 6,
    preloadTimeout = 25,
    batchSize = 30,
    excludeGui = "HappyPigLoadingScreen",
}

-- Config modules scanned first (most visible UI icons), the rest of Config follows.
local PRIORITY_CONFIGS = { "GameIcons", "ItemRegistry", "MaterialRegistry", "FarmLevelConfig", "PigCareConfig" }
local EXTRA_MODULES = { "ItemEffectInfo" } -- data-only modules in Shared.Modules
local IMAGE_KEY_HINTS = { "icon", "image", "portrait", "thumb", "decal", "texture", "art", "badge" }

local function normalize(v: any): string?
    if type(v) ~= "string" then
        return nil
    end
    if v == "" then
        return nil
    end
    if string.match(v, "^rbxassetid://%d+$") or string.match(v, "^rbxthumb://") then
        return v
    end
    if string.match(v, "^https?://www%.roblox%.com/asset/%?id=%d+$") then
        return "rbxassetid://" .. string.match(v, "(%d+)$")
    end
    return nil
end

local function keyLooksLikeImage(k: any): boolean
    if type(k) ~= "string" then
        return false
    end
    local lk = string.lower(k)
    for _, h in ipairs(IMAGE_KEY_HINTS) do
        if string.find(lk, h, 1, true) then
            return true
        end
    end
    return false
end

-- Ids under these keys are sounds / animations / meshes, not UI images.
local NON_IMAGE_KEY_HINTS = { "sound", "music", "audio", "anim", "mesh" }
local function keyIsNonImage(k: any): boolean
    if type(k) ~= "string" then
        return false
    end
    local lk = string.lower(k)
    for _, h in ipairs(NON_IMAGE_KEY_HINTS) do
        if string.find(lk, h, 1, true) then
            return true
        end
    end
    return false
end

local function collectFromTable(t: any, add: (string) -> (), seen: { [any]: boolean }, depth: number)
    if depth > 8 or type(t) ~= "table" or seen[t] then
        return
    end
    seen[t] = true
    for k, v in pairs(t) do
        local tv = type(v)
        if tv ~= "table" and keyIsNonImage(k) then
            continue -- a sound/animation/mesh id (tables below such keys are still walked)
        end
        if tv == "string" then
            local id = normalize(v)
            if id then
                add(id)
            elseif keyLooksLikeImage(k) and string.match(v, "^%d%d%d%d%d+$") then
                add("rbxassetid://" .. v)
            end
        elseif tv == "number" then
            if keyLooksLikeImage(k) and v > 1000 and v == math.floor(v) then
                add("rbxassetid://" .. string.format("%d", v))
            end
        elseif tv == "table" then
            collectFromTable(v, add, seen, depth + 1)
        end
    end
end

-- require() with a short time budget so a module that yields can never stall loading.
local function tryRequire(ms: ModuleScript, budget: number): any
    local done, value = false, nil
    task.spawn(function()
        local ok, res = pcall(require, ms)
        if ok then
            value = res
        end
        done = true
    end)
    local t0 = os.clock()
    while not done and os.clock() - t0 < budget do
        task.wait()
    end
    return value
end

local function collectFromConfigs(add: (string) -> ())
    local shared = ReplicatedStorage:FindFirstChild("Shared")
    if not shared then
        return
    end
    local config = shared:FindFirstChild("Config")
    local modules = shared:FindFirstChild("Modules")
    local ordered: { ModuleScript } = {}
    local used: { [Instance]: boolean } = {}
    if config then
        for _, name in ipairs(PRIORITY_CONFIGS) do
            local m = config:FindFirstChild(name)
            if m and m:IsA("ModuleScript") then
                table.insert(ordered, m)
                used[m] = true
            end
        end
        for _, m in ipairs(config:GetChildren()) do
            if m:IsA("ModuleScript") and not used[m] then
                table.insert(ordered, m)
                used[m] = true
            end
        end
    end
    if modules then
        for _, name in ipairs(EXTRA_MODULES) do
            local m = modules:FindFirstChild(name)
            if m and m:IsA("ModuleScript") then
                table.insert(ordered, m)
            end
        end
    end
    local seen = {}
    for _, m in ipairs(ordered) do
        local data = tryRequire(m, 1.5)
        if type(data) == "table" then
            collectFromTable(data, add, seen, 0)
        end
    end
end

local function isOnScreen(inst: Instance): boolean
    local node: Instance? = inst
    while node do
        if node:IsA("GuiObject") and not node.Visible then
            return false
        end
        if node:IsA("LayerCollector") then
            return node.Enabled
        end
        node = node.Parent
    end
    return true
end

local function collectFromGui(playerGui: Instance, excludeName: string, addVisible: (string) -> (), addHidden: (string) -> ())
    for _, gui in ipairs(playerGui:GetChildren()) do
        if gui.Name ~= excludeName then
            for _, d in ipairs(gui:GetDescendants()) do
                local props: { string }? = nil
                if d:IsA("ImageLabel") then
                    props = { "Image" }
                elseif d:IsA("ImageButton") then
                    props = { "Image", "HoverImage", "PressedImage" }
                elseif d:IsA("Decal") then -- includes Texture
                    props = { "Texture" }
                end
                if props then
                    local visible = isOnScreen(d)
                    for _, p in ipairs(props) do
                        local ok, v = pcall(function()
                            return (d :: any)[p]
                        end)
                        local id = ok and normalize(v) or nil
                        if id then
                            if visible and p == "Image" then
                                addVisible(id)
                            else
                                addHidden(id)
                            end
                        end
                    end
                end
            end
        end
    end
end

local function waitForGuiSettle(playerGui: Instance, quiet: number, maxWait: number)
    local lastChange = os.clock()
    local conn = playerGui.ChildAdded:Connect(function()
        lastChange = os.clock()
    end)
    local t0 = os.clock()
    while os.clock() - t0 < maxWait and os.clock() - lastChange < quiet do
        task.wait(0.1)
    end
    conn:Disconnect()
end

function UIAssetPreloader.run(opts: Options?): Result
    local o: any = opts or {}
    local onProgress = o.onProgress
    local gameLoadTimeout = o.gameLoadTimeout or DEFAULTS.gameLoadTimeout
    local settleQuiet = o.settleQuiet or DEFAULTS.settleQuiet
    local settleMax = o.settleMax or DEFAULTS.settleMax
    local preloadTimeout = o.preloadTimeout or DEFAULTS.preloadTimeout
    local batchSize = o.batchSize or DEFAULTS.batchSize
    local excludeGui = o.excludeGui or DEFAULTS.excludeGui

    local player = Players.LocalPlayer
    if RunService:IsStudio() then
        local ov = script:GetAttribute("PreloadTimeoutOverride")
        if player and player:GetAttribute("PreloadTimeoutOverride") ~= nil then
            ov = player:GetAttribute("PreloadTimeoutOverride")
        end
        if type(ov) == "number" and ov >= 0 then
            preloadTimeout = ov
        end
    end

    local function report(a: number, b: number, phase: string)
        if onProgress then
            pcall(onProgress, a, b, phase)
        end
    end

    local tStart = os.clock()

    -- 1) real game load: wait for game.Loaded AND for the engine's asset download
    --    queue (ContentProvider.RequestQueueSize: meshes, textures, sounds of the
    --    map) to drain. Progress = assets finished / most assets seen queued.
    do
        local t0 = os.clock()
        local maxQueue = 0
        local lastDone, lastTotal = -1, -1
        while os.clock() - t0 < gameLoadTimeout do
            local queue = ContentProvider.RequestQueueSize
            if queue > maxQueue then
                maxQueue = queue
            end
            local done = maxQueue - queue
            if done ~= lastDone or maxQueue ~= lastTotal then
                lastDone, lastTotal = done, maxQueue
                report(done, maxQueue, "game")
            end
            if game:IsLoaded() and queue == 0 then
                break
            end
            task.wait(0.1)
        end
        report(maxQueue, maxQueue, "game")
        if player then
            player:SetAttribute("UIPreloadGameAssets", maxQueue)
            player:SetAttribute("UIPreloadGameSeconds", math.floor((os.clock() - t0) * 10 + 0.5) / 10)
        end
    end

    -- 2) PlayerGui settle (runtime-built HUD)
    report(0, 0, "ui")
    local playerGui = player and player:WaitForChild("PlayerGui", 10)
    if playerGui then
        waitForGuiSettle(playerGui, settleQuiet, settleMax)
    end

    local deadline = os.clock() + preloadTimeout

    -- 3) collect ids (visible HUD -> config icons -> hidden UI)
    local seenIds: { [string]: boolean } = {}
    local visibleList: { string } = {}
    local configList: { string } = {}
    local hiddenList: { string } = {}
    local function adder(list: { string })
        return function(id: string)
            if not seenIds[id] then
                seenIds[id] = true
                table.insert(list, id)
            end
        end
    end
    if playerGui then
        collectFromGui(playerGui, excludeGui, adder(visibleList), adder(hiddenList))
    end
    collectFromConfigs(adder(configList))

    local all: { string } = {}
    for _, l in ipairs({ visibleList, configList, hiddenList }) do
        for _, id in ipairs(l) do
            table.insert(all, id)
        end
    end

    local total = #all
    local loaded, failed = 0, 0
    report(0, total, "assets")

    -- 4) preload in batches on a worker thread
    local finished = false
    task.spawn(function()
        local i = 1
        while i <= total do
            -- Plain id strings come back as Failure for images, so preload through
            -- throwaway (unparented) ImageLabels, which fetch them as images.
            local batch = table.create(batchSize)
            for j = i, math.min(i + batchSize - 1, total) do
                local holder = Instance.new("ImageLabel")
                holder.Image = all[j]
                table.insert(batch, holder)
            end
            i += batchSize
            local ok = pcall(function()
                ContentProvider:PreloadAsync(batch, function(_contentId: string, status: Enum.AssetFetchStatus)
                    loaded += 1
                    if status ~= Enum.AssetFetchStatus.Success then
                        failed += 1
                    end
                    report(loaded, total, "assets")
                end)
            end)
            if not ok then
                -- whole batch errored: count it as done (failed) and move on
                local rest = (math.min(i - 1, total)) - loaded
                if rest > 0 then
                    loaded += rest
                    failed += rest
                    report(loaded, total, "assets")
                end
            end
        end
        finished = true
    end)

    -- 5) wait with hard timeout
    while not finished and os.clock() < deadline do
        task.wait(0.1)
    end

    local timedOut = not finished
    if timedOut then
        warn(string.format("[UIAssetPreloader] timeout after %.1fs: %d/%d assets unfinished, letting player in", preloadTimeout, total - loaded, total))
        report(loaded, total, "timeout")
    else
        report(total, total, "done")
    end
    if failed > 0 then
        warn(string.format("[UIAssetPreloader] %d/%d assets failed to load", failed, total))
    end

    return {
        total = total,
        loaded = loaded,
        failed = failed,
        timedOut = timedOut,
        elapsed = os.clock() - tStart,
    }
end

return UIAssetPreloader
