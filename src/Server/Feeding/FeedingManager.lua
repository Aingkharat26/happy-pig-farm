--!nonstrict
--[[
	FeedingManager  (Happy Pig Farm — ระบบให้อาหารหมูแบบเข้าคิว)  [2026-12-08]
	Studio path: ServerScriptService.Pigs.FeedingManager (ModuleScript)

	หน้าที่:
	  • เป็น "แกนกลาง" ของการให้อาหาร + น้ำหนัก โดยทำงานร่วมกับระบบเดิม (ไม่ได้สร้างระบบซ้ำ)
	      - PigCareService (รางอาหาร/น้ำ, remote PigCareStation, ProximityPrompt OpenTroughUI) เรียก FeedTrough()
	      - PigAI (การเดินของหมู แบบ CFrame/Placement ไม่ใช้ Humanoid) — ใช้ AI.SeekCare พาหมูเดิน
	        ไปจุดกิน/จุดรอ และท่า "Eating" (คลิป Eat ก้มหัวกิน 3.2 วิ ที่มีอยู่แล้วใน PigAnimationConfig)
	      - PigProgression (น้ำหนักหมู CurrentWeight / FeedWeightBonus / BirthWeight)
	      - EconomyService (กระเป๋าไอเทม Items เดิมของผู้เล่น ซื้อถุงอาหารที่ร้านลิลี่ PigMarket BuyItem)

	กติกา:
	  1) N = จำนวนหมูในคอกของผู้เล่น → ต้องมีอาหาร "ชนิดเดียวกัน" อย่างน้อย N ถุง จึงจะเทได้
	  2) หักถุง N ถุง → แสดงอาหารในราง, FoodRemaining = N, IsFeeding = true (ล็อกราง ห้ามเทซ้ำระหว่างกิน)
	  3) หมูทุกตัวเข้าคิว (ตัวที่อยู่ใกล้รางที่สุดได้กินก่อน) — ตัวแรกเดินไป EatingSpot, ตัวอื่นยืนรอที่ QueueSpot
	  4) ถึงจุดกิน → ท่ากิน (ก้มหัว) → FoodRemaining -= 1, เพิ่มน้ำหนัก = kg อาหาร × ตัวคูณความหายาก,
	     แสดงป้าย "+X.XX kg" ลอยขึ้นเหนือหัว → หมูเดินออกไปเดินเล่นตามปกติ (คืนให้ PigAI) → ตัวถัดไปเดินมา
	  5) FoodRemaining == 0 → ซ่อนอาหารในราง, IsFeeding = false

	กันค้าง (หมูนอน/โชว์/อาบน้ำ/ถูกขาย/ถูกเก็บ/ผู้เล่นออก):
	  • หมูหลับ → ปลุกให้ตื่น (AI.WakeForCare) / กำลังโชว์ → รอจนจบโชว์ (ภายใน SeekTimeout)
	  • หมูหายจากคอก / ไปอาบน้ำ / เดินไม่ถึงเกิน SeekTimeout → ข้ามตัวนั้น + คืนถุงอาหาร 1 ถุง
	  • ทั้งรอบใช้เวลาเกิน SessionTimeout → ปลดล็อกราง + คืนถุงที่ยังไม่ถูกกิน
	  • ผู้เล่นออก → ยกเลิกรอบ ปลดล็อกราง (CancelForPlayer เรียกจาก PigCareService.ReleaseFarm)

	API:
	  FeedingManager.RegisterNewPig(pigModel)             -- สุ่มน้ำหนักแรกเกิด (ถ้ายังไม่มี) — หมูที่สร้างผ่าน PigDataStore.Create ได้อัตโนมัติแล้ว
	  FeedingManager.FeedTrough(player, troughModel, foodType) -> (ok, reason)
	  FeedingManager.GetRequiredFoodCount(player) -> number
	  (ภายใน) Bind / Step / IsQueued / RemovePig / CancelForPlayer / ResolveFood / GetOwnedFoodCount / GetSession
]]

local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")
local Debris = game:GetService("Debris")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Shared = ReplicatedStorage:WaitForChild("Shared")
local CareConfig = require(Shared.Config.PigCareConfig)
local AI = require(script.Parent.PigAI)
local Progression = require(script.Parent.PigProgression)
local Economy = require(script.Parent.Parent.Services.EconomyService)
-- [FarmLevel 2026-12-15] EXP เลเวลฟาร์ม: หมูกิน 1 มื้อ = EXP ตามระดับอาหาร (FarmLevelConfig.FeedExp)
local FarmLevelConfig = require(Shared.Config.FarmLevelConfig)
local function farmExp(player, amount, source, pigId)
	local ok, FL = pcall(require, script.Parent.Parent.Services.FarmLevelService)
	if ok and FL then FL.AddExp(player, amount, source, pigId) end
