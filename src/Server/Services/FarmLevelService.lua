--!strict
--[[ [FarmLevel 2026-12-15] FarmLevelService — เลเวลฟาร์มของผู้เล่น (EXP bar)
  - เซฟใน PigDataStore Economy: FarmExpLevel (1..MaxLevel), FarmExp (EXP ภายในเลเวล), FarmExpTotal (สะสมทั้งหมด)
    เซฟเก่าไม่มีช่องนี้ → เริ่ม Lv1 / 0 EXP. (ไม่เกี่ยวกับ Economy.FarmLevel = ระดับอัปเกรดฟาร์ม 1-5)
  - Attribute บนผู้เล่น: FarmExpLevel, FarmExp, FarmExpToNext, FarmExpTotal
  - FarmLevelService.AddExp(player, amount?, sourceKey, pigId?) → (gained, reason?)
      amount = nil → ใช้ FarmLevelConfig.Sources[sourceKey].Exp
      กันสแปม: PerPigCooldown (หมูตัวเดิม+action เดิม), PlayerCooldown, เพดานรายวัน DailyCareCap (Store.Daily.FarmExpCare)
  - Remote: ReplicatedStorage.Remotes.FarmLevelEvent  FireClient("Exp", info) / FireClient("LevelUp", info)
  - อาบน้ำ: ฟัง PigShower.OnPigCleaned เอง (ไม่ต้องแก้ PigShower)
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Config = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"):WaitForChild("FarmLevelConfig"))
local PigDataStore = require(script.Parent.Parent.Data.PigDataStore)
local EconomyService = require(script.Parent.EconomyService)

local FarmLevelService = {}
local started = false
local remote: RemoteEvent? = nil
local cooldowns: { [Player]: { [string]: number } } = {}

local function sanitize(econ: any)
	local lv = econ.FarmExpLevel
	if type(lv) ~= "number" or lv ~= lv or lv % 1 ~= 0 or lv < 1 then lv = 1 end
	lv = math.min(lv, Config.MaxLevel)
	local xp = econ.FarmExp
	if type(xp) ~= "number" or xp ~= xp or xp < 0 then xp = 0 end
	xp = math.floor(xp)
	local need = Config.ExpToNext(lv)
	if lv >= Config.MaxLevel then xp = 0 elseif xp >= need then xp = need - 1 end
	local total = econ.FarmExpTotal
	if type(total) ~= "number" or total ~= total or total < 0 then total = 0 end
	econ.FarmExpLevel, econ.FarmExp, econ.FarmExpTotal = lv, xp, math.floor(total)
end

local function publish(player: Player, econ: any)
	player:SetAttribute("FarmExpLevel", econ.FarmExpLevel)
	player:SetAttribute("FarmExp", econ.FarmExp)
	player:SetAttribute("FarmExpToNext", Config.ExpToNext(econ.FarmExpLevel))
	player:SetAttribute("FarmExpTotal", econ.FarmExpTotal)
end

local function getRemote(): RemoteEvent
	if remote and remote.Parent then return remote end
	local folder = ReplicatedStorage:FindFirstChild("Remotes")
	if not folder then
		folder = Instance.new("Folder")
		folder.Name = "Remotes"
		folder.Parent = ReplicatedStorage
	end
	local r = folder:FindFirstChild("FarmLevelEvent")
	if not r then
		r = Instance.new("RemoteEvent")
		r.Name = "FarmLevelEvent"
		r.Parent = folder
	end
	remote = r :: RemoteEvent
	return remote :: RemoteEvent
end

local function mail(player: Player, level: number, rewards: any)
	local ok, MailService = pcall(require, script.Parent.MailService)
	if ok and MailService then
		pcall(MailService.SendMail, player, {
			Kind = "System", SenderName = "Happy Pig Valley",
			TitleTH = ("รางวัลเลเวลฟาร์ม Lv.%d"):format(level), TitleEN = ("Farm Level %d Reward"):format(level),
			BodyTH = "กระเป๋าเต็ม ส่งรางวัลเลเวลมาทางจดหมาย", BodyEN = "Bag full - level reward sent by mail",
			Rewards = rewards,
		})
	end
end

local function grantReward(player: Player, level: number)
	local reward = Config.RewardFor(level)
	local leftover: any = {}
	local leftCoins = 0
	if reward.Coins > 0 then
		local ok, res = pcall(EconomyService.AddCoins, player, reward.Coins)
		if not ok or not res then leftCoins = reward.Coins end
	end
	if reward.Items then
		for itemId, qty in pairs(reward.Items) do
			local ok, res = pcall(EconomyService.AddItem, player, itemId, qty)
			if not ok or not res then leftover[itemId] = qty end
		end
	end
	if leftCoins > 0 or next(leftover) then
		mail(player, level, { Coins = if leftCoins > 0 then leftCoins else nil, Items = if next(leftover) then leftover else nil })
	end
	return reward
end

local function addExp(player: Player, amount: number?, sourceKey: string, pigId: string?): (number, string?)
	if typeof(player) ~= "Instance" or not player:IsA("Player") or player.Parent ~= Players then return 0, "Invalid" end
	local src = Config.Sources[sourceKey]
	if not src then return 0, "Invalid" end
	local gain = math.floor(tonumber(amount) or src.Exp or 0)
	if gain <= 0 then return 0, "Zero" end
	local econ = PigDataStore.Economy(player)
	if not econ then return 0, "Unavailable" end
	sanitize(econ)
	if econ.FarmExpLevel >= Config.MaxLevel then return 0, "MaxLevel" end

	-- anti-spam cooldowns (ใน session, ไม่ต้องเซฟ)
	local now = os.clock()
	local cd = cooldowns[player]
	if not cd then cd = {}; cooldowns[player] = cd end
	local pigKey = if pigId and src.PerPigCooldown then sourceKey .. ":" .. tostring(pigId) else nil
	if pigKey and now < (cd[pigKey] or -math.huge) then return 0, "Cooldown" end
	if src.PlayerCooldown and now < (cd[sourceKey] or -math.huge) then return 0, "Cooldown" end

	-- เพดานรายวันของ action เล็ก ๆ
	if src.Daily then
		local daily = PigDataStore.Daily(player)
		if not daily then return 0, "Unavailable" end
		local used = tonumber(daily.FarmExpCare) or 0
		local room = Config.DailyCareCap - used
		if room <= 0 then return 0, "DailyCap" end
		gain = math.min(gain, room)
		daily.FarmExpCare = used + gain
	end
	if pigKey then cd[pigKey] = now + src.PerPigCooldown end
	if src.PlayerCooldown then cd[sourceKey] = now + src.PlayerCooldown end

	econ.FarmExp += gain
	econ.FarmExpTotal += gain
	local ups = {}
	while econ.FarmExpLevel < Config.MaxLevel do
		local need = Config.ExpToNext(econ.FarmExpLevel)
		if econ.FarmExp < need then break end
		econ.FarmExp -= need
		econ.FarmExpLevel += 1
		table.insert(ups, econ.FarmExpLevel)
	end
	if econ.FarmExpLevel >= Config.MaxLevel then econ.FarmExp = 0 end
	publish(player, econ)

	local r = getRemote()
	r:FireClient(player, "Exp", {
		Amount = gain, Source = sourceKey, Icon = src.Icon,
		Level = econ.FarmExpLevel, Exp = econ.FarmExp, ToNext = Config.ExpToNext(econ.FarmExpLevel),
	})
	for _, lv in ipairs(ups) do
		local reward = grantReward(player, lv)
		local title = Config.TitleFor(lv)
		r:FireClient(player, "LevelUp", {
			Level = lv, Coins = reward.Coins, Items = reward.Items,
			TitleTH = title.TH, TitleEN = title.EN, NewTitle = title.Level == lv,
		})
	end
	return gain, nil
end

function FarmLevelService.AddExp(player: Player, amount: number?, sourceKey: string, pigId: string?): (number, string?)
	local ok, gained, reason = pcall(addExp, player, amount, sourceKey, pigId)
	if not ok then
		warn("[FarmLevelService] AddExp failed:", gained)
		return 0, "Error"
	end
	return gained, reason
end

-- อ่านค่า (ใช้ในเทส / แอดมิน)
function FarmLevelService.Get(player: Player)
	local econ = PigDataStore.Economy(player)
	if not econ then return nil end
	sanitize(econ)
	return { Level = econ.FarmExpLevel, Exp = econ.FarmExp, ToNext = Config.ExpToNext(econ.FarmExpLevel), Total = econ.FarmExpTotal }
end

-- ตั้งเลเวลตรง ๆ (สำหรับแอดมิน/เทส: ไม่ให้รางวัลเลเวลที่ข้ามไป)
function FarmLevelService.SetLevel(player: Player, level: number, exp: number?): boolean
	local econ = PigDataStore.Economy(player)
	if not econ or type(level) ~= "number" then return false end
	econ.FarmExpLevel = math.clamp(math.floor(level), 1, Config.MaxLevel)
	econ.FarmExp = math.max(0, math.floor(tonumber(exp) or 0))
	sanitize(econ)
	publish(player, econ)
	return true
end

-- ตั้ง attribute หลัง session โหลด (เรียกซ้ำได้)
function FarmLevelService.Sync(player: Player): boolean
	local econ = PigDataStore.Economy(player)
	if not econ then return false end
	sanitize(econ)
	publish(player, econ)
	return true
end

local function watchPlayer(player: Player)
	task.spawn(function()
		for _ = 1, 240 do
			if player.Parent ~= Players then return end
			if FarmLevelService.Sync(player) then return end
			task.wait(1)
		end
	end)
end

function FarmLevelService.Start()
	if started then return end
	started = true
	getRemote()
	Players.PlayerAdded:Connect(watchPlayer)
	for _, p in ipairs(Players:GetPlayers()) do watchPlayer(p) end
	Players.PlayerRemoving:Connect(function(p) cooldowns[p] = nil end)
	-- อาบน้ำ: หมูสะอาด 1 ตัว = EXP (หมูตัวเดิมมี cooldown)
	local ok, Shower = pcall(require, script.Parent.Parent.Pigs.PigShower)
	if ok and Shower and Shower.OnPigCleaned then
		Shower.OnPigCleaned:Connect(function(_stationId, pigId, ownerUserId)
			local owner = Players:GetPlayerByUserId(ownerUserId)
			if owner then FarmLevelService.AddExp(owner, nil, "Bath", pigId) end
		end)
	else
		warn("[FarmLevelService] PigShower hook unavailable")
	end
end

return FarmLevelService
