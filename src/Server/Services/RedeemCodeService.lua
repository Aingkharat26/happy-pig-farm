--[[
    ============================================================
    REDEEM CODE SERVICE  [AdminRedeemCodes 2026-12-18]
    ============================================================
    โค้ดแลกของที่แอดมินสร้างจาก Admin Console (แท็บ REDEEM CODES)
    - เก็บใน DataStore "RedeemCodes_v1" (Studio ใช้ "RedeemCodes_Studio_v1" แยกจากของจริง)
      key ต่อโค้ด = "code_<CODE>" + key รวมรายชื่อ = "__index"
    - ฟิลด์: Code, Rewards {Type=Coins|CandyCanes|Item, ItemId?, Amount}, MaxUses (0 = ไม่จำกัด),
      Uses, StartsAt?, ExpiresAt? (unix), Enabled, CreatedBy/CreatedById/CreatedAt, UpdatedBy/UpdatedAt
    - 1 ผู้เล่นใช้ได้ 1 ครั้ง (PigDataStore Economy.RedeemedCodes เหมือนโค้ดเดิม)
    - จองสิทธิ์ด้วย UpdateAsync ก่อนแจกของ ถ้าแจกไม่สำเร็จจะคืนของ + คืนสิทธิ์
    - cache ใน memory + MessagingService แจ้งทุกเซิร์ฟเวอร์เมื่อแอดมินแก้ไข (และรีเฟรช index ทุก 60 วิ)
    - โค้ดเดิมใน RewardsConfig.Codes ยังใช้ได้ (fallback) และแสดงเป็น "built-in" แบบอ่านอย่างเดียว
    เวลาทั้งหมดที่แอดมินพิมพ์ = เวลาไทย (UTC+7) รูปแบบ DD/MM/YYYY HH:MM
]]