end

local V = Vector3.new

local FeedingManager = {}

-- =====================================================================
-- CONFIG (ปรับค่าได้ที่นี่)
-- เมนูอาหาร 10 ชนิด (ชื่อ/ราคา/kg/ไอเทม) อยู่ที่ ReplicatedStorage.Shared.Config.PigCareConfig.FoodMenu
-- เพราะ UI ฝั่ง Client ต้องใช้ด้วย (ถุงอาหาร = ItemRegistry I016-I025)
-- =====================================================================
local Config = {
	-- ตัวคูณน้ำหนักตามความหายาก: gain = kg ของอาหาร × multiplier
	-- (ในเกมใช้ชื่อ "Legendary" — ใส่ "Legend" ไว้ด้วยตามสเปก)
	RarityMultiplier = {
		Common = 1.0, Uncommon = 1.0, Rare = 1.0, Epic = 1.0,
		Legendary = 1.0, Legend = 1.0, Special = 1.0, Secret = 1.0, Limited = 1.0,
	},
	DefaultRarityMultiplier = 1.0,

	Food = CareConfig.FoodMenu,          -- เมนูอาหาร (อ้างอิง)
	FoodOrder = CareConfig.FoodOrder,

	HungerGain = 100,                    -- กิน 1 มื้อ ความอิ่ม (Hunger) +100 (เต็ม)
	MaxHungerToEat = 50,                 -- ถ้าความอิ่ม/ความหิว > 50% จะไม่มากินและไม่นับรวมตอนเทอาหาร
	HappinessGain = 4,                   -- [FoodHappiness 2026-12-14] ค่าสำรอง: ใช้เมื่ออาหารไม่มีช่อง Happiness ใน FoodMenu (ปกติใช้ FoodMenu[x].Happiness ตามระดับอาหาร)

	EatMaxSeconds = 4.5,                 -- กินนานสุด (คลิป Eat = 3.2 วิ) เกินนี้บังคับจบ
	SeekTimeout = 20,                    -- หมูตัวแรกต้องเดินถึงจุดกินภายใน (วิ) ไม่งั้นข้าม
	SeekTimeoutMoving = 40,              -- [Unstuck 2026-12-14] ถ้าหมูยังเดินมาอยู่ (มีเส้นทาง + กำลังขยับ) รอได้ถึงเท่านี้ กันหมูเดินช้า/อ้อมไกลถูกข้ามก่อนถึงราง
	SeekRetryInterval = 0.6,             -- ลองหาเส้นทางใหม่ทุก (วิ)
	WaitMoveInterval = 1.0,              -- หมูในคิวขยับไปจุดรอทุก (วิ)
	WaitArriveRadius = 1.8,              -- ใกล้จุดรอเท่านี้ถือว่าถึงแล้ว
	SessionBaseTimeout = 30,             -- เวลาสูงสุดทั้งรอบ = Base + PerPig × N (กันรางค้าง)
	SessionPerPigTimeout = 22,
	RefundSkipped = true,                -- หมูที่ไม่ได้กิน (ถูกขาย/อาบน้ำ/ค้าง) คืนถุงให้ผู้เล่น
	LeaveSeconds = 3.5,                  -- หลังกินเสร็จ พยายามให้หมูเดินหลบจากรางภายในเวลานี้

	-- จุดกิน/จุดรอ (สร้างใน Farm N.FarmObstacles.FoodAndWaterStation ถ้ายังไม่มี)
	EatingSpotName = "EatingSpot",
	QueueSpotName = "QueueSpot",
	QueueBackOffset = 7,                 -- QueueSpot อยู่หลัง EatingSpot กี่ stud (หันเข้ากลางคอก)
	QueueColumns = 3,                    -- ยืนรอเป็นแถวละ 3 ตัว
	QueueLateral = 3.2,                  -- ระยะห่างซ้าย-ขวา (× ขนาดหมู)
	QueueRowDepth = 3.8,                 -- ระยะห่างแถวหน้า-หลัง (× ขนาดหมู)

	-- ป้าย +X.XX kg
	BillboardRise = 3.2,
	BillboardSeconds = 1.9,
	BillboardColor = Color3.fromRGB(120, 255, 140),
	HappinessBillboardColor = Color3.fromRGB(255, 136, 196), -- [FoodHappiness 2026-12-14] สีบรรทัด +N ความสุข

	RequiredCountRefresh = 1.0,          -- อัปเดต Attribute FeedRequiredBags บนผู้เล่นทุก (วิ)
	Debug = false,
}
FeedingManager.Config = Config

