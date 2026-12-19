--!strict
--[[ [Forage 2026-12-19] ระบบหาของป่า + ร้านรับซื้อของป่า (ก้อนที่ 1 ของเอกสาร "หาของป่า ทำอาหาร และรายได้เสริม")
  Studio path: ReplicatedStorage.Shared.Config.ForageConfig

  - วัตถุดิบ ING_* 16 ชนิด ลงทะเบียนใน MaterialRegistry (ใช้กระเป๋าแท็บ "วัตถุดิบ" เดิม, เซฟใน Economy.Materials)
  - 4 โซน อยู่ในแมพเดิม (เกาะลอยฟ้า ห่างจากฟาร์ม) วาร์ปพร้อมคัตซีนบิน ไม่ย้ายเซิร์ฟ
  - จุดเก็บ (Tag "ForageNode") คูลดาวน์แยกตามผู้เล่น, หมูติดตาม +1 ชิ้น 20%, จุดวิบวับ x3
  - ร้านรับซื้อ + Hot Item ประจำชั่วโมง (สุ่มจากเลขชั่วโมง ตรงกันทุกเซิร์ฟ) x1.5–2.0

  ไอคอน: ห้าม emoji — owner จะส่งรูปให้เอง (อัปโหลดแล้วใส่ id ใน Icons / MaterialRegistry) ห้ามเจนเอง
]]

local Config = {}

-- ============================================================ วัตถุดิบ (16 ชนิด)
-- SellPrice = ราคาที่ร้านรับซื้อของป่าจ่าย (ก่อนคูณ Hot Item)
-- Source: "Forage" = เก็บจากป่า, "Shop" = ซื้อจากร้านฟาร์ม (ก้อนที่ 2: หม้อต้ม/ร้านวัตถุดิบ)
Config.Ingredients = {
	-- ร้านค้าฟาร์ม
	ING_FLOUR          = { Zone = 0, Rare = false, Source = "Shop",   BuyPrice = 40, SellPrice = 10 },
	ING_MILK           = { Zone = 0, Rare = false, Source = "Shop",   BuyPrice = 50, SellPrice = 12 },
	-- โซน 1 ทุ่งหญ้ารอบฟาร์ม
	ING_WILD_BERRY     = { Zone = 1, Rare = false, Source = "Forage", SellPrice = 25 },
	ING_WILD_CARROT    = { Zone = 1, Rare = false, Source = "Forage", SellPrice = 25 },
	ING_HONEY          = { Zone = 1, Rare = false, Source = "Forage", SellPrice = 35 },
	ING_GOLDEN_BERRY   = { Zone = 1, Rare = true,  Source = "Forage", SellPrice = 180 },
	-- โซน 2 ป่าสนเงียบสงบ
	ING_WHITE_MUSHROOM = { Zone = 2, Rare = false, Source = "Forage", SellPrice = 60 },
	ING_ACORN          = { Zone = 2, Rare = false, Source = "Forage", SellPrice = 65 },
	ING_HERB           = { Zone = 2, Rare = false, Source = "Forage", SellPrice = 70 },
	ING_BLACK_TRUFFLE  = { Zone = 2, Rare = true,  Source = "Forage", SellPrice = 300 },
	-- โซน 3 ลำธารและถ้ำคริสตัล
	ING_LOTUS_LEAF     = { Zone = 3, Rare = false, Source = "Forage", SellPrice = 150 },
	ING_COOL_MINT      = { Zone = 3, Rare = false, Source = "Forage", SellPrice = 150 },
	ING_CRYSTAL_DEW    = { Zone = 3, Rare = true,  Source = "Forage", SellPrice = 450 },
	-- โซน 4 เนินเขาเพลิง / ยอดเมฆ
	ING_SUN_CHILI      = { Zone = 4, Rare = false, Source = "Forage", SellPrice = 350 },
	ING_CLOUD_PEACH    = { Zone = 4, Rare = false, Source = "Forage", SellPrice = 400 },
	ING_PHOENIX_FRUIT  = { Zone = 4, Rare = true,  Source = "Forage", SellPrice = 1000 },
}