local DataStoreService = game:GetService("DataStoreService")
local MessagingService = game:GetService("MessagingService")
local RunService = game:GetService("RunService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local RewardsConfig = require(Shared.Config.RewardsConfig)
local ItemRegistry = require(Shared.Config.ItemRegistry)
local EconomyService = require(script.Parent.EconomyService)

local Service = {}

local IS_STUDIO = RunService:IsStudio()
local STORE_NAME = if IS_STUDIO then "RedeemCodes_Studio_v1" else "RedeemCodes_v1"
local INDEX_KEY = "__index"
local TOPIC = "AdminRedeemCodes_RaiseAPiggy"
local TZ_OFFSET = 7 * 3600 -- Thai time
local INDEX_REFRESH_SEC = 60
local ENTRY_TTL_SEC = 30
local MAX_REWARD_ROWS = 6
local MAX_COINS = 10_000_000
local MAX_CANDY = 1_000_000
local MAX_ITEM_QTY = 99
local MAX_USES_LIMIT = 1_000_000

Service.Limits = {
	MaxRewardRows = MAX_REWARD_ROWS,
	MaxCoins = MAX_COINS,
	MaxCandyCanes = MAX_CANDY,
	MaxItemQty = MAX_ITEM_QTY,
	MaxUses = MAX_USES_LIMIT,
}

local store: DataStore? = nil
local memoryMode = false -- Studio only: DataStore not reachable -> keep codes in memory (warned)
local memStore: { [string]: any } = {}

local indexSet: { [string]: boolean } = {}
-- built-in RewardsConfig codes deleted by an admin (tombstones in index key .DeletedBuiltIn)
local deletedBuiltIn: { [string]: boolean } = {}
local indexLoadedAt = 0
local entryCache: { [string]: { entry: any, at: number } } = {}
local busyUser: { [number]: boolean } = {}
local started = false

-- ============================================================
-- STORAGE WRAPPERS
-- ============================================================
local function getStore(): DataStore?
	if store then
		return store
	end
	local ok, res = pcall(function()
		return DataStoreService:GetDataStore(STORE_NAME)
	end)
	if ok then
		store = res
	end
	return store
end

local function deepCopy(v: any): any
	if type(v) ~= "table" then
		return v
	end
	local t = {}
	for k, x in pairs(v) do
		t[k] = deepCopy(x)
	end
	return t
end

local function switchToMemory(err: any)
	if IS_STUDIO and not memoryMode then
		memoryMode = true
		warn("[RedeemCodes] DataStore unavailable in Studio, using in-memory codes for this session: " .. tostring(err))
	end
end

local function dsGet(key: string): (boolean, any)
	if memoryMode then
		return true, deepCopy(memStore[key])
	end
	local ds = getStore()
	if not ds then
		switchToMemory("no store")
		return memoryMode, nil
	end
	local ok, res = pcall(function()
		return (ds :: DataStore):GetAsync(key)
	end)
	if not ok then
		warn("[RedeemCodes] GetAsync failed: " .. tostring(res))
		if IS_STUDIO then
			switchToMemory(res)
			return true, deepCopy(memStore[key])
		end
	end
	return ok, if ok then res else nil
end

-- transform returns the new value, or nil to cancel (no write)
local function dsUpdate(key: string, transform: (any) -> any): (boolean, any)
	if memoryMode then
		local newV = transform(deepCopy(memStore[key]))
		if newV ~= nil then
			memStore[key] = deepCopy(newV)
		end
		return true, deepCopy(newV)
	end
	local ds = getStore()
	if not ds then
		return false, "NoStore"
	end
	local ok, res = pcall(function()
		return (ds :: DataStore):UpdateAsync(key, function(old)
			return transform(old)
		end)
	end)
	if not ok then
		warn("[RedeemCodes] UpdateAsync failed: " .. tostring(res))
		if IS_STUDIO then
			switchToMemory(res)
			local newV = transform(deepCopy(memStore[key]))
			if newV ~= nil then
				memStore[key] = deepCopy(newV)
			end
			return true, deepCopy(newV)
		end
	end
	return ok, res
end

local function dsRemove(key: string): boolean
	if memoryMode then
		memStore[key] = nil
		return true
	end
	local ds = getStore()
	if not ds then
		return false
	end
	local ok, err = pcall(function()
		(ds :: DataStore):RemoveAsync(key)
	end)
	if not ok then
		warn("[RedeemCodes] RemoveAsync failed: " .. tostring(err))
	end
	return ok
end

local function codeKey(code: string): string
	return "code_" .. code
end

-- ============================================================
-- HELPERS: CODE / TIME / REWARDS
-- ============================================================
function Service.NormalizeCode(raw: any): string?
	if type(raw) ~= "string" then
		return nil
	end
	local c = string.upper(string.match(raw, "^%s*(.-)%s*$") or "")
	if #c < 3 or #c > 20 or not string.match(c, "^[A-Z0-9]+$") then
		return nil
	end
	return c
end

-- "DD/MM/YYYY HH:MM" (Thai time) -> unix seconds
function Service.ParseThaiTime(text: any): number?
	if type(text) ~= "string" then
		return nil
	end
	local d, m, y, hh, mm = string.match(text, "^%s*(%d%d?)/(%d%d?)/(%d%d%d%d)%s+(%d%d?):(%d%d)%s*$")
	if not d then
		d, m, y = string.match(text, "^%s*(%d%d?)/(%d%d?)/(%d%d%d%d)%s*$")
		hh, mm = "0", "0"
	end
	if not d then
		return nil
	end
	local D, M, Y, H, MI = tonumber(d), tonumber(m), tonumber(y), tonumber(hh), tonumber(mm)
	if not (D and M and Y and H and MI) then
		return nil
	end
	if Y < 2024 or Y > 2100 or M < 1 or M > 12 or D < 1 or D > 31 or H > 23 or MI > 59 then
		return nil
	end
	local ok, dt = pcall(DateTime.fromUniversalTime, Y, M, D, H, MI, 0, 0)
	if not ok then
		return nil
	end
	local back = dt:ToUniversalTime()
	if back.Day ~= D or back.Month ~= M then
		return nil -- e.g. 31/02
	end
	return dt.UnixTimestamp - TZ_OFFSET
end

function Service.FormatThaiTime(unix: number?): string
	if type(unix) ~= "number" then
		return ""
	end
	return DateTime.fromUnixTimestamp(unix + TZ_OFFSET):FormatUniversalTime("DD/MM/YYYY HH:mm", "en-us")
end

local function isAdminItem(it: any): boolean
	return type(it) == "table" and it.Legacy ~= true and it.Removed ~= true and it.Hidden ~= true
end

local function intIn(v: any, lo: number, hi: number): number?
	local n = tonumber(v)
	if not n or n ~= n or n % 1 ~= 0 or n < lo or n > hi then
		return nil
	end
	return n
end

-- returns cleaned rewards list or nil, errorText
local function validateRewards(rows: any): ({ any }?, string?)
	if type(rows) ~= "table" or #rows == 0 then
		return nil, "ต้องมีของรางวัลอย่างน้อย 1 อย่าง"
	end
	if #rows > MAX_REWARD_ROWS then
		return nil, ("ของรางวัลได้สูงสุด %d แถว"):format(MAX_REWARD_ROWS)
	end
	local coins, candy = 0, 0
	local items: { [string]: number } = {}
	local itemOrder: { string } = {}
	for i, r in ipairs(rows) do
		if type(r) ~= "table" then
			return nil, ("แถวที่ %d ไม่ถูกต้อง"):format(i)
		end
		if r.Type == "Coins" then
			local n = intIn(r.Amount, 1, MAX_COINS)
			if not n then
				return nil, ("แถวที่ %d: เหรียญต้องเป็นจำนวนเต็ม 1-%d"):format(i, MAX_COINS)
			end
			coins += n
		elseif r.Type == "CandyCanes" then
			local n = intIn(r.Amount, 1, MAX_CANDY)
			if not n then
				return nil, ("แถวที่ %d: Candy Canes ต้องเป็นจำนวนเต็ม 1-%d"):format(i, MAX_CANDY)
			end
			candy += n
		elseif r.Type == "Item" then
			local id = r.ItemId
			if type(id) ~= "string" or not isAdminItem(ItemRegistry[id]) then
				return nil, ("แถวที่ %d: ไอเทม %s ใช้ไม่ได้ (ไม่มี/ถูกลบออกจากเกม)"):format(i, tostring(id))
			end
			local n = intIn(r.Amount, 1, MAX_ITEM_QTY)
			if not n then
				return nil, ("แถวที่ %d: จำนวนไอเทมต้องเป็น 1-%d"):format(i, MAX_ITEM_QTY)
			end
			if not items[id] then
				table.insert(itemOrder, id)
			end
			items[id] = math.min(MAX_ITEM_QTY, (items[id] or 0) + n)
		else
			return nil, ("แถวที่ %d: ชนิดรางวัลไม่ถูกต้อง"):format(i)
		end
	end
	local out = {}
	if coins > 0 then
		table.insert(out, { Type = "Coins", Amount = math.min(coins, MAX_COINS) })
	end
	if candy > 0 then
		table.insert(out, { Type = "CandyCanes", Amount = math.min(candy, MAX_CANDY) })
	end
	for _, id in ipairs(itemOrder) do
		table.insert(out, { Type = "Item", ItemId = id, Amount = items[id] })
	end
	return out, nil
end

local function fmtInt(n: number): string
	local s = tostring(math.floor(n))
	local k
	repeat
		s, k = string.gsub(s, "^(-?%d+)(%d%d%d)", "%1,%2")
	until k == 0
	return s
end

function Service.DescribeRewards(rewards: { any }): (string, string)
	local th, en = {}, {}
	for _, r in ipairs(rewards or {}) do
		if r.Type == "Coins" then
			table.insert(th, "+" .. fmtInt(r.Amount) .. " เหรียญ")
			table.insert(en, "+" .. fmtInt(r.Amount) .. " Coins")
		elseif r.Type == "CandyCanes" then
			table.insert(th, "+" .. fmtInt(r.Amount) .. " Candy Canes")
			table.insert(en, "+" .. fmtInt(r.Amount) .. " Candy Canes")
		elseif r.Type == "Item" then
			local it = ItemRegistry[r.ItemId]
			local nTH = if type(it) == "table" then tostring(it.TH or it.Name or r.ItemId) else tostring(r.ItemId)
			local nEN = if type(it) == "table" then tostring(it.Name or r.ItemId) else tostring(r.ItemId)
			table.insert(th, nTH .. " ×" .. r.Amount)
			table.insert(en, nEN .. " ×" .. r.Amount)
		end
	end
	return table.concat(th, ", "), table.concat(en, ", ")
end

-- active | disabled | scheduled | expired | usedup
function Service.StatusOf(entry: any, now: number?): string
	local t = now or os.time()
	if entry.Enabled == false then
		return "disabled"
	end
	if type(entry.StartsAt) == "number" and t < entry.StartsAt then
		return "scheduled"
	end
	if type(entry.ExpiresAt) == "number" and t >= entry.ExpiresAt then
		return "expired"
	end
	if (tonumber(entry.MaxUses) or 0) > 0 and (tonumber(entry.Uses) or 0) >= entry.MaxUses then
		return "usedup"
	end
	return "active"
end

local STATUS_ERROR = {
	disabled = "CodeDisabled",
	scheduled = "CodeNotStarted",
	expired = "CodeExpired",
	usedup = "CodeUsedUp",
}

-- ============================================================
-- INDEX + CACHE
-- ============================================================
local function loadIndex(force: boolean?): boolean
	if not force and os.clock() - indexLoadedAt < INDEX_REFRESH_SEC and indexLoadedAt > 0 then
		return true
	end
	local ok, idx = dsGet(INDEX_KEY)
	if not ok then
		return false
	end
	local set = {}
	if type(idx) == "table" and type(idx.Codes) == "table" then
		for code, v in pairs(idx.Codes) do
			if v == true and type(code) == "string" then
				set[code] = true
			end
		end
	end
	local dead = {}
	if type(idx) == "table" and type(idx.DeletedBuiltIn) == "table" then
		for code, v in pairs(idx.DeletedBuiltIn) do
			if v == true and type(code) == "string" then
				dead[code] = true
			end
		end
	end
	indexSet = set
	deletedBuiltIn = dead
	indexLoadedAt = os.clock()
	return true
end

local function setBuiltInDeleted(code: string, deleted: boolean): boolean
	local ok = dsUpdate(INDEX_KEY, function(old)
		local v = if type(old) == "table" then old else {}
		if type(v.Codes) ~= "table" then
			v.Codes = {}
		end
		if type(v.DeletedBuiltIn) ~= "table" then
			v.DeletedBuiltIn = {}
		end
		v.DeletedBuiltIn[code] = if deleted then true else nil
		v.UpdatedAt = os.time()
		return v
	end)
	if ok then
		deletedBuiltIn[code] = if deleted then true else nil
	end
	return ok
end

function Service.IsBuiltInDeleted(code: string): boolean
	loadIndex(false)
	return deletedBuiltIn[code] == true
end

local function setIndex(code: string, present: boolean): boolean
	local ok = dsUpdate(INDEX_KEY, function(old)
		local v = if type(old) == "table" then old else {}
		if type(v.Codes) ~= "table" then
			v.Codes = {}
		end
		v.Codes[code] = if present then true else nil
		v.UpdatedAt = os.time()
		return v
	end)
	if ok then
		indexSet[code] = if present then true else nil
	end
	return ok
end

local function getEntry(code: string, fresh: boolean?): any
	loadIndex(false)
	if not indexSet[code] then
		return nil
	end
	local c = entryCache[code]
	if c and not fresh and os.clock() - c.at < ENTRY_TTL_SEC then
		return c.entry
	end
	local ok, entry = dsGet(codeKey(code))
	if not ok then
		return if c then c.entry else nil
	end
	if type(entry) ~= "table" then
		entryCache[code] = nil
		return nil
	end
	entryCache[code] = { entry = entry, at = os.clock() }
	return entry
end

local function notifyChanged(code: string)
	if memoryMode then
		return
	end
	task.spawn(function()
		pcall(function()
			MessagingService:PublishAsync(TOPIC, { Code = code, JobId = game.JobId })
		end)
	end)
end

function Service.Exists(code: string): boolean
	return getEntry(code) ~= nil
end

-- ============================================================
-- GRANT (with rollback)
-- ============================================================
local function grantRewards(player: Player, rewards: { any }): (boolean, string?)
	local done = {}
	local failed: string? = nil
	for _, r in ipairs(rewards) do
		local ok = false
		if r.Type == "Coins" then
			ok = EconomyService.AddCoins(player, r.Amount) == true
		elseif r.Type == "CandyCanes" then
			ok = EconomyService.AddCandyCanes(player, r.Amount) == true
		elseif r.Type == "Item" then
			ok = ItemRegistry[r.ItemId] ~= nil and EconomyService.AddItem(player, r.ItemId, r.Amount) == true
		end
		if not ok then
			failed = (r.Type == "Item" and r.ItemId) or r.Type
			break
		end
		table.insert(done, r)
	end
	if failed then
		for _, r in ipairs(done) do
			pcall(function()
				if r.Type == "Coins" then
					EconomyService.RemoveCoins(player, r.Amount)
				elseif r.Type == "CandyCanes" then
					EconomyService.RemoveCandyCanes(player, r.Amount)
				elseif r.Type == "Item" then
					EconomyService.RemoveItem(player, r.ItemId, r.Amount)
				end
			end)
		end
		return false, failed
	end
	return true, nil
end

-- ============================================================
-- REDEEM (called by RewardsAndAdminService)
-- returns handled, ok, result
--   handled = false -> no admin code with this name, caller falls back to RewardsConfig
-- ============================================================
function Service.TryRedeem(player: Player, rawCode: string, saved: { [string]: any }): (boolean, boolean?, any)
	local code = Service.NormalizeCode(rawCode)
	if not code then
		return false
	end
	local entry = getEntry(code)
	if not entry then
		-- a built-in code the admins deleted: reject instead of falling back to RewardsConfig
		if RewardsConfig.Codes[code] and deletedBuiltIn[code] then
			return true, false, "CodeInvalid"
		end
		return false
	end
	if saved[code] then
		return true, false, "CodeAlreadyUsed"
	end
	local st = Service.StatusOf(entry)
	if st ~= "active" then
		-- cached copy may be stale (e.g. re-enabled on another server): re-read once
		entry = getEntry(code, true)
		if not entry then
			return false
		end
		st = Service.StatusOf(entry)
		if st ~= "active" then
			return true, false, STATUS_ERROR[st] or "CodeInvalid"
		end
	end
	local uid = player.UserId
	if busyUser[uid] then
		return true, false, "Wait"
	end
	busyUser[uid] = true

	-- 1) reserve one use atomically
	local reason: string? = nil
	local okRes, newEntry = dsUpdate(codeKey(code), function(old)
		if type(old) ~= "table" then
			reason = "CodeInvalid"
			return nil
		end
		local s = Service.StatusOf(old)
		if s ~= "active" then
			reason = STATUS_ERROR[s] or "CodeInvalid"
			return nil
		end
		old.Uses = (tonumber(old.Uses) or 0) + 1
		reason = nil
		return old
	end)
	if not okRes then
		busyUser[uid] = nil
		return true, false, "Unavailable"
	end
	if reason or type(newEntry) ~= "table" then
		busyUser[uid] = nil
		entryCache[code] = nil
		return true, false, reason or "CodeInvalid"
	end
	entryCache[code] = { entry = newEntry, at = os.clock() }

	-- 2) mark + grant; roll everything back on failure
	saved[code] = os.time()
	local okGrant, failedPart = grantRewards(player, newEntry.Rewards or {})
	if not okGrant then
		saved[code] = nil
		local okBack, backEntry = dsUpdate(codeKey(code), function(old)
			if type(old) ~= "table" then
				return nil
			end
			old.Uses = math.max(0, (tonumber(old.Uses) or 1) - 1)
			return old
		end)
		if okBack and type(backEntry) == "table" then
			entryCache[code] = { entry = backEntry, at = os.clock() }
		else
			entryCache[code] = nil
			warn(("[RedeemCodes] rollback of use for %s failed (player %d)"):format(code, uid))
		end
		busyUser[uid] = nil
		warn(("[RedeemCodes] grant failed for %s -> %s (%s), rolled back"):format(code, player.Name, tostring(failedPart)))
		return true, false, "CodeRewardFailed"
	end
	busyUser[uid] = nil
	local dTH, dEN = Service.DescribeRewards(newEntry.Rewards or {})
	print(("[RedeemCodes] %s redeemed %s (%d/%s)"):format(player.Name, code, newEntry.Uses or 0, if (newEntry.MaxUses or 0) > 0 then tostring(newEntry.MaxUses) else "inf"))
	return true, true, { Code = code, DescTH = dTH, DescEN = dEN }