-- =====================================================================
-- STATE
-- =====================================================================
local hooks = {}            -- ฟังก์ชันจาก PigCareService (GetStation, FarmIdOf, ShowFood, Publish, Notify)
local activeRef = nil       -- ตารางหมูที่ spawn อยู่ (จาก PigService ผ่าน Care.Step)
local sessions = {}         -- [farmId] = รอบการให้อาหารที่กำลังทำงาน
local queued = {}           -- [pig] = entry (หมูที่อยู่ในคิว)
local leaving = {}          -- หมูที่กินเสร็จแล้ว รอเดินหลบจากราง
local nextRequired = 0

local function log(...)
	if Config.Debug then print("[FeedingManager]", ...) end
end

function FeedingManager.Bind(h)
	hooks = h or {}
end

-- =====================================================================
-- อาหาร / กระเป๋า
-- =====================================================================

-- รับได้ทั้ง FoodId ("SweetCorn"), ItemId ("I018") หรือ tier id เก่า ("Standard"/"Veggie"/"Honey"/"Royal")
function FeedingManager.ResolveFood(foodType)
	if type(foodType) ~= "string" then return nil end
	local menu = Config.Food
	if menu[foodType] then return menu[foodType] end
	local legacy = CareConfig.LegacyTierToFood and CareConfig.LegacyTierToFood[foodType]
	if legacy and menu[legacy] then return menu[legacy] end
	for _, food in menu do
		if food.ItemId == foodType then return food end
	end
	return nil
end

-- จำนวนถุงที่ผู้เล่นมี (รวมไอเทมเก่าที่นับแทนกันได้ เช่น I001 อาหารหมูพื้นฐาน = รำข้าว)
function FeedingManager.GetOwnedFoodCount(player, food)
	if type(food) == "string" then food = FeedingManager.ResolveFood(food) end
	if not food then return 0 end
	local total = Economy.GetItemCount(player, food.ItemId)
	for _, legacyId in food.LegacyItemIds or {} do
		total += Economy.GetItemCount(player, legacyId)
	end
	return total
end

-- หักถุงอาหาร n ถุง (ใช้ไอเทมหลักก่อน แล้วค่อยใช้ไอเทมเก่า) — ต้องเช็คว่ามีพอก่อนเรียก
local function takeFood(player, food, n)
	if FeedingManager.GetOwnedFoodCount(player, food) < n then return false end
	local left = n
	local ids = { food.ItemId }
	for _, legacyId in food.LegacyItemIds or {} do table.insert(ids, legacyId) end
	local taken = {}
	for _, id in ids do
		if left <= 0 then break end
		local have = Economy.GetItemCount(player, id)
		local use = math.min(have, left)
		if use > 0 then
			if not Economy.RemoveItem(player, id, use) then
				-- คืนของที่หักไปแล้วถ้ามีปัญหา (ไม่ควรเกิด)
				for rid, q in taken do Economy.AddItem(player, rid, q) end
				return false
			end
			taken[id] = use
			left -= use
		end
	end
	return left <= 0
end

local function refund(player, food, n)
	if not Config.RefundSkipped or n <= 0 or not player or not player.Parent then return end
	local ok = Economy.AddItem(player, food.ItemId, n)
	log("refund", player.Name, food.Id, n, ok)
end

-- =====================================================================
-- หมูในคอก
-- =====================================================================
local function alive(pig)
	return pig and activeRef and pig.Data and activeRef[pig.Data.Id] == pig
		and pig.Brain and pig.Brain.Model and pig.Brain.Model.Parent ~= nil
end

local function penPigs(player, farmId)
	local list = {}
	if not activeRef or type(farmId) ~= "number" then return list end
	for _, pig in activeRef do
		if pig.Owner == player and pig.FarmId == farmId and alive(pig) then
			table.insert(list, pig)
		end
	end
	return list
end

local function hungryPenPigs(player, farmId)
	local list = {}
	for _, pig in penPigs(player, farmId) do
		local hunger = (pig.Data and pig.Data.Hunger) or 0
		if hunger <= Config.MaxHungerToEat then
			table.insert(list, pig)
		end
	end
	return list
end

-- N = จำนวนหมูในคอกที่หิว (ความอิ่ม <= 50%) (= จำนวนถุงที่ต้องใช้ต่อครั้ง)
function FeedingManager.GetRequiredFoodCount(player)
	if not player then return 0 end
	local farmId = player:GetAttribute("FarmId")
	return #hungryPenPigs(player, farmId)
end