-- ลำดับแสดงผลในร้าน/กระเป๋า
Config.IngredientOrder = {
	"ING_WILD_BERRY", "ING_WILD_CARROT", "ING_HONEY", "ING_GOLDEN_BERRY",
	"ING_WHITE_MUSHROOM", "ING_ACORN", "ING_HERB", "ING_BLACK_TRUFFLE",
	"ING_LOTUS_LEAF", "ING_COOL_MINT", "ING_CRYSTAL_DEW",
	"ING_SUN_CHILI", "ING_CLOUD_PEACH", "ING_PHOENIX_FRUIT",
	"ING_FLOUR", "ING_MILK",
}

-- ============================================================ จุดเก็บ (NodeType -> ตารางของ)
-- Weight รวมไม่จำเป็นต้องเท่ากับ 100; Min/Max = จำนวนต่อครั้ง
Config.LootTables = {
	-- โซน 1
	BerryBush = {
		{ Id = "ING_WILD_BERRY", Weight = 75, Min = 1, Max = 2 },
		{ Id = "ING_HONEY", Weight = 20, Min = 1, Max = 1 },
		{ Id = "ING_GOLDEN_BERRY", Weight = 5, Min = 1, Max = 1 },
	},
	CarrotPatch = {
		{ Id = "ING_WILD_CARROT", Weight = 80, Min = 1, Max = 2 },
		{ Id = "ING_WILD_BERRY", Weight = 15, Min = 1, Max = 1 },
		{ Id = "ING_GOLDEN_BERRY", Weight = 5, Min = 1, Max = 1 },
	},
	FallenHive = {
		{ Id = "ING_HONEY", Weight = 80, Min = 1, Max = 2 },
		{ Id = "ING_WILD_CARROT", Weight = 15, Min = 1, Max = 1 },
		{ Id = "ING_GOLDEN_BERRY", Weight = 5, Min = 1, Max = 1 },
	},
	-- [ForageMap 2026-12-19] แมพ ForageMap_1_Meadow: ตอไม้รวงผึ้งป่า (เหมือน FallenHive) + พุ่มเบอร์รีประกายทอง (จุดลับ)
	HoneyHive = {
		{ Id = "ING_HONEY", Weight = 80, Min = 1, Max = 2 },
		{ Id = "ING_WILD_CARROT", Weight = 15, Min = 1, Max = 1 },
		{ Id = "ING_GOLDEN_BERRY", Weight = 5, Min = 1, Max = 1 },
	},
	GoldenBerryBush = {
		{ Id = "ING_GOLDEN_BERRY", Weight = 60, Min = 1, Max = 1 },
		{ Id = "ING_WILD_BERRY", Weight = 40, Min = 2, Max = 3 },
	},
	-- โซน 2
	MushroomLog = {
		{ Id = "ING_WHITE_MUSHROOM", Weight = 70, Min = 1, Max = 2 },
		{ Id = "ING_HERB", Weight = 22, Min = 1, Max = 2 },
		{ Id = "ING_BLACK_TRUFFLE", Weight = 8, Min = 1, Max = 1 },
	},
	TreeRoot = {
		{ Id = "ING_ACORN", Weight = 65, Min = 1, Max = 2 },
		{ Id = "ING_HERB", Weight = 27, Min = 1, Max = 1 },
		{ Id = "ING_BLACK_TRUFFLE", Weight = 8, Min = 1, Max = 1 },
	},
	-- โซน 3
	WaterPlant = {
		{ Id = "ING_LOTUS_LEAF", Weight = 62, Min = 1, Max = 2 },
		{ Id = "ING_COOL_MINT", Weight = 30, Min = 1, Max = 1 },
		{ Id = "ING_CRYSTAL_DEW", Weight = 8, Min = 1, Max = 1 },
	},
	DewCrystal = {
		{ Id = "ING_COOL_MINT", Weight = 62, Min = 1, Max = 2 },
		{ Id = "ING_LOTUS_LEAF", Weight = 28, Min = 1, Max = 1 },
		{ Id = "ING_CRYSTAL_DEW", Weight = 10, Min = 1, Max = 1 },
	},
	-- โซน 4
	GlowBush = {
		{ Id = "ING_SUN_CHILI", Weight = 65, Min = 1, Max = 1 },
		{ Id = "ING_CLOUD_PEACH", Weight = 27, Min = 1, Max = 1 },
		{ Id = "ING_PHOENIX_FRUIT", Weight = 8, Min = 1, Max = 1 },
	},
	MysticFlower = {
		{ Id = "ING_CLOUD_PEACH", Weight = 65, Min = 1, Max = 1 },
		{ Id = "ING_SUN_CHILI", Weight = 27, Min = 1, Max = 1 },
		{ Id = "ING_PHOENIX_FRUIT", Weight = 8, Min = 1, Max = 1 },
	},
}

