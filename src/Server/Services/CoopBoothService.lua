--!strict
--[[ [CoopBooth 2026-12-15] Co-op Breeding Booth — ซุ้มยืมพ่อแม่พันธุ์ (สเปก: docs/specs/Co-op_Breeding_Booth.md)

  Host  : ตั้งหมูโตเต็มวัย 1 ตัวที่ซุ้มหน้าฟาร์ม (หมูถูกล็อกด้วย PigLocks) ตั้ง Host Fee 0..เพดาน
  Guest : จ่าย System Fee + Host Fee (+น้ำยายีนถ้าเลือก) ได้ลูกหมู 1 ตัวเข้าคอกทันที
  ยีน   : avg = (Guest + Host x0.8) / 2  -> BreedingLogic.RollFromScore / GetChancesFromScore
  เงิน   : Host ได้ floor(HostFee x 0.9); System Fee + ภาษีหายจากเกม
  กันโกง : Stamina 5 (ผูก HostUserId, +1/600s), Guest->Host cooldown 900s, เก็บทั้ง memory + Economy.CoopBooth (เซฟ)
           per-booth mutex (IsBusy) + RequestId cache + Revision + ระยะ + rate limit
  Remotes: ReplicatedStorage.Remotes.CoopBooth.{GetBoothInfo, OpenBooth, CloseBooth, GetCoopChances, RequestCoopBreed} (RemoteFunction)
           + {BoothUpdated, CoopBreedResult} (RemoteEvent)
  ข้อมูลเซฟ (Economy.CoopBooth): HomeBreeds, Popularity, Milestones, SignTier, Title, Stamina, StaminaAt,
           GuestCD {[hostUserId]=os.time}, PendingIncome
]]
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local CollectionService = game:GetService("CollectionService")
local Debris = game:GetService("Debris")

local Shared = ReplicatedStorage.Shared
local Config = require(Shared.Config.CoopBoothConfig)
local BreedConfig = require(Shared.Config.PigBreedingConfig)
local Registry = require(Shared.Config.PigBreedRegistry)
local RarityColors = require(Shared.Config.PigRarityConfig)
local BreedingLogic = require(Shared.Modules.BreedingLogic)

local Store = require(script.Parent.Parent.Data.PigDataStore)
local Economy = require(script.Parent.EconomyService)
local PigService = require(script.Parent.PigService)
local FarmRegistry = require(script.Parent.FarmRegistry)
local Breeding = require(script.Parent.Parent.Pigs.PigBreedingService)
local PigLocks = require(script.Parent.Parent.Pigs.PigLocks)
local BuildCoopBooth = require(script.Parent.Parent.World.BuildCoopBooth)

local Service = {}

-- Studio-only test switches (ignored on live servers)
Service.TestAllowSelf = false -- ให้ Host = Guest ได้ (ทดสอบคนเดียว)
Service.TestSkipDistance = false
Service.TestViewAsGuest = false -- Studio: เจ้าของเปิดดูหน้า Guest ของซุ้มตัวเอง (ทดสอบ UI คนเดียว)

export type BoothData = {
	OwnerUserId: number,
	Host: Player,
	FarmId: number,
	PigUID: string,
	PigRarity: string, -- logic rarity ("Legend") หรือ "Limited"
	BreedId: string,
	PigName: string,
	Gender: string,
	HostFee: number,
	IsBusy: boolean,
	Revision: number,
	Showcase: boolean,
	Display: Model?,
}
type BoothUsage = { Stamina: number, LastRegenTime: number }

local ActiveBooths: { [number]: BoothData } = {}
local UsageByHost: { [number]: BoothUsage } = {}
local GuestCooldowns: { [number]: { [number]: number } } = {}
local revisions: { [number]: number } = {}
local lastCall: { [Player]: { [string]: number } } = {}
local requestCache: { [number]: { Order: { string }, Map: { [string]: any } } } = {}
local remotes: { [string]: Instance } = {}
local started = false

local AVAILABLE_TIERS = BreedingLogic.BuildAvailableTiers(Registry)

local function isStudio(): boolean
	return RunService:IsStudio()
end

local function now(): number
	return Store.Now()
end

local function comma(n: number): string
	local s = tostring(math.floor(n))
	local out = s:reverse():gsub("(%d%d%d)", "%1,"):reverse()
	return (out:gsub("^,", ""))
end

local function logicRarity(breedId: string?): string
	local breed = breedId and Registry.ById[breedId]
	if not breed then
		return "Common"
	end
	if breed.Rarity == "Limited" then
		return "Limited"
	end
	return BreedingLogic.ToLogicRarity(breed.Rarity)
end

local function rank(logic: string): number
	return table.find(BreedingLogic.RARITY_ORDER, logic) or 1
end

local function rarityColor(logic: string): Color3
	local key = if logic == "Legend" then "Legendary" else logic
	return (RarityColors :: any)[key] or RarityColors.Common
end

local function displayRarity(logic: string): string
	return if logic == "Legend" then "Legendary" else logic
end

-- ===================================================================== saved state
local function coopData(player: Player): { [string]: any }?
	local econ = Store.Economy(player)
	if not econ then
		return nil
	end
	local c = econ.CoopBooth
	if type(c) ~= "table" then
		c = {}
		econ.CoopBooth = c
	end
	local function num(key: string, default: number)
		local v = c[key]
		c[key] = if type(v) == "number" and v == v and v >= 0 then v else default
	end
	num("HomeBreeds", 0)
	num("Popularity", 0)
	num("PendingIncome", 0)
	num("SignTier", 0)
	if type(c.Milestones) ~= "table" then
		c.Milestones = {}
	end
	if type(c.GuestCD) ~= "table" then
		c.GuestCD = {}
	end
	return c
end