local function rarityMultiplier(pig)
	local rarity = (pig.Data and pig.Data.Rarity) or pig.Brain.Model:GetAttribute("Rarity")
	return Config.RarityMultiplier[rarity or ""] or Config.DefaultRarityMultiplier
end
FeedingManager.RarityMultiplierOf = rarityMultiplier

-- =====================================================================
-- จุดกิน / จุดรอ
-- =====================================================================
local function makeSpot(name, position, face, parent)
	local p = Instance.new("Part")
	p.Name = name
	p.Size = V(1, 0.2, 1)
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.CastShadow = false
	p.Transparency = 1
	p.CFrame = CFrame.lookAt(position, V(face.X, position.Y, face.Z))
	p:SetAttribute("FeedingSpot", true)
	p.Parent = parent
	return p
end

-- หา (หรือสร้าง) EatingSpot + QueueSpot ของรางนี้ และทิศที่หันเข้าคอก
local function spotsFor(station)
	if station.FeedSpots and station.FeedSpots.Eating.Parent and station.FeedSpots.Queue.Parent then
		return station.FeedSpots
	end
	local food = station.Food and station.Food.Part
	if not food then return nil end
	local bedding = station.Farm and station.Farm:FindFirstChild("WalkableGround")
	local center = if bedding and bedding:IsA("BasePart") then bedding.Position else food.Position
	local side = food.CFrame.LookVector
	side = V(side.X, 0, side.Z).Unit
	if (center - food.Position):Dot(side) < 0 then side = -side end
	local groundY = if bedding and bedding:IsA("BasePart") then bedding.Position.Y + bedding.Size.Y / 2 else food.Position.Y
	local edge = V(food.Position.X, groundY, food.Position.Z) + side * (food.Size.Z / 2 + 0.22)
	local eating = station.Model:FindFirstChild(Config.EatingSpotName)
	if not (eating and eating:IsA("BasePart")) then
		eating = makeSpot(Config.EatingSpotName, edge, food.Position, station.Model)
	end
	local queue = station.Model:FindFirstChild(Config.QueueSpotName)
	if not (queue and queue:IsA("BasePart")) then
		queue = makeSpot(Config.QueueSpotName, eating.Position + side * Config.QueueBackOffset, food.Position, station.Model)
	end
	station.FeedSpots = { Eating = eating, Queue = queue, Side = side, Face = food.Position }
	return station.FeedSpots
end
FeedingManager.EnsureSpots = spotsFor

-- กันไม่ให้จุดหมายหลุดออกนอกคอก (AI.SeekCare ปฏิเสธจุดนอกคอก)
local function clampToPen(brain, world)
	local p = brain.Pen:PointToObjectSpace(world)
	local ex, ez = math.max(0, brain.Extent.X - 0.3), math.max(0, brain.Extent.Y - 0.3)
	return brain.Pen:PointToWorldSpace(V(math.clamp(p.X, -ex, ex), p.Y, math.clamp(p.Z, -ez, ez)))
end

local function pigScale(brain)
	local ok, s = pcall(function() return brain.Model:GetScale() end)
	return if ok and type(s) == "number" and s > 0 then s else 1
end

-- จุดที่หมูยืนกิน (เว้นระยะจมูกตามขนาดหมู เหมือนสูตร goalFor เดิมใน PigCareService)
local function eatGoal(pig, spots)
	local brain = pig.Brain
	local scale = pigScale(brain)
	local snout = brain.Model:FindFirstChild("Head", true)
	local reach = if snout and snout:IsA("Bone") then math.abs(brain.Root.CFrame:PointToObjectSpace(snout.WorldPosition).Z) else 1.25 * scale
	local gap = math.max(1.42 * scale, reach + 0.70 * scale)
	return clampToPen(brain, spots.Eating.Position + spots.Side * gap), spots.Face
end

-- จุดยืนรอลำดับที่ index (แถวละ QueueColumns ตัว เรียงจาก QueueSpot เข้าไปในคอก)
local LATERAL = { 0, -1, 1, -2, 2 }
local function waitGoal(pig, spots, index)
	local scale = pigScale(pig.Brain)
	local cols = math.max(1, Config.QueueColumns)
	local col = (index - 1) % cols
	local row = math.floor((index - 1) / cols)
	local right = V(-spots.Side.Z, 0, spots.Side.X)
	local pos = spots.Queue.Position
		+ spots.Side * (row * Config.QueueRowDepth * scale)
		+ right * ((LATERAL[col + 1] or 0) * Config.QueueLateral * scale)
	return clampToPen(pig.Brain, pos), spots.Face
end

local function flat(a, b)
	return V(a.X - b.X, 0, a.Z - b.Z).Magnitude
