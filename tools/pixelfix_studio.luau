--[[
    pixelfix_studio.luau  [UIAlphaBleed 2026-12-19]
    Run in Roblox Studio (Edit, plugin/Assistant context: execute_luau).

    Studio-side twin of tools/pixelfix_alpha_bleed.py: for each image asset id
      1. AssetService:CreateEditableImageAsync(Content.fromAssetId(id))
      2. alpha-bleed: every alpha==0 pixel gets the average RGB of its already
         known 8-neighbours, growing outward layer by layer from the visible art
         (same as the community "pixelfix"); alpha and visible pixels untouched
      3. skip if the pixels touching the art would not change noticeably
      4. AssetService:CreateAssetAsync(img, Enum.AssetType.Image, ...) -> new id
    Results go to _G.__ALPHA_MAP[oldId] = newId | "skip" | "err:..."

    usage (paste into execute_luau, then call):
      _G.__ALPHA_RUN({ "123", "456" }, budgetSeconds)
]]

local AssetService = game:GetService("AssetService")

local function fixBuffer(buf: buffer, w: number, h: number): (boolean, boolean)
    local n = w * h
    local known = buffer.create(n) -- 1 = has colour
    local holes = 0
    for i = 0, n - 1 do
        if buffer.readu8(buf, i * 4 + 3) > 0 then
            buffer.writeu8(known, i, 1)
        else
            holes += 1
        end
    end
    if holes == 0 or holes == n then
        return false, false
    end
    local orig = buffer.create(n * 4)
    buffer.copy(orig, 0, buf, 0, n * 4)

    -- first layer: unknown pixels with a known neighbour
    local layer = {}
    local queued = buffer.create(n)
    local function pushNeighbours(i: number, list: { number })
        local x, y = i % w, i // w
        for dy = -1, 1 do
            local yy = y + dy
            if yy >= 0 and yy < h then
                for dx = -1, 1 do
                    local xx = x + dx
                    if (dx ~= 0 or dy ~= 0) and xx >= 0 and xx < w then
                        local j = yy * w + xx
                        if buffer.readu8(known, j) == 0 and buffer.readu8(queued, j) == 0 then
                            buffer.writeu8(queued, j, 1)
                            table.insert(list, j)
                        end
                    end
                end
            end
        end
    end
    for i = 0, n - 1 do
        if buffer.readu8(known, i) == 0 then
            local x, y = i % w, i // w
            local touch = false
            for dy = -1, 1 do
                local yy = y + dy
                if yy >= 0 and yy < h then
                    for dx = -1, 1 do
                        local xx = x + dx
                        if xx >= 0 and xx < w and buffer.readu8(known, yy * w + xx) == 1 then
                            touch = true
                        end
                    end
                end
            end
            if touch then
                buffer.writeu8(queued, i, 1)
                table.insert(layer, i)
            end
        end
    end

    local firstLayer = true
    local changedEdge = false
    local ops = 0
    while #layer > 0 do
        local cols = table.create(#layer * 3)
        for k, i in ipairs(layer) do
            local x, y = i % w, i // w
            local r, g, b, c = 0, 0, 0, 0
            for dy = -1, 1 do
                local yy = y + dy
                if yy >= 0 and yy < h then
                    for dx = -1, 1 do
                        local xx = x + dx
                        if xx >= 0 and xx < w then
                            local j = yy * w + xx
                            if buffer.readu8(known, j) == 1 then
                                local o = j * 4
                                r += buffer.readu8(buf, o)
                                g += buffer.readu8(buf, o + 1)
                                b += buffer.readu8(buf, o + 2)
                                c += 1
                            end
                        end
                    end
                end
            end
            cols[k * 3 - 2] = r // c
            cols[k * 3 - 1] = g // c
            cols[k * 3] = b // c
        end
        local nextLayer = {}
        for k, i in ipairs(layer) do
            local o = i * 4
            local r, g, b = cols[k * 3 - 2], cols[k * 3 - 1], cols[k * 3]
            if firstLayer and not changedEdge then
                if math.abs(r - buffer.readu8(orig, o)) > 24 or math.abs(g - buffer.readu8(orig, o + 1)) > 24
                    or math.abs(b - buffer.readu8(orig, o + 2)) > 24 then
                    changedEdge = true
                end
            end
            buffer.writeu8(buf, o, r)
            buffer.writeu8(buf, o + 1, g)
            buffer.writeu8(buf, o + 2, b)
            buffer.writeu8(known, i, 1)
        end
        for _, i in ipairs(layer) do
            pushNeighbours(i, nextLayer)
        end
        firstLayer = false
        layer = nextLayer
        ops += 1
        if ops % 64 == 0 then
            task.wait()
        end
    end
    return true, changedEdge
end

_G.__ALPHA_MAP = _G.__ALPHA_MAP or {}

_G.__ALPHA_RUN = function(ids: { string }, budget: number?)
    local t0 = os.clock()
    local done = 0
    for _, id in ipairs(ids) do
        if _G.__ALPHA_MAP[id] == nil or string.sub(tostring(_G.__ALPHA_MAP[id]), 1, 4) == "err:" then
            if budget and os.clock() - t0 > budget then
                break
            end
            local ok, err = pcall(function()
                local img = AssetService:CreateEditableImageAsync(Content.fromAssetId(tonumber(id) :: number))
                local size = img.Size
                local buf = img:ReadPixelsBuffer(Vector2.zero, size)
                local had, changed = fixBuffer(buf, size.X, size.Y)
                if not (had and changed) then
                    _G.__ALPHA_MAP[id] = "skip"
                    img:Destroy()
                    return
                end
                img:WritePixelsBuffer(Vector2.zero, size, buf)
                local res, newId = AssetService:CreateAssetAsync(img, Enum.AssetType.Image, {
                    Name = "UIAlphaBleed_" .. id,
                    Description = "Alpha-bleed fixed copy of " .. id .. " [UIAlphaBleed 2026-12-19]",
                })
                img:Destroy()
                if res == Enum.CreateAssetResult.Success and newId then
                    _G.__ALPHA_MAP[id] = tostring(newId)
                else
                    _G.__ALPHA_MAP[id] = "err:" .. tostring(res)
                end
            end)
            if not ok then
                _G.__ALPHA_MAP[id] = "err:" .. tostring(err)
            end
            done += 1
            task.wait()
        end
    end
    return done
end

return true