local function isUnlocked(player: Player): (boolean, number, number)
	local c = coopData(player)
	local home = if c then c.HomeBreeds else 0
	local expLevel = math.floor(tonumber(player:GetAttribute("FarmExpLevel")) or 1)
	local upgradeLevel = math.floor(tonumber(player:GetAttribute("FarmLevel")) or 1)
	local level = math.max(expLevel, upgradeLevel)
	return home >= Config.UnlockHomeBreeds or level >= Config.UnlockFarmLevel, home, level
end

-- Stamina ผูก HostUserId: memory (UsageByHost) + เซฟในข้อมูล Host (ปิด/เปิดซุ้ม / ย้ายเซิร์ฟ ไม่รีเซ็ต)
local function usage(hostUserId: number, host: Player?): BoothUsage
	local u = UsageByHost[hostUserId]
	if not u then
		local c = host and coopData(host)
		local st = c and tonumber(c.Stamina)
		local at = c and tonumber(c.StaminaAt)
		u = {
			Stamina = if st then math.clamp(math.floor(st), 0, Config.MaxStamina) else Config.MaxStamina,
			LastRegenTime = at or now(),
		}
		UsageByHost[hostUserId] = u
	end
	local t = now()
	if u.Stamina >= Config.MaxStamina then
		u.Stamina = Config.MaxStamina
		u.LastRegenTime = t
	else
		local gained = math.floor((t - u.LastRegenTime) / Config.StaminaRegenSeconds)
		if gained > 0 then
			u.Stamina = math.min(Config.MaxStamina, u.Stamina + gained)
			u.LastRegenTime += gained * Config.StaminaRegenSeconds
			if u.Stamina >= Config.MaxStamina then
				u.LastRegenTime = t
			end
		end
	end
	return u
end

local function staminaInfo(hostUserId: number, host: Player?): { Value: number, Max: number, NextIn: number }
	local u = usage(hostUserId, host)
	local nextIn = if u.Stamina < Config.MaxStamina
		then math.max(0, math.ceil(u.LastRegenTime + Config.StaminaRegenSeconds - now()))
		else 0
	return { Value = u.Stamina, Max = Config.MaxStamina, NextIn = nextIn }
end

local function persistUsage(hostUserId: number, host: Player?)
	local u = UsageByHost[hostUserId]
	local c = host and coopData(host)
	if u and c then
		c.Stamina = u.Stamina
		c.StaminaAt = u.LastRegenTime
	end
end

local function guestCooldown(guest: Player, hostUserId: number): number
	local mem = GuestCooldowns[guest.UserId]
	local last = mem and mem[hostUserId] or 0
	local c = coopData(guest)
	local saved = c and tonumber(c.GuestCD[tostring(hostUserId)]) or 0
	last = math.max(last, saved)
	return math.max(0, math.ceil(last + Config.GuestCooldownSeconds - now()))
end

local function markGuestCooldown(guest: Player, hostUserId: number)
	local t = now()
	local mem = GuestCooldowns[guest.UserId] or {}
	GuestCooldowns[guest.UserId] = mem
	mem[hostUserId] = t
	local c = coopData(guest)
	if c then
		for key, at in c.GuestCD do
			if type(at) ~= "number" or at + Config.GuestCooldownSeconds < t then
				c.GuestCD[key] = nil
			end
		end
		c.GuestCD[tostring(hostUserId)] = t
	end
end

local function publishPlayerAttributes(player: Player)
	local c = coopData(player)
	if not c then
		return
	end
	player:SetAttribute("HomeBreeds", c.HomeBreeds)
	player:SetAttribute("CoopPopularity", c.Popularity)
	player:SetAttribute("CoopTitle", if type(c.Title) == "string" then c.Title else "")
end

local function creditHost(host: Player, amount: number, label: string): boolean
	if amount <= 0 then
		return true
	end
	local ok = Economy.Transaction(host, nil, label, amount, function()
		return true
	end)
	return ok == true
end

-- รายได้ที่ค้าง (เครดิตไม่ผ่านตอนผสม เช่นเงินเต็มเพดาน/ติดธุรกรรมอื่น) จ่ายตอนเข้าเกม/เปิดหน้าต่างซุ้มครั้งถัดไป
local function claimPending(player: Player): number
	local c = coopData(player)
	if not c or c.PendingIncome <= 0 then
		return 0
	end
	local amount = math.floor(c.PendingIncome)
	if creditHost(player, amount, "CoopBoothIncome") then
		c.PendingIncome = 0
		return amount
	end
	return 0
end

-- ===================================================================== world
local function farmModel(farmId: number): Model?
	local farm = FarmRegistry.Get(farmId)
	return farm and farm.FarmModel
end

local function boothModel(farmId: number): Model?
	local fm = farmModel(farmId)
	if not fm then
		return nil
	end
	local b = fm:FindFirstChild("CoopBooth")
	if not b then
		local ok, built = pcall(BuildCoopBooth.Build, fm)
		b = if ok then built else nil
	end
	return b :: Model?
end

local function hostFarmId(host: Player): number?
	local id = host:GetAttribute("FarmId")
	return if type(id) == "number" then id else nil
end

local function nearBooth(player: Player, farmId: number): boolean
	if isStudio() and Service.TestSkipDistance then
		return true
	end
	local b = boothModel(farmId)
	local anchor = b and b:FindFirstChild("PromptPart")
	local root = player.Character and player.Character:FindFirstChild("HumanoidRootPart")
	if not anchor or not root or not anchor:IsA("BasePart") or not root:IsA("BasePart") then
		return false
	end
	return (root.Position - anchor.Position).Magnitude <= Config.MaxDistance
end

local function clearDisplay(booth: BoothData)
	if booth.Display then
		booth.Display:Destroy()
		booth.Display = nil
	end
end

