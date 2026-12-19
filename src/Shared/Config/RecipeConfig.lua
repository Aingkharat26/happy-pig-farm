--!nonstrict
--[[ [Cooking 2026-12-19] RecipeConfig — สูตรอาหาร 30 เมนู + อาหารเสีย + มินิเกมทำอาหาร + อาหารโปรดของหมู
  Studio path: ReplicatedStorage.Shared.Config.RecipeConfig (ModuleScript)

  - Recipes[F001..F030]: TH/EN, Tier 1-4, CookTime (วินาที), Value (ราคาอ้างอิงสำหรับก้อนที่ 3), Ingredients {ING_*=จำนวน}
    Icon = รูปของ owner (ForageIconIds.Foods) — ห้าม emoji
  - อาหารที่ทำสำเร็จเก็บใน Economy.Materials (ผ่าน MaterialRegistry, Cooked = true) => โผล่ในกระเป๋าแท็บ "วัตถุดิบ"
    อาหารที่ทำสำเร็จ "ไม่ขาย" ที่ร้านรับซื้อของป่า (ร้านนั้นรับเฉพาะ ForageConfig.Ingredients)
  - FailedDishes: ทำพลาด = เสียวัตถุดิบ + ได้ "อาหารเสีย" ตาม Tier ขายทิ้งได้อย่างเดียว (ที่ครัว)
    Icon ว่างไว้ก่อน (owner จะส่งรูปมา) — UI แสดงเป็นตัวหนังสือแทน
  - Minigame: 3 ด่าน (เตาไฟ -> คนหม้อ -> ใส่วัตถุดิบ) เวลารวม = CookTime, ยากขึ้นตาม Tier
  - Favorites: อาหารโปรดของหมูแต่ละสายพันธุ์ (SpeciesId) ใช้ตอนป้อนอาหาร (ระบบ Bond)
]]
local Shared = script.Parent
local okIcons, ForageIconIds = pcall(require, Shared:WaitForChild("ForageIconIds"))
local FOOD_ICONS = if okIcons and type(ForageIconIds) == "table" and ForageIconIds.Foods then ForageIconIds.Foods else {}

local Config = {}