end

-- ============================================================
-- ADMIN ACTIONS (caller already checked AdminConfig.IsAdmin)
-- ============================================================
local function publicEntry(e: any, now: number): any
	local dTH, dEN = Service.DescribeRewards(e.Rewards or {})
	return {
		Code = e.Code,
		Rewards = deepCopy(e.Rewards or {}),
		MaxUses = tonumber(e.MaxUses) or 0,
		Uses = tonumber(e.Uses) or 0,
		StartsAt = e.StartsAt,
		ExpiresAt = e.ExpiresAt,
		StartsText = Service.FormatThaiTime(e.StartsAt),
		ExpiresText = Service.FormatThaiTime(e.ExpiresAt),
		Enabled = e.Enabled ~= false,
		Status = Service.StatusOf(e, now),
		CreatedBy = e.CreatedBy,
		CreatedAtText = Service.FormatThaiTime(e.CreatedAt),
		UpdatedBy = e.UpdatedBy,
		UpdatedAtText = Service.FormatThaiTime(e.UpdatedAt),
		DescTH = dTH,
		DescEN = dEN,
	}
end

local function builtInList(): { any }
	local out = {}
	for code, spec in pairs(RewardsConfig.Codes) do
		if deletedBuiltIn[code] then
			continue
		end
		local rewards = {}
		if (spec.Coins or 0) > 0 then
			table.insert(rewards, { Type = "Coins", Amount = spec.Coins })
		end
		local ids = {}
		for id in pairs(spec.Items or {}) do
			table.insert(ids, id)
		end
		table.sort(ids)
		for _, id in ipairs(ids) do
			table.insert(rewards, { Type = "Item", ItemId = id, Amount = spec.Items[id] })
		end
		table.insert(out, {
			Code = code,
			Rewards = rewards,
			Status = "builtin",
			BuiltIn = true,
			Overridden = indexSet[code] == true,
			DescTH = spec.DescTH,
			DescEN = spec.DescEN,
		})
	end
	table.sort(out, function(a, b)
		return a.Code < b.Code
	end)
	return out