local function buildDisplay(booth: BoothData)
	clearDisplay(booth)
	local b = boothModel(booth.FarmId)
	local spot = b and b:FindFirstChild("PigSpot")
	local src = PigService.GetActiveModel(booth.PigUID)
	if not b or not spot or not spot:IsA("BasePart") or not src then
		return
	end
	local ok, clone = pcall(function()
		return src:Clone()
	end)
	if not ok or not clone then
		return
	end
	local model = clone :: Model
	for _, d in model:GetDescendants() do
		if d:IsA("LuaSourceContainer") or d:IsA("ProximityPrompt") or d:IsA("ClickDetector") or d:IsA("BillboardGui")
			or d:IsA("Sound") or d:IsA("ParticleEmitter") then
			d:Destroy()
		end
	end
	for _, d in { model, table.unpack(model:GetDescendants()) } do
		for _, tag in CollectionService:GetTags(d) do
			CollectionService:RemoveTag(d, tag)
		end
		if d:IsA("BasePart") then
			d.Anchored = true
			d.CanCollide = false
			d.CanQuery = false
			d.CanTouch = false
			d.Massless = true
		end
	end
	for name in model:GetAttributes() do
		model:SetAttribute(name, nil)
	end
	model.Name = "DisplayPig"
	model:SetAttribute("CoopDisplay", true)
	model:SetAttribute("Rarity", booth.PigRarity)
	-- ย่อให้พอดีแท่น (หมูบางตัว BodyScale ใหญ่มาก)
	local _, size = model:GetBoundingBox()
	local f = math.min(1, 4.4 / math.max(size.X, size.Z, 0.1), 4.6 / math.max(size.Y, 0.1))
	if f < 0.999 then
		pcall(function()
			model:ScaleTo(model:GetScale() * f)
		end)
	end
	local floor = b:FindFirstChild("Floor") :: BasePart
	local look = floor.CFrame.LookVector -- ด้านหน้าซุ้ม
	local pivot = model:GetPivot()
	local yawOnly = CFrame.lookAt(Vector3.zero, Vector3.new(look.X, 0, look.Z))
	-- หมุนให้หันหน้าออกด้านหน้าซุ้ม แล้ววางฐานบนแท่น
	model:PivotTo(CFrame.new(pivot.Position) * yawOnly)
	local bbCF, bbSize = model:GetBoundingBox()
	local target = spot.Position
	local delta = Vector3.new(target.X - bbCF.Position.X, target.Y - (bbCF.Position.Y - bbSize.Y / 2), target.Z - bbCF.Position.Z)
	model:PivotTo(model:GetPivot() + delta)
	CollectionService:AddTag(model, "CoopBoothDisplay")
	model.Parent = b
	booth.Display = model
end

local function setRing(farmId: number, logic: string?)
	local b = boothModel(farmId)
	local ring = b and b:FindFirstChild("GlowRing")
	if ring and ring:IsA("BasePart") then
		ring.Transparency = if logic then 0 else 1
		ring.Color = if logic then rarityColor(logic) else RarityColors.Common
	end
end

local function boothCost(booth: BoothData): (number, number, number, number)
	local fee = Config.FeeFor(booth.PigRarity)
	local systemFee = if fee then fee.SystemFee else 0
	local total, hostIncome, sink = Config.Split(systemFee, booth.HostFee)
	return systemFee, total, hostIncome, sink
end