end

-- =====================================================================
-- ป้าย +X.XX kg ลอยขึ้นเหนือหัวหมู
-- =====================================================================
local function showGainBillboard(model, gain, happy)
	local root = model.PrimaryPart
	if not root then return end
	local ext = model:GetExtentsSize()
	local start = V(0, ext.Y * 0.55 + 1.0, 0)
	local bill = Instance.new("BillboardGui")
	bill.Name = "FeedWeightGain"
	-- [FoodHappiness 2026-12-14] มีบรรทัดที่ 2 (+N ความสุข) → ป้ายสูงขึ้น ป้าย kg อยู่ครึ่งบนเหมือนเดิม
	local hasHappy = type(happy) == "number" and happy > 0
	bill.Size = UDim2.fromOffset(160, if hasHappy then 76 else 46)
	bill.AlwaysOnTop = true
	bill.LightInfluence = 0
	bill.MaxDistance = 90
	bill.StudsOffsetWorldSpace = start
	bill.Adornee = root
	local label = Instance.new("TextLabel")
	label.Name = "Gain"
	label.Size = if hasHappy then UDim2.fromScale(1, 46 / 76) else UDim2.fromScale(1, 1)
	label.BackgroundTransparency = 1
	label.Font = Enum.Font.FredokaOne
	label.TextScaled = true
	label.TextColor3 = Config.BillboardColor
	label.Text = string.format("+%.2f kg", gain)
	label.Parent = bill
	local stroke = Instance.new("UIStroke")
	stroke.Color = Color3.fromRGB(16, 40, 20)
	stroke.Thickness = 2.2
	stroke.Parent = label
	local hLabel, hStroke
	if hasHappy then
		-- [FoodHappiness 2026-12-14] บรรทัดความสุข สีชมพู
		hLabel = Instance.new("TextLabel")
		hLabel.Name = "Happy"
		hLabel.Position = UDim2.fromScale(0, 46 / 76)
		hLabel.Size = UDim2.fromScale(1, 30 / 76)
		hLabel.BackgroundTransparency = 1
		hLabel.Font = Enum.Font.FredokaOne
		hLabel.TextScaled = true
		hLabel.TextColor3 = Config.HappinessBillboardColor
		hLabel.Text = string.format("+%d ความสุข", happy)
		hLabel.Parent = bill
		hStroke = Instance.new("UIStroke")
		hStroke.Color = Color3.fromRGB(70, 16, 44)
		hStroke.Thickness = 2
		hStroke.Parent = hLabel
	end
	bill.Parent = model
	local t = Config.BillboardSeconds
	TweenService:Create(bill, TweenInfo.new(t, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
		StudsOffsetWorldSpace = start + V(0, Config.BillboardRise, 0),
	}):Play()
	local fade = TweenInfo.new(t * 0.45, Enum.EasingStyle.Linear, Enum.EasingDirection.In, 0, false, t * 0.55)
	TweenService:Create(label, fade, { TextTransparency = 1 }):Play()
	TweenService:Create(stroke, fade, { Transparency = 1 }):Play()
	if hLabel then
		TweenService:Create(hLabel, fade, { TextTransparency = 1 }):Play()
		TweenService:Create(hStroke, fade, { Transparency = 1 }):Play()
	end
	Debris:AddItem(bill, t + 0.25)
end

-- =====================================================================
-- คิว
-- =====================================================================
local function setStationAttrs(s)
	local model = s.Station.Model
	model:SetAttribute("IsFeeding", s.Active == true)
	model:SetAttribute("FoodRemaining", math.max(0, s.Remaining))
	model:SetAttribute("FoodTotal", s.Total)
	model:SetAttribute("FeedFoodId", if s.Active then s.Food.Id else nil)
	if hooks.ShowFood then
		hooks.ShowFood(s.FarmId, math.max(0, s.Remaining), s.Total, s.Food.Id)
	end
end

-- คืนหมูให้ PigAI ควบคุมตามปกติ
local function release(pig, stepAway)
	queued[pig] = nil
	local brain = pig.Brain
	if not brain then return end
	brain.FeedHold = nil
	if brain.Model and brain.Model.Parent then
		brain.Model:SetAttribute("FeedQueueState", nil)
		if brain.Model:GetAttribute("CareState") == "FeedQueue" or brain.Model:GetAttribute("CareState") == "Eating" then
			brain.Model:SetAttribute("CareState", nil)
		end
	end
	if brain.CareAction == "FeedQueueWait" or brain.CareAction == "Eating" then
		AI.CancelCare(brain, os.clock())
	end
	if stepAway and alive(pig) then
		table.insert(leaving, { Pig = pig, Until = os.clock() + Config.LeaveSeconds })
	end