end

function Service.List(): (boolean, any)
	if not loadIndex(true) then
		return false, "โหลดรายการโค้ดไม่สำเร็จ (DataStore)"
	end
	local now = os.time()
	local codes = {}
	local names = {}
	for code in pairs(indexSet) do
		table.insert(names, code)
	end
	table.sort(names)
	for _, code in ipairs(names) do
		local e = getEntry(code, true)
		if e then
			table.insert(codes, publicEntry(e, now))
		end
	end
	local dead = {}
	for code in pairs(deletedBuiltIn) do
		if RewardsConfig.Codes[code] then
			table.insert(dead, code)
		end
	end
	table.sort(dead)
	return true, {
		Codes = codes,
		BuiltIn = builtInList(),
		DeletedBuiltIn = dead,
		Now = now,
		NowText = Service.FormatThaiTime(now),
		StoreName = STORE_NAME,
		MemoryMode = memoryMode,
		Limits = Service.Limits,
	}
end

-- data = { Code, Rewards, MaxUses, StartsText?, ExpiresText?, NoExpiry, Enabled }
local function buildFields(data: any): (any?, string?)
	if type(data) ~= "table" then
		return nil, "ข้อมูลไม่ถูกต้อง"
	end
	local code = Service.NormalizeCode(data.Code)
	if not code then
		return nil, "โค้ดต้องเป็น A-Z / 0-9 ยาว 3-20 ตัว"
	end
	local rewards, rErr = validateRewards(data.Rewards)
	if not rewards then
		return nil, rErr
	end
	local maxUses = intIn(data.MaxUses or 0, 0, MAX_USES_LIMIT)
	if not maxUses then
		return nil, ("จำนวนครั้งสูงสุดต้องเป็น 0-%d (0 = ไม่จำกัด)"):format(MAX_USES_LIMIT)
	end
	local startsAt: number? = nil
	if type(data.StartsText) == "string" and string.match(data.StartsText, "%S") then
		startsAt = Service.ParseThaiTime(data.StartsText)
		if not startsAt then
			return nil, "วันเริ่มไม่ถูกต้อง (DD/MM/YYYY HH:MM เวลาไทย)"
		end
	end
	local expiresAt: number? = nil
	if data.NoExpiry ~= true then
		if type(data.ExpiresText) ~= "string" or not string.match(data.ExpiresText, "%S") then
			return nil, "กรุณาใส่วันหมดอายุ หรือเลือก ไม่มีวันหมดอายุ"
		end
		expiresAt = Service.ParseThaiTime(data.ExpiresText)
		if not expiresAt then
			return nil, "วันหมดอายุไม่ถูกต้อง (DD/MM/YYYY HH:MM เวลาไทย)"
		end
	end
	if startsAt and expiresAt and expiresAt <= startsAt then
		return nil, "วันหมดอายุต้องอยู่หลังวันเริ่ม"
	end
	return {
		Code = code,
		Rewards = rewards,
		MaxUses = maxUses,
		StartsAt = startsAt,
		ExpiresAt = expiresAt,
		Enabled = data.Enabled ~= false,
	}, nil