local function mmss(sec: number): string
	sec = math.max(0, math.floor(sec))
	return ("%02d:%02d"):format(sec // 60, sec % 60)
end

local function refreshBillboard(farmId: number)
	local b = boothModel(farmId)
	if not b then
		return
	end
	local farm = FarmRegistry.Get(farmId)
	local anchor = b:FindFirstChild("BillboardAnchor")
	local gui = anchor and anchor:FindFirstChild("BoothBillboard") :: BillboardGui?
	local card = gui and gui:FindFirstChild("Card")
	local promptPart = b:FindFirstChild("PromptPart")
	local prompt = promptPart and promptPart:FindFirstChild("ProximityPrompt") :: ProximityPrompt?
	local occupied = farm ~= nil and farm.FarmStatus == "Occupied" and farm.OwnerUserId ~= nil
	if prompt then
		prompt.Enabled = occupied
	end
	if not gui or not card then
		return
	end
	-- [CoopBooth 2026-12-15] เจ้าของเกมขอ "เอาป้ายออก": ป้ายลอยแสดงเฉพาะตอนซุ้มเปิดอยู่เท่านั้น (ซุ้มปิด = ไม่มีป้าย แต่ปุ่ม E ยังอยู่)
	gui.Enabled = occupied and farm ~= nil and ActiveBooths[farm.OwnerUserId :: number] ~= nil
	if not occupied or not farm then
		return
	end
	local ownerId = farm.OwnerUserId :: number
	local host = Players:GetPlayerByUserId(ownerId)
	local ownerName = if host then host.DisplayName else ""
	local c = host and coopData(host)
	local tier = if c then math.clamp(math.floor(c.SignTier), 0, 2) else 0
	local title = if c and type(c.Title) == "string" then c.Title .. " " else ""
	;((card :: any).Stroke :: UIStroke).Color = Config.SignColors[tier] or Config.SignColors[0]
	local sign = b:FindFirstChild("BoothSign")
	if sign and sign:IsA("BasePart") then
		sign.Color = if tier > 0 then Config.SignColors[tier] else Color3.fromRGB(112, 70, 38)
	end
	local booth = ActiveBooths[ownerId]
	local L = card :: any
	if not booth then
		return -- ซุ้มปิด: ป้ายถูกซ่อนไว้แล้วด้านบน
	end
	L.Title.Text = ("%s PIGGY"):format(string.upper(displayRarity(booth.PigRarity)))
	L.Title.TextColor3 = rarityColor(booth.PigRarity)
	L.Owner.Text = ("%s%s • %s"):format(title, ownerName, booth.PigName)
	local function rowIcon(row: any, key: string?)
		local im = row:FindFirstChild("Icon")
		if im then
			im.Image = if key then (Config.Icons[key] or "") else ""
			im.Visible = key ~= nil
		end
	end
	if booth.Showcase then
		L.Gene.Text = "Showcase • โชว์อย่างเดียว"
		rowIcon(L.Gene, "Star")
		L.Total.Text = "Limited ผสมผ่านซุ้มไม่ได้"
		rowIcon(L.Total, nil)
		L.Stamina.Text = ""
		rowIcon(L.Stamina, nil)
		return
	end
	local gene = BreedingLogic.GetGeneScore(booth.PigRarity)
	local _, total = boothCost(booth)
	L.Gene.Text = ("Gene: %d → %d"):format(gene, math.floor(gene * Config.BorrowedGeneMultiplier + 0.5))
	rowIcon(L.Gene, "Gene")
	L.Total.Text = ("Total: %s Coins"):format(comma(total))
	rowIcon(L.Total, "Coin")
	local st = staminaInfo(ownerId, host)
	L.Stamina.Text = if st.Value > 0 then ("Stamina: %d/%d"):format(st.Value, st.Max)
		else ("พักผ่อน %s"):format(mmss(st.NextIn))
	rowIcon(L.Stamina, if st.Value > 0 then "Stamina" else "Rest")
end

local function fireUpdated(farmId: number)
	refreshBillboard(farmId)
	local ev = remotes.BoothUpdated :: RemoteEvent?
	if ev then
		ev:FireAllClients(farmId)
	end
end

-- ===================================================================== rules
local function boothPublic(booth: BoothData?): { [string]: any }?
	if not booth then
		return nil
	end
	local systemFee, total, hostIncome = boothCost(booth)
	local gene = BreedingLogic.GetGeneScore(booth.PigRarity)
	local fee = Config.FeeFor(booth.PigRarity)
	return {
		PigId = booth.PigUID,
		PigName = booth.PigName,
		BreedId = booth.BreedId,
		Rarity = booth.PigRarity,
		Gender = booth.Gender,
		Gene = gene,
		BorrowedGene = gene * Config.BorrowedGeneMultiplier,
		HostFee = booth.HostFee,
		HostFeeMax = if fee then fee.HostFeeMax else 0,
		SystemFee = systemFee,
		Total = total,
		HostIncome = hostIncome,
		Showcase = booth.Showcase,
		Revision = booth.Revision,
		IsBusy = booth.IsBusy,
	}
end

-- หมูที่ Host ตั้งที่ซุ้มได้: โตเต็มวัย อยู่ในฟาร์ม ไม่ตั้งท้อง/ไม่ออกสำรวจ (คูลดาวน์/ค่าดูแลของหมู Host ไม่บังคับ)
local function hostPigReason(host: Player, data: any): string?
	if not data then
		return "BreedOwner"
	end
	if data.InStorage then
		return "BreedStorage"
	end
	if data.ExpeditionId or data.State == "Expedition" then
		return "OnExpedition"
	end
	if data.PregnancyId or Breeding.PendingBirth(host, data) then
		return "BreedReserved"
	end
	local breed = Registry.ById[data.BreedId]
	if not breed or not breed.IsProductionEnabled then
		return "BreedUnavailable"
	end
	local g = data.GrowthState
	if not g or g.Stage ~= "Adult" or not g.IsMature then
		return "BreedAdult"
	end
	if data.Gender ~= "Male" and data.Gender ~= "Female" then
		return "BreedSex"
	end
	return nil
end

local function guestPigReason(guest: Player, data: any, booth: BoothData?): string?
	if not data or data.OwnerUserId ~= guest.UserId then
		return "BreedOwner"
	end
	if logicRarity(data.BreedId) == "Limited" then
		return "LimitedNoBreed"
	end
	local reason = Breeding.Reason(data)
	if reason then
		return reason
	end
	if booth then
		if booth.PigUID == data.Id then
			return "BreedSamePig"
		end
		if data.Gender == booth.Gender then
			return "BreedSex"
		end
		if rank(booth.PigRarity) - rank(logicRarity(data.BreedId)) > Config.MaxRarityGap then
			return "RarityGap"
		end
	end
	return nil
end

local function rateOk(player: Player, key: string, interval: number?): boolean
	local t = os.clock()
	local map = lastCall[player] or {}
	lastCall[player] = map
	if t - (map[key] or -math.huge) < (interval or Config.RequestInterval) then
		return false
	end
	map[key] = t
	return true
end

local function potionCounts(player: Player): { [string]: number }
	local out = {}
	for level, itemId in Config.PotionItems do
		out[tostring(level)] = Economy.GetItemCount(player, itemId)
	end
	return out
end

local function pigRow(player: Player, data: any, reason: string?): { [string]: any }
	local logic = logicRarity(data.BreedId)
	return {
		Id = data.Id,
		Name = data.Name,
		BreedId = data.BreedId,
		Rarity = logic,
		Gender = data.Gender,
		Gene = BreedingLogic.GetGeneScore(logic),
		Limited = logic == "Limited",
		Stage = data.GrowthState and data.GrowthState.Stage or "Baby",
		Cooldown = math.ceil(tonumber(data.BreedingCooldownRemaining) or 0),
		Reason = reason,
	}
end

-- ===================================================================== remote handlers
function Service.GetBoothInfo(player: Player, farmId: any): { [string]: any }?
	if type(farmId) ~= "number" or farmId % 1 ~= 0 then
		return nil
	end
	local farm = FarmRegistry.Get(farmId)
	if not farm or farm.FarmStatus ~= "Occupied" or not farm.OwnerUserId then
		return { FarmId = farmId, Empty = true }
	end
	local ownerId = farm.OwnerUserId :: number
	local host = Players:GetPlayerByUserId(ownerId)
	local isOwner = player.UserId == ownerId and not (isStudio() and Service.TestViewAsGuest)
	if isOwner then
		claimPending(player)
	end
	local unlocked, home, level = isUnlocked(player)
	local booth = ActiveBooths[ownerId]
	local info: { [string]: any } = {
		FarmId = farmId,
		OwnerUserId = ownerId,
		OwnerName = if host then host.DisplayName else "",
		IsOwner = isOwner,
		Unlocked = unlocked,
		HomeBreeds = home,
		FarmLevel = level,
		NeedHomeBreeds = Config.UnlockHomeBreeds,
		NeedFarmLevel = Config.UnlockFarmLevel,
		Booth = boothPublic(booth),
		Stamina = staminaInfo(ownerId, host),
		Coins = Economy.GetBalance(player) or 0,
		Tax = Config.HostFeeTax,
		BorrowedMultiplier = Config.BorrowedGeneMultiplier,
		MaxRarityGap = Config.MaxRarityGap,
		Fees = Config.Fees,
		Popularity = (host and coopData(host) or { Popularity = 0 }).Popularity,
	}
	local rows = {}
	if isOwner then
		for _, data in Store.List(player) or {} do
			if not data.InStorage then
				local reason = hostPigReason(player, data)
				if not reason and booth == nil and PigLocks.IsLocked(data.Id) then
					reason = PigLocks.Reason(data.Id)
				end
				table.insert(rows, pigRow(player, data, reason))
			end
		end
	else
		for _, data in Store.List(player) or {} do
			if not data.InStorage then
				table.insert(rows, pigRow(player, data, guestPigReason(player, data, booth)))
			end
		end
		info.GuestCooldown = guestCooldown(player, ownerId)
		info.FarmFree = Breeding.Available(player)
		info.Potions = potionCounts(player)
		info.HasLuckyPass = player:GetAttribute("HasLuckyPass") == true
	end
	table.sort(rows, function(a, b)
		if (a.Reason == nil) ~= (b.Reason == nil) then
			return a.Reason == nil
		end
		if a.Gene ~= b.Gene then
			return a.Gene > b.Gene
		end
		return tostring(a.Id) < tostring(b.Id)
	end)
	info.Pigs = rows
	return info
end

function Service.OpenBooth(player: Player, payload: any): (boolean, any)
	if not rateOk(player, "Open") then
		return false, "Wait"
	end
	if type(payload) ~= "table" or type(payload.PigId) ~= "string" or #payload.PigId ~= 36 then
		return false, "Invalid"
	end
	local farmId = hostFarmId(player)
	if not farmId or FarmRegistry.Get(farmId) == nil or (FarmRegistry.Get(farmId) :: any).OwnerUserId ~= player.UserId then
		return false, "Denied"
	end
	if not isUnlocked(player) then
		return false, "CoopLocked"
	end
	if not nearBooth(player, farmId) then
		return false, "TooFar"
	end
	local existing = ActiveBooths[player.UserId]
	if existing and existing.IsBusy then
		return false, "Busy"
	end
	local data = Store.Get(player, payload.PigId)
	local reason = hostPigReason(player, data)
	if reason then
		return false, reason
	end
	local locked = PigLocks.Reason(payload.PigId)
	if locked and not (existing and existing.PigUID == payload.PigId) then
		return false, locked
	end
	if not PigService.GetActiveModel(payload.PigId) then
		return false, "PigNotInFarm"
	end
	local logic = logicRarity(data.BreedId)
	local showcase = logic == "Limited"
	local hostFee = 0
	if not showcase then
		local fee = Config.FeeFor(logic)
		if not fee then
			return false, "BreedUnavailable"
		end
		local requested = payload.HostFee
		if type(requested) ~= "number" or requested ~= requested or requested % 1 ~= 0 or requested < 0 or requested > fee.HostFeeMax then
			return false, "FeeOutOfRange"
		end
		hostFee = requested
	end
	if existing then
		PigLocks.Unlock(existing.PigUID)
		clearDisplay(existing)
	end
	if not PigLocks.Lock(player.UserId, data.Id, "BoothLocked") then
		return false, "Busy"
	end
	revisions[player.UserId] = (revisions[player.UserId] or 0) + 1
	local booth: BoothData = {
		OwnerUserId = player.UserId,
		Host = player,
		FarmId = farmId,
		PigUID = data.Id,
		PigRarity = logic,
		BreedId = data.BreedId,
		PigName = tostring(data.Name or "Pig"),
		Gender = data.Gender,
		HostFee = hostFee,
		IsBusy = false,
		Revision = revisions[player.UserId],
		Showcase = showcase,
		Display = nil,
	}
	ActiveBooths[player.UserId] = booth
	usage(player.UserId, player)
	pcall(buildDisplay, booth)
	setRing(farmId, logic)
	-- Publish สถานะผสมพันธุ์ของหมูใหม่ (BreedingReason = BoothLocked) ให้หน้าต่างหมูเห็น
	local live = PigService.GetActiveModel(data.Id)
	if live then
		pcall(Breeding.Publish, player, data, live)
	end
	fireUpdated(farmId)
	return true, Service.GetBoothInfo(player, farmId)
end

local function closeBooth(hostUserId: number): boolean
	local booth = ActiveBooths[hostUserId]
	if not booth then
		return false
	end
	ActiveBooths[hostUserId] = nil
	revisions[hostUserId] = (revisions[hostUserId] or 0) + 1
	PigLocks.Unlock(booth.PigUID)
	clearDisplay(booth)
	setRing(booth.FarmId, nil)
	local host = booth.Host
	local data = host.Parent and Store.Get(host, booth.PigUID)
	local live = PigService.GetActiveModel(booth.PigUID)
	if data and live then
		pcall(Breeding.Publish, host, data, live)
	end
	fireUpdated(booth.FarmId)
	return true
end

function Service.CloseBooth(player: Player): (boolean, any)
	if not rateOk(player, "Close") then
		return false, "Wait"
	end
	local booth = ActiveBooths[player.UserId]
	if not booth then
		return false, "BoothClosed"
	end
	if booth.IsBusy then
		return false, "Busy"
	end
	closeBooth(player.UserId)
	return true, Service.GetBoothInfo(player, booth.FarmId)
end

-- ตรวจทุกเงื่อนไข (ใช้ทั้ง preview และหลังได้ล็อกซุ้ม) -> reason?, context
local function validate(guest: Player, booth: BoothData?, guestPigId: any, potion: any, revision: any, checkRevision: boolean): (string?, any)
	if not booth then
		return "BoothClosed", nil
	end
	local host = booth.Host
	if host.Parent ~= Players or not Store.Economy(host) then
		return "HostLeft", nil
	end
	if checkRevision and revision ~= booth.Revision then
		return "StaleRevision", nil
	end
	if guest == host and not (isStudio() and Service.TestAllowSelf) then
		return "OwnBooth", nil
	end
	if booth.Showcase then
		return "Showcase", nil
	end
	if not isUnlocked(guest) then
		return "CoopLocked", nil
	end
	if type(potion) ~= "number" or potion % 1 ~= 0 or potion < 0 or potion > 3 then
		return "Invalid", nil
	end
	local hostData = Store.Get(host, booth.PigUID)
	if hostPigReason(host, hostData) or logicRarity(hostData.BreedId) ~= booth.PigRarity then
		return "HostPigUnavailable", nil
	end
	if type(guestPigId) ~= "string" or #guestPigId ~= 36 then
		return "SelectPig", nil
	end
	local guestData = Store.Get(guest, guestPigId)
	local reason = guestPigReason(guest, guestData, booth)
	if reason then
		return reason, nil
	end
	if staminaInfo(booth.OwnerUserId, host).Value < 1 then
		return "NoStamina", nil
	end
	if guestCooldown(guest, booth.OwnerUserId) > 0 then
		return "GuestCooldown", nil
	end
	if Breeding.Available(guest) < Config.OffspringCount then
		return "FarmFull", nil
	end
	local itemId = if potion > 0 then Config.PotionItems[potion] else nil
	if itemId and not Economy.HasItem(guest, itemId, 1) then
		return "NoGeneVial", nil
	end
	local systemFee, total, hostIncome = boothCost(booth)
	if not Economy.CanAfford(guest, total) then
		return "Insufficient", nil
	end
	return nil, {
		Host = host,
		HostData = hostData,
		GuestData = guestData,
		ItemId = itemId,
		SystemFee = systemFee,
		Total = total,
		HostIncome = hostIncome,
	}
end

local function scoreFor(guestRarity: string, booth: BoothData, potion: number, guest: Player)
	local avg, guestGene, borrowed = BreedingLogic.GetCoopParentScore(guestRarity, booth.PigRarity, Config.BorrowedGeneMultiplier)
	local chances, luck, totalGene = BreedingLogic.GetChancesFromScore(avg, potion, guest:GetAttribute("HasLuckyPass") == true, AVAILABLE_TIERS)
	return avg, guestGene, borrowed, chances, luck, totalGene
end

function Service.GetCoopChances(player: Player, payload: any): { [string]: any }?
	if not rateOk(player, "Chances", 0.12) then
		return nil
	end
	if type(payload) ~= "table" or type(payload.HostUserId) ~= "number" then
		return nil
	end
	local booth = ActiveBooths[payload.HostUserId]
	if not booth then
		return { Reason = "BoothClosed" }
	end
	local potion = if type(payload.Potion) == "number" and payload.Potion % 1 == 0 then math.clamp(payload.Potion, 0, 3) else 0
	local reason = validate(player, booth, payload.GuestPigId, potion, booth.Revision, false)
	local guestData = type(payload.GuestPigId) == "string" and Store.Get(player, payload.GuestPigId) or nil
	local guestRarity = if guestData then logicRarity(guestData.BreedId) else "Common"
	if guestRarity == "Limited" then
		guestRarity = "Common"
	end
	local avg, guestGene, borrowed, chances, luck, totalGene = scoreFor(guestRarity, booth, potion, player)
	local systemFee, total = boothCost(booth)
	return {
		Reason = reason,
		HasGuestPig = guestData ~= nil,
		Chances = chances,
		Luck = luck,
		GuestGene = guestGene,
		HostGene = BreedingLogic.GetGeneScore(booth.PigRarity),
		BorrowedGene = borrowed,
		AvgGene = avg,
		PotionBonus = BreedingLogic.GetPotionBonus(potion),
		TotalGene = totalGene,
		SystemFee = systemFee,
		HostFee = booth.HostFee,
		Total = total,
		Revision = booth.Revision,
		Stamina = staminaInfo(booth.OwnerUserId, booth.Host),
		GuestCooldown = guestCooldown(player, booth.OwnerUserId),
		Coins = Economy.GetBalance(player) or 0,
	}
end

local function heartsAt(model: Model?)
	local root = model and (model.PrimaryPart or model:FindFirstChildWhichIsA("BasePart", true))
	if not root then
		return
	end
	local hearts = Instance.new("ParticleEmitter")
	hearts.Name = "CoopHeartsFX"
	hearts.Texture = "rbxasset://textures/particles/sparkles_main.dds"
	hearts.Color = ColorSequence.new(Color3.fromRGB(255, 110, 178), Color3.fromRGB(255, 200, 228))
	hearts.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.6), NumberSequenceKeypoint.new(1, 0) })
	hearts.Lifetime = NumberRange.new(0.9, 1.5)
	hearts.Speed = NumberRange.new(3, 7)
	hearts.SpreadAngle = Vector2.new(180, 180)
	hearts.Rate = 0
	hearts.Parent = root
	hearts:Emit(24)
	Debris:AddItem(hearts, 2)