-- ชื่อจุดเก็บ (ProximityPrompt.ObjectText)
Config.NodeNames = {
	BerryBush = { TH = "พุ่มเบอร์รี", EN = "Berry Bush" },
	CarrotPatch = { TH = "กอแครอทป่า", EN = "Wild Carrot Patch" },
	FallenHive = { TH = "รวงผึ้งตก", EN = "Fallen Beehive" },
	HoneyHive = { TH = "ตอไม้รวงผึ้งป่า", EN = "Wild Honey Hive" },
	GoldenBerryBush = { TH = "พุ่มเบอร์รีประกายทอง", EN = "Golden Berry Bush" },
	MushroomLog = { TH = "ขอนไม้ผุ", EN = "Mossy Log" },
	TreeRoot = { TH = "โคนต้นไม้ใหญ่", EN = "Giant Tree Root" },
	WaterPlant = { TH = "กอพืชริมน้ำ", EN = "Waterside Plants" },
	DewCrystal = { TH = "ผลึกน้ำค้าง", EN = "Dew Crystal" },
	GlowBush = { TH = "พุ่มไม้เรืองแสง", EN = "Glowing Bush" },
	MysticFlower = { TH = "ดอกไม้บนยอดเนิน", EN = "Summit Flower" },
}

-- ============================================================ โซน (4 โซน)
-- Cooldown = วินาที ต่อจุด ต่อผู้เล่น; UnlockFarmLevel = เลเวลฟาร์ม (FarmExpLevel) ที่ปลดล็อกโซน
-- Center = จุดกลางเกาะในแมพเดิม (BuildForageZones สร้างเกาะลอยฟ้าตรงนี้) — ปรับได้ถ้าชนของในแมพ
Config.Zones = {
	{
		Id = "Meadow", Order = 1, Cooldown = 60, UnlockFarmLevel = 1,
		NameTH = "ทุ่งหญ้ารอบฟาร์ม", NameEN = "Farm Meadow",
		Nodes = { BerryBush = 4, CarrotPatch = 4, FallenHive = 2 },
		-- [ForageMap 2026-12-19] แมพเต็ม 550x550 แทนเกาะลอยฟ้า: workspace.ForageMap_1_Meadow (BuildForageMap_Meadow)
		-- วาร์ปลงที่ MapName.AirshipDock.TeleportTarget, ออกนอกโซนเมื่อห่างศูนย์กลางเกิน LeaveRadius
		MapName = "ForageMap_1_Meadow", LeaveRadius = 420,
		Center = Vector3.new(8000, 0, 0),
		Palette = { Ground = Color3.fromRGB(122, 196, 88), Cliff = Color3.fromRGB(150, 112, 74), Sky = Color3.fromRGB(150, 214, 255) },
	},
	{
		Id = "PineForest", Order = 2, Cooldown = 90, UnlockFarmLevel = 5,
		NameTH = "ป่าสนเงียบสงบ", NameEN = "Quiet Pine Forest",
		Nodes = { MushroomLog = 5, TreeRoot = 4 },
		Center = Vector3.new(1400, 420, -1400),
		Palette = { Ground = Color3.fromRGB(82, 150, 82), Cliff = Color3.fromRGB(116, 90, 66), Sky = Color3.fromRGB(176, 216, 200) },
	},
	{
		Id = "CrystalCreek", Order = 3, Cooldown = 120, UnlockFarmLevel = 10,
		NameTH = "ลำธารและถ้ำคริสตัล", NameEN = "Crystal Creek & Cave",
		Nodes = { WaterPlant = 5, DewCrystal = 4 },
		Center = Vector3.new(-1400, 420, 1400),
		Palette = { Ground = Color3.fromRGB(110, 196, 170), Cliff = Color3.fromRGB(110, 120, 150), Sky = Color3.fromRGB(170, 220, 250) },
	},
	{
		Id = "EmberPeak", Order = 4, Cooldown = 180, UnlockFarmLevel = 18,
		NameTH = "เนินเขาเพลิง / ยอดเมฆ", NameEN = "Ember Hills & Cloud Peak",
		Nodes = { GlowBush = 5, MysticFlower = 4 },
		Center = Vector3.new(1400, 420, 1400),
		Palette = { Ground = Color3.fromRGB(226, 148, 92), Cliff = Color3.fromRGB(150, 84, 60), Sky = Color3.fromRGB(255, 206, 170) },
	},
}
Config.ZonesById = {} :: { [string]: any }
for _, z in ipairs(Config.Zones) do Config.ZonesById[z.Id] = z end