end

function Service.Create(admin: Player, data: any): (boolean, string)
	local f, err = buildFields(data)
	if not f then
		return false, err or "Invalid"
	end
	local now = os.time()
	local exists = false
	local ok, saved = dsUpdate(codeKey(f.Code), function(old)
		if type(old) == "table" then
			exists = true
			return nil
		end
		exists = false
		return {
			Code = f.Code,
			Rewards = f.Rewards,
			MaxUses = f.MaxUses,
			Uses = 0,
			StartsAt = f.StartsAt,
			ExpiresAt = f.ExpiresAt,
			Enabled = f.Enabled,
			CreatedBy = admin.Name,
			CreatedById = admin.UserId,
			CreatedAt = now,
			UpdatedBy = admin.Name,
			UpdatedAt = now,
			V = 1,
		}
	end)
	if not ok then
		return false, "บันทึกไม่สำเร็จ (DataStore) ลองใหม่อีกครั้ง"
	end
	if exists then
		return false, ("โค้ด %s มีอยู่แล้ว — เลือกจากรายการเพื่อแก้ไข"):format(f.Code)
	end
	if not setIndex(f.Code, true) then
		warn("[RedeemCodes] index update failed for " .. f.Code)
	end
	entryCache[f.Code] = { entry = saved, at = os.clock() }
	notifyChanged(f.Code)
	print(("[RedeemCodes] %s created %s"):format(admin.Name, f.Code))
	local shadow = if RewardsConfig.Codes[f.Code] then " (แทนโค้ด built-in)" else ""
	return true, ("สร้างโค้ด %s แล้ว%s"):format(f.Code, shadow)