-- Id, EN, TH, Tier, CookTime, Value, Ingredients
local RAW = {
	{ "F001", "Wild Carrot Salad", "สลัดแครอทป่า", 1, 10, 120, { ING_WILD_CARROT = 2 } },
	{ "F002", "Wild Berry Juice", "น้ำเบอร์รีปั่น", 1, 10, 150, { ING_WILD_BERRY = 2, ING_HONEY = 1 } },
	{ "F003", "Honey Bread", "ขนมปังน้ำผึ้ง", 1, 10, 180, { ING_FLOUR = 1, ING_HONEY = 2 } },
	{ "F004", "Warm Honey Milk", "นมอุ่นน้ำผึ้ง", 1, 10, 160, { ING_MILK = 1, ING_HONEY = 1 } },
	{ "F005", "Red Berry Pie", "พายเบอร์รีแดง", 1, 10, 200, { ING_FLOUR = 1, ING_WILD_BERRY = 2 } },
	{ "F006", "Honey Carrot Soup", "ซุปแครอทน้ำผึ้ง", 1, 10, 260, { ING_WILD_CARROT = 2, ING_MILK = 1, ING_HONEY = 1 } },
	{ "F007", "Berry Milk Pudding", "พุดดิ้งนมเบอร์รี", 1, 10, 220, { ING_MILK = 1, ING_WILD_BERRY = 1, ING_HONEY = 1 } },
	{ "F008", "Crispy Carrot Cake", "เค้กแครอทอบกรอบ", 1, 10, 280, { ING_WILD_CARROT = 2, ING_FLOUR = 1, ING_MILK = 1 } },
	{ "F009", "Creamy Mushroom Soup", "ซุปครีมเห็ดขาว", 2, 15, 350, { ING_WHITE_MUSHROOM = 2, ING_MILK = 1 } },
	{ "F010", "Honey Roasted Acorns", "ลูกโอ๊กคั่วน้ำผึ้ง", 2, 15, 380, { ING_ACORN = 2, ING_HONEY = 1 } },
	{ "F011", "Aromatic Herb Tea", "ชาสมุนไพรหอม", 2, 15, 400, { ING_HERB = 2, ING_HONEY = 1 } },
	{ "F012", "Herb Mushroom Stew", "สตูว์เห็ดสมุนไพร", 2, 15, 480, { ING_WHITE_MUSHROOM = 2, ING_WILD_CARROT = 1, ING_HERB = 1 } },
	{ "F013", "Acorn Nut Pie", "พายลูกโอ๊กอบหอม", 2, 15, 450, { ING_ACORN = 2, ING_FLOUR = 1, ING_MILK = 1 } },
	{ "F014", "Golden Berry Tart", "ทาร์ตเบอร์รีทอง", 2, 15, 620, { ING_GOLDEN_BERRY = 1, ING_FLOUR = 1, ING_MILK = 1 } },
	{ "F015", "Black Truffle Risotto", "รีซอตโต้ทรัฟเฟิลดำ", 2, 15, 750, { ING_BLACK_TRUFFLE = 1, ING_WHITE_MUSHROOM = 2, ING_MILK = 1 } },
	{ "F016", "Truffle Forest Pizza", "พิซซ่าเห็ดป่าทรัฟเฟิล", 2, 15, 780, { ING_BLACK_TRUFFLE = 1, ING_FLOUR = 2, ING_HERB = 1 } },
	{ "F017", "Iced Mint Tea", "ชามินต์เย็นสดชื่น", 3, 20, 850, { ING_COOL_MINT = 2, ING_HONEY = 1 } },
	{ "F018", "Sweet Lotus Wrap", "ห่อข้าวใบบัวหวาน", 3, 20, 950, { ING_LOTUS_LEAF = 2, ING_WHITE_MUSHROOM = 1, ING_ACORN = 1 } },
	{ "F019", "Fresh Mint Gelato", "ไอศกรีมมินต์นมสด", 3, 20, 1000, { ING_COOL_MINT = 2, ING_MILK = 2 } },
	{ "F020", "Crystal Dew Jelly", "เยลลี่น้ำค้างคริสตัล", 3, 20, 1350, { ING_CRYSTAL_DEW = 1, ING_WILD_BERRY = 2, ING_LOTUS_LEAF = 1 } },
	{ "F021", "Crystal Mint Sorbet", "ซอร์เบต์คริสตัลมินต์", 3, 20, 1600, { ING_CRYSTAL_DEW = 1, ING_COOL_MINT = 2, ING_GOLDEN_BERRY = 1 } },
	{ "F022", "Sparkling Thunder Tonic", "น้ำผลไม้ประกายสายฟ้า", 3, 20, 1750, { ING_CRYSTAL_DEW = 1, ING_GOLDEN_BERRY = 1, ING_HERB = 2 } },
	{ "F023", "Jade Lotus Cake", "เค้กใบบัวหยกจักรพรรดิ", 3, 20, 1800, { ING_LOTUS_LEAF = 2, ING_CRYSTAL_DEW = 1, ING_FLOUR = 1 } },
	{ "F024", "Blazing Chili Soup", "ซุปพริกสุริยะเดือด", 4, 25, 2000, { ING_SUN_CHILI = 2, ING_WILD_CARROT = 1, ING_HERB = 1 } },
	{ "F025", "Fluffy Cloud Peach Pancake", "แพนเค้กลูกพีชเมฆา", 4, 25, 2200, { ING_CLOUD_PEACH = 2, ING_FLOUR = 1, ING_MILK = 1 } },
	{ "F026", "Rainbow Cloud Parfait", "พาร์เฟต์เมฆาสายรุ้ง", 4, 25, 2800, { ING_CLOUD_PEACH = 2, ING_GOLDEN_BERRY = 1, ING_CRYSTAL_DEW = 1 } },
	{ "F027", "Spicy Phoenix Berry Pie", "พายผลไม้เพลิงฟีนิกซ์", 4, 30, 3600, { ING_PHOENIX_FRUIT = 1, ING_SUN_CHILI = 1, ING_FLOUR = 1 } },
	{ "F028", "Eternal Flame Elixir", "น้ำอมฤตเปลวเพลิงนิรันดร์", 4, 30, 4200, { ING_PHOENIX_FRUIT = 1, ING_SUN_CHILI = 2, ING_CRYSTAL_DEW = 1 } },
	{ "F029", "Imperial Truffle Cloud Feast", "งานเลี้ยงทรัฟเฟิลเมฆา", 4, 30, 5500, { ING_BLACK_TRUFFLE = 1, ING_CLOUD_PEACH = 1, ING_PHOENIX_FRUIT = 1, ING_HONEY = 2 } },
	{ "F030", "Winter Crystal Fruitcake", "ฟรุตเค้กคริสตัลฤดูหนาว", 4, 25, 3200, { ING_CRYSTAL_DEW = 1, ING_GOLDEN_BERRY = 1, ING_ACORN = 2, ING_MILK = 1 } },
}