Config.IslandRadius = 110          -- รัศมีเกาะ (studs)
Config.NodeTag = "ForageNode"      -- CollectionService tag
Config.WorldFolderName = "ForageZones" -- workspace.World.ForageZones

-- ============================================================ เก็บของ
Config.CollectHoldSeconds = 1.2
Config.CollectMaxDistance = 12        -- ProximityPrompt + ตรวจซ้ำฝั่ง server
Config.CompanionBonusChance = 0.20    -- หมูติดตาม: โอกาส +1 ชิ้น
Config.CompanionAlertRadius = 40      -- หมูติดตามขึ้นป้าย "!" เมื่อเข้าใกล้จุดวิบวับ
Config.CollectRateLimit = 0.5         -- วินาทีขั้นต่ำระหว่างการเก็บ 2 ครั้งของผู้เล่นเดียวกัน

-- จุดวิบวับ (Sparkling Node): ทุก 5–10 นาที สุ่ม 2–3 จุดทั้งแมพ, คนแรกที่เก็บได้ x3 หรือการันตีของแรร์
Config.Sparkle = {
	IntervalMin = 300, IntervalMax = 600,
	CountMin = 2, CountMax = 3,
	LifeSeconds = 150,        -- ถ้าไม่มีใครเก็บ หายไปเองหลังเวลานี้
	Multiplier = 3,
	GuaranteeRareChance = 0.35, -- โอกาสที่จะได้ "ของแรร์ประจำโซน 1 ชิ้น" แทน x3
}

-- ============================================================ วาร์ป + คัตซีน
Config.Warp = {
	Cooldown = 4,             -- วินาที กันกดรัว
	TeleportDelay = 1.1,      -- server ย้ายตัวหลังเริ่มคัตซีนกี่วินาที (จอปิดอยู่)
	-- คัตซีนบิน (ฝั่ง client) — ภาพเป็น placeholder ชั่วคราว รอรูปใหม่จาก owner
	-- ใส่ asset id ของรูปใหม่ที่นี่ได้เลย (ว่าง = ใช้ภาพชั่วคราวใน Icons)
	Cutscene = {
		FadeIn = 0.35, Fly = 2.4, FadeOut = 0.55,
		VehicleImage = "",          -- รูปพาหนะที่บิน (owner จะส่งให้ใหม่)
		BackgroundImage = "",       -- ฉากหลังท้องฟ้า (owner จะส่งให้ใหม่)
		CloudImage = "",            -- ก้อนเมฆลอยผ่าน
		ZoneArt = {                 -- ภาพปลายทางแต่ละโซน (ถ้ามี)
			Meadow = "", PineForest = "", CrystalCreek = "", EmberPeak = "",
		},
	},
}