end

function Service.Update(admin: Player, data: any): (boolean, string)
	local f, err = buildFields(data)
	if not f then
		return false, err or "Invalid"
	end
	local missing = false
	local ok, saved = dsUpdate(codeKey(f.Code), function(old)
		if type(old) ~= "table" then
			missing = true
			return nil
		end
		missing = false
		old.Rewards = f.Rewards
		old.MaxUses = f.MaxUses
		old.StartsAt = f.StartsAt
		old.ExpiresAt = f.ExpiresAt
		old.Enabled = f.Enabled
		old.UpdatedBy = admin.Name
		old.UpdatedAt = os.time()
		return old
	end)
	if not ok then
		return false, "บันทึกไม่สำเร็จ (DataStore) ลองใหม่อีกครั้ง"
	end
	if missing then
		return false, ("ไม่พบโค้ด %s (อาจถูกลบไปแล้ว)"):format(f.Code)
	end
	entryCache[f.Code] = { entry = saved, at = os.clock() }
	notifyChanged(f.Code)
	print(("[RedeemCodes] %s updated %s"):format(admin.Name, f.Code))
	return true, ("บันทึกโค้ด %s แล้ว"):format(f.Code)
end

function Service.SetEnabled(admin: Player, data: any): (boolean, string)
	local code = Service.NormalizeCode(type(data) == "table" and data.Code or data)
	if not code then
		return false, "โค้ดไม่ถูกต้อง"
	end
	local want = type(data) == "table" and data.Enabled == true
	local missing = false
	local ok, saved = dsUpdate(codeKey(code), function(old)
		if type(old) ~= "table" then
			missing = true
			return nil
		end
		missing = false
		old.Enabled = want
		old.UpdatedBy = admin.Name
		old.UpdatedAt = os.time()
		return old
	end)
	if not ok then
		return false, "บันทึกไม่สำเร็จ (DataStore)"
	end
	if missing then
		return false, ("ไม่พบโค้ด %s"):format(code)
	end
	entryCache[code] = { entry = saved, at = os.clock() }
	notifyChanged(code)
	print(("[RedeemCodes] %s %s %s"):format(admin.Name, if want then "enabled" else "disabled", code))
	return true, ("%s โค้ด %s แล้ว"):format(if want then "เปิดใช้" else "ปิดใช้", code)