end

local finish

local function consume(s)
	s.Remaining -= 1
	setStationAttrs(s)
	if s.Remaining <= 0 then finish(s, "Done") end
end

-- ข้ามหมูตัวนี้ (ไม่ได้กิน) + คืนถุง 1 ถุง
local function skip(s, entry, reason)
	if entry.Done then return end
	entry.Done = true
	log("skip", entry.Pig.Data and entry.Pig.Data.Id, reason)
	release(entry.Pig, false)
	s.Skipped += 1
	refund(s.Player, s.Food, 1)
	consume(s)
end

-- หมูกินเสร็จ → เพิ่มน้ำหนัก / ความอิ่ม / ป้าย +kg
local function applyMeal(pig, food)
	local data, model = pig.Data, pig.Brain.Model
	local gain = math.round(food.WeightGainKg * 100) / 100
	local before = data.CurrentWeight or 0
	Progression.AddFeedWeightBonus(data, model, gain, 0)
	data.Hunger = math.clamp((data.Hunger or 0) + Config.HungerGain, 0, 100)
	-- [FoodHappiness 2026-12-14] ความสุขเพิ่มตามระดับอาหาร (FoodMenu[x].Happiness) — ไม่มีค่า → ใช้ Config.HappinessGain
	local happy = tonumber(food.Happiness) or Config.HappinessGain
	local happyBefore = data.Happiness or 80
	data.Happiness = math.clamp(happyBefore + happy, 0, 100)
	if hooks.Publish then hooks.Publish(pig) end
	showGainBillboard(model, gain, happy)
	model:SetAttribute("LastFeedFoodId", food.Id)
	return gain, before, happy, happyBefore
end

local function rewardMeal(player, pigId, food, gain)
	farmExp(player, FarmLevelConfig.FeedExp[food.Id], "Feed", pigId)
end

function FeedingManager.FeedOne(player, pig, foodId)
	if not alive(pig) or pig.Owner ~= player then return false, "Denied" end
	if (pig.Data.Hunger or 100) >= 50 then return false, "FeedTooFull" end
	if FeedingManager.IsQueued(pig) or pig.Brain.ShowerReserved then return false, "CareBusy" end
	local food = if type(foodId) == "string" then Config.Food[foodId] else nil
	if not food then return false, "Invalid" end
	if not takeFood(player, food, 1) then return false, "FeedNoFood" end
	local gain = applyMeal(pig, food)
	rewardMeal(player, pig.Data.Id, food, gain)
	return true, "FeedSuccess"
end

local function serve(s, entry)
	if entry.Done then return end
	entry.Done = true
	local pig = entry.Pig
	local data = pig.Data
	local gain, before, happy, happyBefore = applyMeal(pig, s.Food)
	s.Served += 1
	rewardMeal(s.Player, data.Id, s.Food, gain)
	table.insert(s.Log, { PigId = data.Id, Rarity = data.Rarity, Mult = 1.0, Gain = gain, Before = before, After = data.CurrentWeight, Happy = happy, HappyBefore = happyBefore, HappyAfter = data.Happiness })
	log("serve", data.Id, data.Rarity, gain, before, "->", data.CurrentWeight)
	release(pig, true)
	consume(s)
end

finish = function(s, reason)
	if not s.Active then return end
	s.Active = false
	-- คืนหมูที่ยังค้างอยู่
	for _, e in s.Entries do
		if not e.Done then release(e.Pig, false) end
	end
	-- อาหารที่เหลือ (timeout / ผู้เล่นออก) คืนเป็นถุง
	if s.Remaining > 0 then refund(s.Player, s.Food, s.Remaining) end
	s.Remaining = 0
	sessions[s.FarmId] = nil
	setStationAttrs(s)
	s.Station.Model:SetAttribute("LastFeedResult", ("%s:%d/%d"):format(reason, s.Served, s.Total))
	if hooks.Notify and s.Player and s.Player.Parent then
		hooks.Notify(s.Player, true, ("FeedDone:%s:%d:%d"):format(s.Food.Id, s.Served, s.Total), s.FarmId)
	end
	log("finish", s.FarmId, reason, s.Served, s.Skipped)
end