end

local function applyPopularity(host: Player): { [string]: any }?
	local c = coopData(host)
	if not c then
		return nil
	end
	c.Popularity += 1
	local reward = nil
	for _, m in Config.PopularityMilestones do
		local key = tostring(m.Count)
		if c.Popularity >= m.Count and not c.Milestones[key] then
			c.Milestones[key] = true
			if m.SignTier then
				c.SignTier = math.max(c.SignTier, m.SignTier)
			end
			if m.Title then
				c.Title = m.Title
			end
			if m.ItemId then
				if not Economy.AddItem(host, m.ItemId, m.ItemQty or 1) then
					local okMail, Mail = pcall(require, script.Parent.MailService)
					if okMail and Mail then
						pcall(Mail.SendMail, host, {
							Kind = "System", SenderName = "Happy Pig Valley",
							TitleTH = "รางวัลชื่อเสียงซุ้ม", TitleEN = "Booth Popularity Reward",
							BodyTH = m.TH, BodyEN = m.EN,
							Rewards = { Items = { [m.ItemId] = m.ItemQty or 1 } },
						})
					end
				end
			end
			reward = { Count = m.Count, TH = m.TH, EN = m.EN }
		end
	end
	publishPlayerAttributes(host)
	return reward
end

local function processBreed(guest: Player, booth: BoothData, payload: any): { [string]: any }
	local reason, ctx = validate(guest, booth, payload.GuestPigId, payload.Potion, payload.Revision, true)
	if reason then
		return { Ok = false, Code = reason, Revision = booth.Revision }
	end
	if not nearBooth(guest, booth.FarmId) then
		return { Ok = false, Code = "TooFar" }
	end
	local host: Player = ctx.Host
	local guestData = ctx.GuestData
	local potion: number = payload.Potion
	local hostSnapshot = table.clone(ctx.HostData)
	if type(hostSnapshot.Stats) == "table" then
		hostSnapshot.Stats = table.clone(hostSnapshot.Stats)
	end
	local avg = BreedingLogic.GetCoopParentScore(logicRarity(guestData.BreedId), booth.PigRarity, Config.BorrowedGeneMultiplier)
	local hasLucky = guest:GetAttribute("HasLuckyPass") == true
	local itemId: string? = ctx.ItemId

	-- Commit ฝั่ง Guest ใน Economy.Transaction เดียว: หักเงิน + น้ำยา + สร้างลูก + คูลดาวน์หมู Guest (ถ้าอะไรพลาด ไม่หักเงิน และคืนน้ำยา)
	local ok, result = Economy.Transaction(guest, nil, "CoopBreed " .. booth.BreedId, -ctx.Total, function()
		if itemId and not Economy.RemoveItem(guest, itemId, 1) then
			return false, "NoGeneVial"
		end
		local function refund()
			if itemId then
				Economy.AddItem(guest, itemId, 1)
			end
		end
		local okResolve, outcome = pcall(Breeding.ResolveCoopOffspring, guestData, hostSnapshot, avg, potion, hasLucky)
		if not okResolve or type(outcome) ~= "table" then
			refund()
			warn("[CoopBooth] resolve failed: " .. tostring(outcome))
			return false, "BreedUnavailable"
		end
		local child = Breeding.CreateCoopChildRecord(guest, outcome)
		if not child or not Store.Insert(guest, child) then
			refund()
			return false, "Unavailable"
		end
		guestData.BreedingCooldownRemaining = BreedConfig.Cooldown * Config.GuestPigCooldownMultiplier
		return true, { Child = child, Outcome = outcome }
	end)
	if not ok then
		return { Ok = false, Code = result or "Unavailable", Revision = booth.Revision }
	end
	local child = result.Child
	local outcome = result.Outcome

	-- หลัง commit: พลังงาน Host, คูลดาวน์ Guest->Host, เงิน Host, ชื่อเสียง (ไม่มี yield ระหว่างทาง)
	local u = usage(booth.OwnerUserId, host)
	u.Stamina = math.max(0, u.Stamina - 1)
	persistUsage(booth.OwnerUserId, host)
	markGuestCooldown(guest, booth.OwnerUserId)
	local income = ctx.HostIncome
	local credited = creditHost(host, income, "CoopBoothIncome")
	if not credited then
		local c = coopData(host)
		if c then
			c.PendingIncome += income
		end
	end
	local milestone = applyPopularity(host)

	-- โลก: spawn ลูกหมู (ถ้าไม่สำเร็จ record ยังอยู่ จะ spawn ตอนเข้าเกมครั้งถัดไป) + หัวใจ
	local okSpawn, spawned = pcall(PigService.SpawnBornChild, guest, child.Id)
	if not okSpawn then
		warn("[CoopBooth] spawn child failed: " .. tostring(spawned))
	end
	pcall(function()
		local Telemetry = require(script.Parent.TelemetryService) :: any
		Telemetry.RecordBreedBorn(guest, child.Genetics and child.Genetics.BreedSource, "CoopBooth")
	end)
	pcall(heartsAt, booth.Display)
	pcall(heartsAt, if okSpawn then spawned else nil)
	local live = PigService.GetActiveModel(guestData.Id)
	if live then
		pcall(Breeding.Publish, guest, guestData, live)
	end

	local rarity = outcome.Rarity :: string
	local logic = BreedingLogic.ToLogicRarity(rarity)
	local res = {
		Ok = true,
		Code = "Success",
		Kind = "Guest",
		Child = { Id = child.Id, BreedId = child.BreedId, Name = child.Name, Rarity = logic, Gender = child.Gender, Generation = child.Generation },
		Paid = ctx.Total,
		SystemFee = ctx.SystemFee,
		HostIncome = income,
		Potion = potion,
		HostName = host.DisplayName,
		Revision = booth.Revision,
	}
	local ev = remotes.CoopBreedResult :: RemoteEvent
	ev:FireClient(guest, res)
	ev:FireClient(host, {
		Kind = "HostIncome",
		Amount = income,
		Pending = not credited,
		GuestName = guest.DisplayName,
		PigName = booth.PigName,
		Milestone = milestone,
		FarmId = booth.FarmId,
	})
	if Config.AnnounceRarities[logic] then
		ev:FireAllClients({
			Kind = "Announce",
			GuestName = guest.DisplayName,
			HostName = host.DisplayName,
			Rarity = logic,
			TextTH = ("%s ยืมหมูจากฟาร์ม %s และผสมติด %s Piggy!"):format(guest.DisplayName, host.DisplayName, displayRarity(logic)),
			TextEN = ("%s borrowed a pig from %s's farm and bred a %s Piggy!"):format(guest.DisplayName, host.DisplayName, displayRarity(logic)),
		})
	end
	fireUpdated(booth.FarmId)
	return res