end

function Service.Delete(admin: Player, data: any): (boolean, string)
	local code = Service.NormalizeCode(type(data) == "table" and data.Code or data)
	if not code then
		return false, "โค้ดไม่ถูกต้อง"
	end
	-- built-in RewardsConfig code -> tombstone (redeem rejects it on every server)
	if type(data) == "table" and data.BuiltIn == true then
		if not RewardsConfig.Codes[code] then
			return false, ("%s ไม่ใช่โค้ด built-in"):format(code)
		end
		if not setBuiltInDeleted(code, true) then
			return false, "ลบไม่สำเร็จ (DataStore)"
		end
		notifyChanged(code)
		print(("[RedeemCodes] %s deleted built-in %s (tombstone)"):format(admin.Name, code))
		return true, ("ลบโค้ด built-in %s แล้ว (กู้คืนได้จากรายการ DELETED)"):format(code)
	end
	if not dsRemove(codeKey(code)) then
		return false, "ลบไม่สำเร็จ (DataStore)"
	end
	setIndex(code, false)
	entryCache[code] = nil
	notifyChanged(code)
	print(("[RedeemCodes] %s deleted %s"):format(admin.Name, code))
	local back = if RewardsConfig.Codes[code] then " (กลับไปใช้โค้ด built-in เดิม)" else ""
	return true, ("ลบโค้ด %s แล้ว%s"):format(code, back)