-- =====================================================================
-- API: เทอาหารลงราง
-- =====================================================================
function FeedingManager.FeedTrough(player, troughModel, foodType)
	if typeof(player) ~= "Instance" or not player:IsA("Player") then return false, "Invalid" end
	local farmId = hooks.FarmIdOf and hooks.FarmIdOf(troughModel)
	local station = farmId and hooks.GetStation and hooks.GetStation(farmId)
	if not station then return false, "Invalid" end
	local food = FeedingManager.ResolveFood(foodType)
	if not food then return false, "InvalidFood" end
	-- ล็อก: ระหว่างหมูกำลังกิน ห้ามเทเพิ่ม
	if sessions[farmId] then return false, "FeedingBusy" end
	if not activeRef then return false, "Wait" end
	local allPigs = penPigs(player, farmId)
	if #allPigs == 0 then return false, "NoPigs" end
	local pigs = hungryPenPigs(player, farmId)
	local n = #pigs
	if n == 0 then return false, "AllPigsFull" end
	local have = FeedingManager.GetOwnedFoodCount(player, food)
	if have < n then return false, ("NotEnoughFood:%s:%d:%d"):format(food.Id, have, n) end
	if not takeFood(player, food, n) then return false, ("NotEnoughFood:%s:%d:%d"):format(food.Id, have, n) end

	local spots = spotsFor(station)
	if not spots then
		refund(player, food, n)
		return false, "Invalid"
	end

	local now = os.clock()
	-- ตัวที่อยู่ใกล้รางที่สุดได้กินก่อน (เดินน้อยสุด)
	table.sort(pigs, function(a, b)
		return flat(a.Brain.Root.Position, spots.Eating.Position) < flat(b.Brain.Root.Position, spots.Eating.Position)
	end)
	local s = {
		Active = true, FarmId = farmId, Station = station, Player = player, Food = food,
		Total = n, Remaining = n, Served = 0, Skipped = 0, Entries = {}, Log = {},
		StartedAt = now, Deadline = now + Config.SessionBaseTimeout + Config.SeekTimeout + Config.EatMaxSeconds,
	}
	sessions[farmId] = s
	for _, pig in pigs do
		local entry = { Pig = pig, State = "Seeking", Since = now, NextTry = 0, Done = false }
		queued[pig] = entry
		local brain = pig.Brain
		brain.FeedHold = true
		-- [LM002 fix 2026-12-09] ยกเลิกโชว์แปลงร่างที่กำลังเล่นอยู่ (Sleigh/AeroJet/Tiger) → client พากลับเป็นร่างหมูเอง
		if brain.Action or brain.PendingAction then AI.CancelAction(brain, now) end
		AI.CancelCare(brain, now)          -- ยกเลิกการเดินไปกินน้ำที่ค้างอยู่ (PigCareService จะ detach ticket เอง)
		AI.WakeForCare(brain, now)
		brain.Model:SetAttribute("FeedQueueState", "Seeking")
		brain.Model:SetAttribute("CareState", "FeedQueue")
		table.insert(s.Entries, entry)
	end
	setStationAttrs(s)
	log("start", player.Name, farmId, food.Id, n)
	return true, ("FeedStarted:%s:%d"):format(food.Id, n)
end

-- =====================================================================
-- อัปเดตทุก tick (เรียกจาก PigCareService.Step)
-- =====================================================================
local function stepSession(s, now)
	-- 1) กันรางค้างตลอดกาล
	if now >= s.Deadline then
		finish(s, "Timeout")
		return
	end

	local spots = spotsFor(s.Station)
	if not spots then finish(s, "NoSpots"); return end

	-- 2) หมูทุกตัวเดินไปกินที่รางพร้อมกัน (ซ้อนกันได้เฉพาะตอนกินข้าว)
	for i = #s.Entries, 1, -1 do
		local e = s.Entries[i]
		if e.Done then
			table.remove(s.Entries, i)
		elseif e.Removed or not alive(e.Pig) or e.Pig.Brain.ShowerReserved then
			table.remove(s.Entries, i)
			skip(s, e, "Gone")
			if not s.Active then return end
		else
			local brain = e.Pig.Brain
			brain.FeedHold = true
			if e.State == "Seeking" then
				if brain.Action == "Eating" then
					e.State, e.EatStart = "Eating", now
					brain.Model:SetAttribute("FeedQueueState", "Eating")
					brain.Model:SetAttribute("CareState", "Eating")
				elseif (brain.Action or brain.PendingAction) and not brain.CareRoute then
					AI.CancelAction(brain, now)
				elseif now - e.Since > Config.SeekTimeout
					and not (brain.CareRoute and (brain.MoveSpeed or 0) > 0.2 and now - e.Since <= Config.SeekTimeoutMoving) then
					table.remove(s.Entries, i)
					skip(s, e, "SeekTimeout")
					if not s.Active then return end
				elseif not brain.CareRoute and now >= e.NextTry then
					e.NextTry = now + Config.SeekRetryInterval
					if brain.State == "Sleeping" or brain.State == "LyingDown" then
						AI.WakeForCare(brain, now)
					elseif not brain.Action and not brain.PendingAction and brain.State ~= "WakingUp" then
						local goal, face = eatGoal(e.Pig, spots)
						AI.SeekCare(brain, "Eating", goal, face, now)
					end
				end
			elseif e.State == "Eating" then
				if brain.Action ~= "Eating" or now - e.EatStart >= Config.EatMaxSeconds then
					if brain.Action == "Eating" then AI.CancelAction(brain, now) end
					table.remove(s.Entries, i)
					serve(s, e)
					if not s.Active then return end
				end
			end
		end
	end

	if s.Active and #s.Entries == 0 then
		finish(s, "Empty")
	end