Config.TierInfo = {
	[1] = { TH = "ง่าย", EN = "Easy", Rarity = "Common", Accent = Color3.fromRGB(132, 196, 92) },
	[2] = { TH = "ปานกลาง", EN = "Medium", Rarity = "Rare", Accent = Color3.fromRGB(86, 156, 232) },
	[3] = { TH = "ยาก", EN = "Hard", Rarity = "Epic", Accent = Color3.fromRGB(176, 104, 232) },
	[4] = { TH = "ยากมาก", EN = "Master", Rarity = "Legendary", Accent = Color3.fromRGB(246, 168, 40) },
}

Config.Recipes = {}
Config.Order = {}
for _, r in ipairs(RAW) do
	local id = r[1]
	Config.Recipes[id] = table.freeze({
		Id = id, Name = r[2], TH = r[3], Tier = r[4], CookTime = r[5], Value = r[6],
		Ingredients = table.freeze(r[7]),
		Icon = FOOD_ICONS[id] or "",
	})
	table.insert(Config.Order, id)
end

-- อาหารเสีย (ทำพลาด) — ขายทิ้งได้อย่างเดียว. Icon ว่าง = owner จะส่งรูปมา (UI แสดงตัวหนังสือแทน)
Config.FailedDishes = {
	FAILED_DISH_T1 = table.freeze({ Id = "FAILED_DISH_T1", Tier = 1, SellPrice = 20, Name = "Burnt Snack", TH = "อาหารไหม้ (ง่าย)", Icon = "" }),
	FAILED_DISH_T2 = table.freeze({ Id = "FAILED_DISH_T2", Tier = 2, SellPrice = 60, Name = "Burnt Meal", TH = "อาหารไหม้ (ปานกลาง)", Icon = "" }),
	FAILED_DISH_T3 = table.freeze({ Id = "FAILED_DISH_T3", Tier = 3, SellPrice = 150, Name = "Ruined Delicacy", TH = "อาหารเสีย (ยาก)", Icon = "" }),
	FAILED_DISH_T4 = table.freeze({ Id = "FAILED_DISH_T4", Tier = 4, SellPrice = 400, Name = "Ruined Masterpiece", TH = "อาหารเสีย (ยากมาก)", Icon = "" }),
}
Config.FailedOrder = { "FAILED_DISH_T1", "FAILED_DISH_T2", "FAILED_DISH_T3", "FAILED_DISH_T4" }
function Config.FailedIdForTier(tier: number): string
	return "FAILED_DISH_T" .. tostring(math.clamp(math.floor(tier or 1), 1, 4))
end

-- วัตถุดิบพื้นฐานที่ซื้อด้วยเหรียญที่ครัว (ราคาจาก ForageConfig.Ingredients[id].BuyPrice: แป้ง 40 / นม 50)
Config.BuyableBase = { "ING_FLOUR", "ING_MILK" }
Config.MaxBuyPerRequest = 50
Config.MaxSellPerRequest = 99

-- ------------------------------------------------------------ minigame
-- เวลาของแต่ละด่านเป็นสัดส่วนของ CookTime (รวม = CookTime)
Config.Minigame = {
	StageShare = { Heat = 0.3, Stir = 0.4, Catch = 0.3 },
	-- ด่าน 1 เตาไฟ: เข็มวิ่งไปกลับ กดหยุดตอนอยู่ในโซนเขียว
	Heat = {
		[1] = { Period = 1.8, ZoneWidth = 0.30, Required = 1 },
		[2] = { Period = 1.5, ZoneWidth = 0.24, Required = 2 },
		[3] = { Period = 1.25, ZoneWidth = 0.20, Required = 2 },
		[4] = { Period = 1.05, ZoneWidth = 0.16, Required = 3 },
	},
	-- ด่าน 2 คนหม้อ: แตะตามจังหวะ (วงกลมหดเข้ามา)
	Stir = {
		[1] = { Interval = 0.85, Tolerance = 0.22 },
		[2] = { Interval = 0.75, Tolerance = 0.19 },
		[3] = { Interval = 0.65, Tolerance = 0.16 },
		[4] = { Interval = 0.55, Tolerance = 0.14 },
	},
	-- ด่าน 3 ใส่วัตถุดิบ: วัตถุดิบลอยผ่านหม้อ แตะเฉพาะของที่อยู่ในสูตร (ของหลอกห้ามแตะ)
	Catch = {
		[1] = { Spawn = 0.75, Window = 1.3, Decoy = 0.25 },
		[2] = { Spawn = 0.65, Window = 1.15, Decoy = 0.33 },
		[3] = { Spawn = 0.55, Window = 1.0, Decoy = 0.4 },
		[4] = { Spawn = 0.5, Window = 0.9, Decoy = 0.45 },
	},
	PassScore = { [1] = 0.5, [2] = 0.55, [3] = 0.6, [4] = 0.65 },
	MissPenalty = 0.5,      -- กดพลาด 1 ครั้ง หัก 0.5 ของการกดถูก 1 ครั้ง
	StartLead = 1.0,        -- นับถอยหลังก่อนเริ่ม (วินาที) — ไม่นับในเวลาทำอาหาร
	MinDurationSlack = 1.5, -- server: ยอมให้จบเร็วกว่า CookTime ได้ไม่เกินนี้ (เผื่อ latency)
	SessionTimeout = 90,    -- server: เกินเวลานี้นับเป็นทำพลาด
}