end

function Service.RestoreBuiltIn(admin: Player, data: any): (boolean, string)
	local code = Service.NormalizeCode(type(data) == "table" and data.Code or data)
	if not code or not RewardsConfig.Codes[code] then
		return false, "ไม่พบโค้ด built-in นี้"
	end
	if not setBuiltInDeleted(code, false) then
		return false, "กู้คืนไม่สำเร็จ (DataStore)"
	end
	notifyChanged(code)
	print(("[RedeemCodes] %s restored built-in %s"):format(admin.Name, code))
	return true, ("กู้คืนโค้ด built-in %s แล้ว"):format(code)
end

-- ============================================================
-- START: subscribe for cross-server invalidation
-- ============================================================
function Service.Start()
	if started then
		return
	end
	started = true
	task.spawn(function()
		loadIndex(true)
	end)
	task.spawn(function()
		for attempt = 1, 3 do
			local ok, err = pcall(function()
				MessagingService:SubscribeAsync(TOPIC, function(message)
					local d = message and message.Data
					if type(d) == "table" and type(d.Code) == "string" then
						entryCache[d.Code] = nil
						indexLoadedAt = 0 -- reload index on next lookup
					end
				end)
			end)
			if ok then
				return
			end
			warn(("[RedeemCodes] SubscribeAsync failed (%d/3): %s"):format(attempt, tostring(err)))
			task.wait(5 * attempt)
		end
	end)
end

return Service