end

local function cacheResult(userId: number, requestId: string, result: any)
	local cache = requestCache[userId]
	if not cache then
		cache = { Order = {}, Map = {} }
		requestCache[userId] = cache
	end
	if cache.Map[requestId] == nil then
		table.insert(cache.Order, requestId)
	end
	cache.Map[requestId] = result
	while #cache.Order > Config.RequestCacheSize do
		local old = table.remove(cache.Order, 1)
		if old then
			cache.Map[old] = nil
		end
	end
end

function Service.RequestCoopBreed(guest: Player, payload: any): { [string]: any }
	if type(payload) ~= "table" or type(payload.HostUserId) ~= "number" or type(payload.RequestId) ~= "string"
		or #payload.RequestId < 8 or #payload.RequestId > 64 then
		return { Ok = false, Code = "Invalid" }
	end
	-- คำขอซ้ำ (กดซ้ำ / remote ซ้ำ): คืนผลเดิม ไม่ประมวลผลใหม่
	local cache = requestCache[guest.UserId]
	local cached = cache and cache.Map[payload.RequestId]
	if cached ~= nil then
		local copy = table.clone(cached)
		copy.Duplicate = true
		return copy
	end
	if not rateOk(guest, "Breed") then
		return { Ok = false, Code = "Wait" }
	end
	local booth = ActiveBooths[payload.HostUserId]
	if not booth then
		return { Ok = false, Code = "BoothClosed" }
	end
	if booth.IsBusy then
		return { Ok = false, Code = "Busy" }
	end
	booth.IsBusy = true
	local okRun, result = pcall(processBreed, guest, booth, payload)
	booth.IsBusy = false
	if not okRun then
		warn("[CoopBooth] breed error: " .. tostring(result))
		result = { Ok = false, Code = "Unavailable" }
	end
	if result.Code ~= "Busy" and result.Code ~= "Wait" then
		cacheResult(guest.UserId, payload.RequestId, result)
	end
	return result