function Config.StageDurations(recipe): (number, number, number)
	local s = Config.Minigame.StageShare
	local t = recipe.CookTime
	return t * s.Heat, t * s.Stir, t * s.Catch
end

-- เข็มเตาไฟ (0..1) ณ เวลา t วินาทีหลังเริ่มด่าน — ใช้ทั้ง client (วาด) และ server (ตรวจ)
function Config.NeedleAt(t: number, period: number, phase: number): number
	local x = ((t / period) + phase) % 1
	return if x < 0.5 then x * 2 else 2 - x * 2
end

-- ------------------------------------------------------------ favourites (per SpeciesId)
Config.Favorites = {
	-- Common / Uncommon -> F001-F008
	PinkPig = "F001", CreamyVanillaPig = "F004", PeachApricotPig = "F005", CharcoalBerkshirePig = "F008",
	DustyLavenderPig = "F007", BlueMistPig = "F002", HoneyCreamPig = "F003", CocoaSpotPig = "F006",
	ApricotStripePig = "F001", SpottedMochaPig = "F007", OreoSaddlePig = "F004", StrawberryMilkPig = "F002",
	CalicoTriColorPig = "F006", MintChocoChipPig = "F003", CloverMeadowPig = "F001", ButtercupPig = "F003",
	PebbleGrayPig = "F008", CinnamonToastPig = "F005",
	-- Rare -> F009-F016
	MatchaSproutPig = "F011", HoneybeePig = "F010", SailorBerryPig = "F014", SakuraBlossomPig = "F009",
	PumpkinHarvestPig = "F012", SunflowerFieldPig = "F016", AcornSquirrelPig = "F013", BlueberryMuffinPig = "F015",
	-- Epic -> F017-F023
	RoyalCrownPig = "F023", StarlightAstroPig = "F021", CrystalAmethystPig = "F020", NinjaShadowPig = "F018",
	BakerBriochePig = "F019", GardenerBotanistPig = "F017", PostmanParcelPig = "F018", MinerLanternPig = "F022",
	-- Legendary / Special -> F024-F030
	GoldenSunPig = "F024", CelestialAngelPig = "F025", MagmaDragonPig = "F027", RainbowNebulaPig = "F026",
	CelestialStarPrincessPig = "F029", UnicornPig = "F025", FrostQueenPig = "F030", RainbowCloudPig = "F026",
	-- Secret (กำหนดเฉพาะ)
	AstralThunderPig = "F022", NineTailFoxPig = "F028",
	-- Limited / Christmas -> F030
	AeroMechaPig = "F030", SleighPig = "F030", MechaTigerV2 = "F030",
}
-- หมูพันธุ์ใหม่ที่ยังไม่อยู่ในตาราง: ดูจากชื่อก่อน แล้วค่อยดูจากระดับความหายาก
Config.FavoriteNamePatterns = {
	{ "Carrot", "F006" }, { "Thunder", "F022" }, { "JadeDragon", "F023" }, { "RainbowCloud", "F026" },
	{ "Phoenix", "F027" }, { "FireFox", "F028" },
}
Config.FavoriteByRarity = {
	Common = "F001", Uncommon = "F005", Rare = "F012", Epic = "F020", Legendary = "F024",
	Special = "F025", Secret = "F029", Limited = "F030",
}
function Config.FavoriteFor(speciesId: string?, rarity: string?): string
	if type(speciesId) == "string" then
		local f = Config.Favorites[speciesId]
		if f then return f end
		for _, p in ipairs(Config.FavoriteNamePatterns) do
			if speciesId:find(p[1], 1, true) then return p[2] end
		end
	end
	return Config.FavoriteByRarity[rarity or ""] or "F001"
end

function Config.IsDish(id: string): boolean
	return Config.Recipes[id] ~= nil
end

Config.Recipes = table.freeze(Config.Recipes)
Config.FailedDishes = table.freeze(Config.FailedDishes)
return table.freeze(Config)