end

function FeedingManager.Step(active, now)
	activeRef = active
	for _, s in sessions do
		if s.Active then
			local ok, err = pcall(stepSession, s, now)
			if not ok then
				warn("[FeedingManager] step error: " .. tostring(err))
				pcall(finish, s, "Error")
			end
		end
	end
	-- หมูที่กินเสร็จแล้ว เดินหลบจากรางให้ตัวถัดไป
	for i = #leaving, 1, -1 do
		local l = leaving[i]
		local pig = l.Pig
		if not alive(pig) or now > l.Until or queued[pig] then
			table.remove(leaving, i)
		elseif not pig.Brain.Action and not pig.Brain.CareRoute then
			local station = hooks.GetStation and hooks.GetStation(pig.FarmId)
			local from = station and station.Food and station.Food.Part.Position or pig.Brain.Root.Position
			if AI.StepAway(pig.Brain, from, now) then table.remove(leaving, i) end
		end
	end
	-- จำนวนถุงที่ต้องใช้ (ให้ UI รางอาหารแสดง)
	if now >= nextRequired then
		nextRequired = now + Config.RequiredCountRefresh
		for _, player in Players:GetPlayers() do
			local n = FeedingManager.GetRequiredFoodCount(player)
			if player:GetAttribute("FeedRequiredBags") ~= n then player:SetAttribute("FeedRequiredBags", n) end
		end
	end
end

function FeedingManager.IsQueued(pig)
	return queued[pig] ~= nil
end

-- เรียกจาก PigCareService.Remove (หมูถูกขาย/เก็บ/despawn)
function FeedingManager.RemovePig(pig)
	local e = queued[pig]
	if e then e.Removed = true end
	queued[pig] = nil
	if pig and pig.Brain then pig.Brain.FeedHold = nil end
	for i = #leaving, 1, -1 do
		if leaving[i].Pig == pig then table.remove(leaving, i) end
	end
end

-- เรียกจาก PigCareService.ReleaseFarm (ผู้เล่นออกจากเกม)
function FeedingManager.CancelForPlayer(player)
	for _, s in sessions do
		if s.Player == player then finish(s, "PlayerLeft") end
	end
end

-- สถานะของราง (ใช้ตอนทดสอบ/ดีบัก)
function FeedingManager.GetSession(farmId)
	local s = sessions[farmId]
	if not s then return nil end
	local order = {}
	for _, e in s.Entries do table.insert(order, e.Pig.Data.Id) end
	local first = s.Entries[1]
	return { FoodId = s.Food.Id, Total = s.Total, Remaining = s.Remaining, Served = s.Served, Skipped = s.Skipped,
		Current = first and first.Pig.Data.Id, CurrentState = first and first.State, Order = order, Log = s.Log }
end

-- =====================================================================
-- API: น้ำหนักแรกเกิด
-- หมูที่สร้างผ่าน PigDataStore.Create (ซื้อ/ผสมพันธุ์/หมูเริ่มต้น) สุ่มให้แล้วอัตโนมัติ
-- ฟังก์ชันนี้ไว้สำหรับทางสร้างหมูอื่น ๆ — จะไม่ทับค่าที่มีอยู่แล้ว และไม่แตะหมูเก่าที่โตแล้ว
-- =====================================================================
function FeedingManager.RegisterNewPig(pigModel)
	if typeof(pigModel) ~= "Instance" or not activeRef then return nil end
	for _, pig in activeRef do
		if pig.Brain and pig.Brain.Model == pigModel then
			local data = pig.Data
			local state = data and data.GrowthState
			if not state then return nil end
			if type(state.BirthWeight) ~= "number" and (state.EffectiveGrowthSeconds or 0) <= 0 then
				state.BirthWeight = Progression.RollBirthWeight()
				Progression.UpdateWeight(data)
				Progression.Publish(data, pigModel)
			end
			return state.BirthWeight
		end
	end
	return nil
end

return FeedingManager