-- ============================================================ ร้านรับซื้อของป่า + Hot Item
Config.Shop = {
	HotPeriod = 3600,             -- เปลี่ยน Hot Item ทุกชั่วโมง
	HotMultMin = 1.5, HotMultMax = 2.0,
	HotPool = {                   -- ของที่สุ่มเป็น Hot ได้ (ของป่าทั้งหมด ไม่รวมของร้าน)
		"ING_WILD_BERRY", "ING_WILD_CARROT", "ING_HONEY", "ING_GOLDEN_BERRY",
		"ING_WHITE_MUSHROOM", "ING_ACORN", "ING_HERB", "ING_BLACK_TRUFFLE",
		"ING_LOTUS_LEAF", "ING_COOL_MINT", "ING_CRYSTAL_DEW",
		"ING_SUN_CHILI", "ING_CLOUD_PEACH", "ING_PHOENIX_FRUIT",
	},
	MaxSellPerRequest = 9999,
	SellRateLimit = 0.25,
}

-- Hot Item ของชั่วโมงที่ hourKey — คำนวณได้ทั้ง server/client ตรงกันทุกเซิร์ฟ
function Config.HotFor(hourKey: number): (string, number)
	local rng = Random.new(hourKey * 7919 + 1337)
	local pool = Config.Shop.HotPool
	local id = pool[rng:NextInteger(1, #pool)]
	local steps = rng:NextInteger(0, 10) -- 1.50, 1.55, ... 2.00
	local mult = Config.Shop.HotMultMin + (Config.Shop.HotMultMax - Config.Shop.HotMultMin) * steps / 10
	return id, math.floor(mult * 100 + 0.5) / 100
end

function Config.SellPrice(id: string, hourKey: number): number
	local ing = Config.Ingredients[id]
	if not ing then return 0 end
	local hotId, mult = Config.HotFor(hourKey)
	local p = ing.SellPrice
	if hotId == id then p = math.floor(p * mult + 0.5) end
	return p
end

-- ============================================================ ไอคอน UI (รูปเจนใหม่, ห้าม emoji)
-- รูปจาก owner (ยังไม่ส่ง) — อัปโหลดแล้วใส่ id; ว่าง = ปุ่มแสดงข้อความแทน
Config.Icons = {
	Forage = "",        -- ปุ่ม HUD "หาของป่า" (ตะกร้า)
	ReturnHome = "",    -- ปุ่มวาร์ปกลับฟาร์ม
	SellShop = "",      -- ร้านรับซื้อ
	Hot = "",           -- ป้าย Hot Item
	Sparkle = "",       -- ป้ายจุดวิบวับ
	Alert = "",         -- "!" ของหมูติดตาม
	Companion = "",     -- หมูติดตาม
	Lock = "",          -- โซนล็อก
	Timer = "",         -- คูลดาวน์
	Coin = "",          -- เหรียญ (ถ้าว่าง ใช้ไอคอนเหรียญเดิมของเกม)
	Zone_Meadow = "", Zone_PineForest = "", Zone_CrystalCreek = "", Zone_EmberPeak = "",
	-- ภาพคัตซีนชั่วคราว (placeholder) — แทนที่ด้วยรูปใหม่ของ owner ใน Warp.Cutscene
	CutsceneCloud = "", CutsceneVehiclePlaceholder = "",
}

return Config