end

-- ===================================================================== lifecycle
local function onPlayerReady(player: Player)
	local t0 = os.clock()
	while player.Parent == Players and not Store.Economy(player) and os.clock() - t0 < 90 do
		task.wait(1)
	end
	if player.Parent ~= Players or not Store.Economy(player) then
		return
	end
	publishPlayerAttributes(player)
	usage(player.UserId, player)
	local got = claimPending(player)
	if got > 0 then
		(remotes.CoopBreedResult :: RemoteEvent):FireClient(player, { Kind = "HostIncome", Amount = got, Pending = false, GuestName = "", PigName = "", Offline = true })
	end
end

local function onPlayerRemoving(player: Player)
	-- ปิดซุ้ม + ปลดล็อกหมู (ธุรกรรมทำงานแบบไม่ yield จึงไม่มีธุรกรรมค้างตอนนี้)
	persistUsage(player.UserId, player)
	closeBooth(player.UserId)
	PigLocks.UnlockOwner(player.UserId)
	UsageByHost[player.UserId] = nil
	lastCall[player] = nil
	requestCache[player.UserId] = nil
end

local function remote(folder: Folder, name: string, className: string): Instance
	local r = folder:FindFirstChild(name)
	if not r then
		r = Instance.new(className)
		r.Name = name
		r.Parent = folder
	end
	remotes[name] = r
	return r
end

function Service.Start()
	if started then
		return
	end
	started = true
	local root = ReplicatedStorage:FindFirstChild("Remotes")
	if not root then
		root = Instance.new("Folder")
		root.Name = "Remotes"
		root.Parent = ReplicatedStorage
	end
	local folder = root:FindFirstChild("CoopBooth")
	if not folder then
		folder = Instance.new("Folder")
		folder.Name = "CoopBooth"
		folder.Parent = root
	end
	remote(folder, "BoothUpdated", "RemoteEvent")
	remote(folder, "CoopBreedResult", "RemoteEvent");
	(remote(folder, "GetBoothInfo", "RemoteFunction") :: RemoteFunction).OnServerInvoke = function(p, farmId)
		if not rateOk(p, "Info", 0.2) then
			return nil
		end
		return Service.GetBoothInfo(p, farmId)
	end;
	(remote(folder, "OpenBooth", "RemoteFunction") :: RemoteFunction).OnServerInvoke = Service.OpenBooth;
	(remote(folder, "CloseBooth", "RemoteFunction") :: RemoteFunction).OnServerInvoke = Service.CloseBooth;
	(remote(folder, "GetCoopChances", "RemoteFunction") :: RemoteFunction).OnServerInvoke = Service.GetCoopChances;
	(remote(folder, "RequestCoopBreed", "RemoteFunction") :: RemoteFunction).OnServerInvoke = Service.RequestCoopBreed

	for farmId = 1, 12 do
		if FarmRegistry.Get(farmId) then
			boothModel(farmId)
			setRing(farmId, nil)
		end
	end
	Players.PlayerAdded:Connect(function(p)
		task.spawn(onPlayerReady, p)
	end)
	for _, p in Players:GetPlayers() do
		task.spawn(onPlayerReady, p)
	end
	Players.PlayerRemoving:Connect(onPlayerRemoving)
	-- Billboard: stamina countdown / owner name / farm occupancy
	task.spawn(function()
		while true do
			for farmId = 1, 12 do
				if FarmRegistry.Get(farmId) then
					pcall(refreshBillboard, farmId)
				end
			end
			task.wait(1)
		end
	end)
end

-- Studio test helpers
Service._Debug = {
	ActiveBooths = ActiveBooths,
	UsageByHost = UsageByHost,
	GuestCooldowns = GuestCooldowns,
	CoopData = coopData,
	CloseBooth = closeBooth,
}

return Service
