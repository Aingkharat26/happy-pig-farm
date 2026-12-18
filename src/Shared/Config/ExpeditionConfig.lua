-- ExpeditionConfig (ReplicatedStorage.Shared.Config.ExpeditionConfig)
-- [Expeditions 2026-12-17] V2: 10 zones, airship dock, loot meter, materials -> crafting table, chests at farm.
-- Shared by server (ExpeditionService / ExpeditionCalculator) and client (ExpeditionUI / ExpeditionTravelUI).
-- Every icon here is a generated image (owner rule: no emoji in game). Art: assets/ui/expeditions_2026-12-17.

local A = {
	airship_back = "rbxassetid://115651392561358", airship_front = "rbxassetid://90090176870111",
	chest_bronze_closed = "rbxassetid://91652999050514", chest_bronze_open = "rbxassetid://126102958278333",
	chest_silver_closed = "rbxassetid://127241587781269", chest_silver_open = "rbxassetid://107295730669978",
	chest_gold_closed = "rbxassetid://118494367316663", chest_gold_open = "rbxassetid://96162100586042",
	chest_rainbow_closed = "rbxassetid://74826912783987", chest_rainbow_open = "rbxassetid://105557434991780",
	inc_rare_node = "rbxassetid://84925975675006", inc_storm = "rbxassetid://87908353447152", inc_sunken_chest = "rbxassetid://129835080738075",
	state_expedition = "rbxassetid://81392624586942", state_ready = "rbxassetid://110172871396999", state_resting = "rbxassetid://98257292821000",
	tier_bronze = "rbxassetid://108164932443461", tier_silver = "rbxassetid://116724844702043",
	tier_gold = "rbxassetid://78220265009634", tier_rainbow = "rbxassetid://113791853642823",
	ui_airship = "rbxassetid://72507516784746", ui_clock = "rbxassetid://125018172402152", ui_close = "rbxassetid://140472350632463",
	ui_collapse = "rbxassetid://99774059661104", ui_dock = "rbxassetid://133764089512819", ui_expand = "rbxassetid://96223340686872",
	ui_lock = "rbxassetid://121348427680633", ui_party = "rbxassetid://114782840198317", ui_power = "rbxassetid://80167422120771",
	ui_relic_book = "rbxassetid://87280545861925", ui_theme = "rbxassetid://119163753003327",
	-- [ExpeditionsArt 2026-12-18] owner-painted airship (scenes/thumbs below are the owner's paintings too)
	airship_owner = "rbxassetid://88628214842590", ui_dock_gold = "rbxassetid://95295717345860",
	-- [ExpeditionsChests 2026-12-18] owner-painted chests (assets/ui/expeditions_2026-12-17/owner_chests); replace the old generated chest/tier icons above
	owner_chest_wood = "rbxassetid://97689496850320", owner_chest_bronze = "rbxassetid://107019858027988",
	owner_chest_silver = "rbxassetid://128322526800556", owner_chest_gold = "rbxassetid://110395275108427",
	owner_chest_rainbow = "rbxassetid://90948272892386",
}

local Config = {}
Config.Version = 2
Config.Assets = A

-- ---------------------------------------------------------------- core rules
Config.MinTeamSize = 1
Config.MaxTeamSize = 4 -- solo: 1-4 own pigs
Config.FreeSlots = 2 -- simultaneous runs (solo + co-op share these)
Config.MaxSlots = 3
Config.SlotGamepassId = 0 -- [placeholder] set the 3rd-slot Gamepass id here (0 = not on sale; Studio attr ExpExtraSlot=true grants it)
Config.InstantReturnProductId = 0 -- [placeholder] Robux Developer Product for Instant Return (0 = hidden; Speed-up Ticket I037 still works)
Config.MinLaunchRatio = 0.25 -- [ExpeditionsChests 2026-12-18] was 0.50; 25-49% now launches and earns the Wood chest
Config.UnlockRule = "PrevSilver" -- zone N unlocks after clearing zone N-1 with Silver or better (zone 1 always open)
Config.IncidentAt = 0.50 -- incident appears at 50% of the trip
Config.TickSeconds = 2

Config.Coop = {
	MinPlayers = 2,
	MaxPlayers = 4,
	SharedPigSlots = 4, -- whole party
	MaxPigsPerPlayer = 2,
	BonusPerFriend = 0.10, -- +10% per extra player
	MaxBonus = 0.30,
	PartyShare = 0.70, -- anti-leech 70 / 30
	PersonalShare = 0.30,
	RoomIdleSeconds = 900,
}

-- Unified formulas (see ExpeditionCalculator)
Config.Formula = {
	WeightBonusMult = 5, -- floor(sqrt(kg) * 5)
	ThemeMultiplier = 1.25,
	SecretMultiplier = 1.15, -- Secret rarity wildcard, never stacks with theme
	AgiTimePerPoint = 0.0025,
	AgiTimeMax = 0.30,
	GreatBase = 0.05,
	GreatPerLuk = 0.0025,
	GreatMax = 0.35,
	VitRestPerPoint = 0.005,
	VitRestMax = 0.50,
}

-- 5-tier loot meter (TeamScore / RecommendedPower)
-- [ExpeditionsChests 2026-12-18] Wood added below Bronze. Ids are strings everywhere (run.LootTier, rewards.Tier);
-- the only stored index is ExpV2.Best, migrated once in ExpeditionService (TierV = 2).
Config.Tiers = {
	{ Id = "Wood", Min = 0.25, CoinMult = 0.30, MatMin = 1, MatMax = 1, TH = "ไม้", EN = "Wood", Icon = A.owner_chest_wood, Chest = A.owner_chest_wood, ChestOpen = A.owner_chest_wood, Color = Color3.fromRGB(170, 112, 62) },
	{ Id = "Bronze", Min = 0.50, CoinMult = 0.60, MatMin = 1, MatMax = 2, TH = "ทองแดง", EN = "Bronze", Icon = A.owner_chest_bronze, Chest = A.owner_chest_bronze, ChestOpen = A.owner_chest_bronze, Color = Color3.fromRGB(214, 140, 80) },
	{ Id = "Silver", Min = 0.80, CoinMult = 1.00, MatMin = 2, MatMax = 4, TH = "เงิน", EN = "Silver", Icon = A.owner_chest_silver, Chest = A.owner_chest_silver, ChestOpen = A.owner_chest_silver, Color = Color3.fromRGB(196, 206, 222) },
	{ Id = "Gold", Min = 1.10, CoinMult = 1.40, MatMin = 3, MatMax = 6, TH = "ทอง", EN = "Gold", Icon = A.owner_chest_gold, Chest = A.owner_chest_gold, ChestOpen = A.owner_chest_gold, Color = Color3.fromRGB(255, 196, 60) },
	{ Id = "Rainbow", Min = 1.50, CoinMult = 1.80, MatMin = 4, MatMax = 7, TH = "รุ้ง", EN = "Rainbow", Icon = A.owner_chest_rainbow, Chest = A.owner_chest_rainbow, ChestOpen = A.owner_chest_rainbow, Color = Color3.fromRGB(190, 120, 255) },
}
-- old 4-tier index -> id (ExpV2.Best saved before Wood existed)
Config.LegacyTierIds = { "Bronze", "Silver", "Gold", "Rainbow" }
Config.TierIndex = {}
for i, t in ipairs(Config.Tiers) do Config.TierIndex[t.Id] = i end

Config.Drops = {
	GoldRareChance = 0.35, -- Gold: chance of 1 zone rare material (+LUK)
	RareLukBonus = 0.003, -- per avg LUK point
	RainbowRareGuaranteed = 1,
	RainbowSecondRare = 0.50,
	SilverItemChance = 0.25, -- Silver+: chance of a zone potion/item
	GoldItemChance = 0.45,
	RelicChance = { Gold = 0.08, Rainbow = 0.20 },
	RelicLukBonus = 0.001,
	LegacyMatChance = 0.60, -- old M00x materials still drop in early zones so the old recipes stay alive
}

-- ---------------------------------------------------------------- zones
-- Tags are matched against Config.BreedTags (pig catalog has no tags, so they live here).
local function Z(t) return t end
Config.Zones = {
	Z({ Id = "mushroom_woods", Order = 1, NameTH = "ป่าเห็ดและทุ่งหญ้า", Name = "Mushroom Woods", Minutes = 15, RecommendedPower = 120, RestMinutes = 10,
		Tags = { "Farm", "Nature" }, Common = "M101", Rare = "M102", Legacy = { "M001", "M004" }, Items = { "I004" }, BaseCoins = 60,
		Accent = Color3.fromRGB(96, 186, 92), Scene = "rbxassetid://105537234495343", Thumb = "rbxassetid://138980794476385", Relic = "rbxassetid://134652279668756",
		DescTH = "ทุ่งหญ้าปลอดภัยสำหรับมือใหม่ เก็บเห็ดหมวกเรืองแสงไปทำน้ำยารีสเตตัส", Desc = "A safe meadow for new teams. Glow caps here brew Re-stat Potions." }),
	Z({ Id = "treasure_island", Order = 2, NameTH = "เกาะมหาสมบัติ", Name = "Treasure Island", Minutes = 30, RecommendedPower = 220, RestMinutes = 15,
		Tags = { "Pirate", "Adventurer" }, Common = "M103", Rare = "M104", Legacy = { "M002", "M005" }, Items = { "I004", "I007" }, BaseCoins = 170,
		Accent = Color3.fromRGB(52, 176, 214), Scene = "rbxassetid://135779535969079", Thumb = "rbxassetid://97170916002516", Relic = "rbxassetid://91131765912347",
		DescTH = "เกาะโจรสลัดกลางทะเล ขุดเหรียญโจรสลัดและเศษแผนที่สมบัติ", Desc = "Pirate isles full of doubloons and treasure-map scraps." }),
	Z({ Id = "sakura_valley", Order = 3, NameTH = "หุบเขาภูตซากุระ", Name = "Sakura Spirit Valley", Minutes = 45, RecommendedPower = 360, RestMinutes = 20,
		Tags = { "Sakura", "Spirit" }, Common = "M105", Rare = "M106", Legacy = { "M002", "M005" }, Items = { "I007" }, BaseCoins = 310,
		Accent = Color3.fromRGB(240, 140, 190), Scene = "rbxassetid://135971842926538", Thumb = "rbxassetid://84694709523779", Relic = "rbxassetid://114429720195170",
		DescTH = "หุบเขากลีบซากุระและโคมภูต หมูสายซากุระ/ภูตได้โบนัส", Desc = "Petal valley of spirit lanterns. Sakura and spirit pigs shine here." }),
	Z({ Id = "abyssal_trench", Order = 4, NameTH = "ร่องสมุทรลึก", Name = "Abyssal Trench", Minutes = 60, RecommendedPower = 520, RestMinutes = 25,
		Tags = { "Ocean", "Diver" }, Common = "M107", Rare = "M108", Legacy = { "M005" }, Items = { "I033", "I007" }, BaseCoins = 480,
		Accent = Color3.fromRGB(40, 110, 200), Scene = "rbxassetid://81315310113806", Thumb = "rbxassetid://133965462722156", Relic = "rbxassetid://130139274182130",
		DescTH = "ดำดิ่งใต้ทะเลลึก เก็บไข่มุกและปะการังห้วงลึก (วัตถุดิบยาฟื้นพลัง)", Desc = "Dive deep for pearls and abyss coral (Vitality Tonic ingredients)." }),
	Z({ Id = "crystal_cavern", Order = 5, NameTH = "ถ้ำผลึกน้ำแข็ง", Name = "Crystal Ice Cavern", Minutes = 90, RecommendedPower = 720, RestMinutes = 35,
		Tags = { "Ice", "Crystal" }, Common = "M109", Rare = "M110", Legacy = { "M003", "M006" }, Items = { "I026", "I033" }, BaseCoins = 670,
		Accent = Color3.fromRGB(120, 190, 250), Scene = "rbxassetid://70878310044529", Thumb = "rbxassetid://139824305991941", Relic = "rbxassetid://125080036950614",
		DescTH = "ถ้ำน้ำแข็งใต้แสงออโรร่า ผลึกที่นี่ใช้ทำน้ำยารีสเตตัสเจาะจง", Desc = "Aurora-lit ice caves. Their crystals brew the Focus Re-stat Potion." }),
	Z({ Id = "volcano_forge", Order = 6, NameTH = "โรงตีเหล็กภูเขาไฟ", Name = "Volcano Forge", Minutes = 120, RecommendedPower = 950, RestMinutes = 45,
		Tags = { "Fire", "Dragon" }, Common = "M111", Rare = "M112", Legacy = { "M006" }, Items = { "I008", "I026" }, BaseCoins = 880,
		Accent = Color3.fromRGB(236, 96, 48), Scene = "rbxassetid://77387215460997", Thumb = "rbxassetid://119835475520301", Relic = "rbxassetid://100522784150143",
		DescTH = "ภูเขาไฟร้อนระอุ แร่ลาวาและเกล็ดมังกร หมูสายไฟ/มังกรได้โบนัส", Desc = "A blazing forge of lava ore and dragon scales." }),
	-- [ExpeditionsArt 2026-12-18] zone 7 is now the Golden Pyramid Desert (Id kept "candy_cloud" so saved runs/unlocks stay valid)
	Z({ Id = "candy_cloud", Order = 7, NameTH = "ทะเลทรายพีระมิดทอง", Name = "Golden Pyramid Desert", Minutes = 180, RecommendedPower = 1200, RestMinutes = 55,
		Tags = { "Desert", "Ancient", "Adventurer" }, Common = "M113", Rare = "M114", Legacy = {}, Items = { "I010", "I008" }, BaseCoins = 1110,
		Accent = Color3.fromRGB(236, 178, 72), Scene = "rbxassetid://78848911946162", Thumb = "rbxassetid://73606314603005", Relic = "rbxassetid://106291288456385",
		DescTH = "ทะเลทรายทองคำกับพีระมิดโบราณ ร่อนทรายทองและตามหาด้วงสคารับทอง หมูสายนักผจญภัย/โบราณได้โบนัส", Desc = "Golden dunes and ancient pyramids. Sift gold sand and hunt the golden scarab. Adventurer pigs get the theme bonus." }),
	Z({ Id = "clockwork_city", Order = 8, NameTH = "นครฟ้าจักรกล", Name = "Clockwork Sky City", Minutes = 240, RecommendedPower = 1500, RestMinutes = 65,
		Tags = { "Tech", "Mecha" }, Common = "M115", Rare = "M116", Legacy = {}, Items = { "I011", "I037" }, BaseCoins = 1360,
		Accent = Color3.fromRGB(226, 170, 70), Scene = "rbxassetid://107889922796114", Thumb = "rbxassetid://100323901927880", Relic = "rbxassetid://95824719762400",
		DescTH = "เมืองเฟืองลอยฟ้า แกนพลังเมฆา (หายาก) ใช้ทำน้ำยารีเพดาน", Desc = "Floating gear city. Its Sky Cores are needed for the Cap Reroll Potion." }),
	Z({ Id = "cosmic_ruins", Order = 9, NameTH = "วิหารห้วงอวกาศ", Name = "Astro Cosmic Ruins", Minutes = 300, RecommendedPower = 1850, RestMinutes = 75,
		Tags = { "Cosmic", "Star" }, Common = "M117", Rare = "M118", Legacy = {}, Items = { "I011", "I012" }, BaseCoins = 1620,
		Accent = Color3.fromRGB(150, 100, 230), Scene = "rbxassetid://105738465276730", Thumb = "rbxassetid://75168003221039", Relic = "rbxassetid://125310437468070",
		DescTH = "ซากวิหารกลางอวกาศ ละอองดาวและแก่นเนบิวลา (หายาก)", Desc = "Space ruins of stardust and rare nebula essence." }),
	Z({ Id = "star_palace", Order = 10, NameTH = "พระราชวังดาราสวรรค์", Name = "Celestial Star Palace", Minutes = 360, RecommendedPower = 2300, RestMinutes = 90,
		Tags = { "Celestial", "Royal", "Mythic" }, Common = "M119", Rare = "M120", Legacy = {}, Items = { "I012", "I037" }, BaseCoins = 1900,
		Accent = Color3.fromRGB(255, 206, 90), Scene = "rbxassetid://73210011334866", Thumb = "rbxassetid://116152538603385", Relic = "rbxassetid://115346646008974",
		DescTH = "ด่านสุดท้าย พระราชวังบนเมฆ หัวใจดารา (หายากสุด) ใช้ทำน้ำยารีเพดาน", Desc = "The final palace in the clouds. Heart of Stars is the rarest drop." }),
}
Config.ZonesById = {}
for _, z in ipairs(Config.Zones) do Config.ZonesById[z.Id] = z end

-- legacy zone ids (old V1 runs) -> V2 zone, used once when an old save is loaded
Config.LegacyZoneMap = { meadow = "mushroom_woods", mushroom_forest = "treasure_island", crystal_cave = "sakura_valley" }

-- ---------------------------------------------------------------- pig theme tags
-- Breed ids from PigBreedRegistry. Secret rarity always gets the 1.15 wildcard instead.
Config.BreedTags = {
	C001 = { "Farm" }, C002 = { "Farm", "Dessert" }, C003 = { "Farm" }, C004 = { "Farm" }, C005 = { "Farm", "Nature" },
	C006 = { "Farm", "Ocean" }, C007 = { "Farm", "Sweet" }, C008 = { "Farm" }, C009 = { "Farm" },
	U001 = { "Sweet" }, U002 = { "Sweet", "Dessert" }, U003 = { "Sweet", "Dessert" }, U004 = { "Farm" }, U005 = { "Sweet", "Dessert" },
	U006 = { "Nature", "Farm" }, U007 = { "Sweet" }, U008 = { "Crystal" }, U009 = { "Dessert" },
	R001 = { "Nature" }, R002 = { "Nature" }, R003 = { "Pirate", "Ocean", "Diver" }, R004 = { "Sakura", "Spirit" },
	R005 = { "Farm", "Nature" }, R006 = { "Farm", "Nature" }, R007 = { "Nature", "Adventurer" }, R008 = { "Dessert", "Sweet" },
	E001 = { "Royal", "Celestial" }, E002 = { "Cosmic", "Star" }, E003 = { "Crystal", "Ice" }, E004 = { "Adventurer", "Spirit", "Ancient" },
	E005 = { "Dessert", "Sweet" }, E006 = { "Nature", "Farm" }, E007 = { "Adventurer", "Pirate", "Desert" }, E008 = { "Crystal", "Tech" },
	L001 = { "Fire", "Celestial" }, L002 = { "Celestial", "Royal" }, L003 = { "Fire", "Dragon" }, L004 = { "Cosmic", "Star" },
	LM001 = { "Tech", "Mecha" }, LM002 = { "Ice", "Celestial" }, LM003 = { "Tech", "Mecha" },
	SP001 = { "Cosmic", "Star", "Royal" }, SP002 = { "Celestial", "Mythic" }, SP003 = { "Ice", "Royal", "Crystal" },
	SC001 = { "Dragon", "Fire", "Mythic" }, SC002 = { "Spirit", "Mythic" },
}

-- ---------------------------------------------------------------- incidents (at 50%)
-- Safe choice is picked automatically if the player does not answer before the run ends.
Config.Incidents = {
	{ Id = "SunkenChest", Weight = 40, Icon = A.inc_sunken_chest,
		TH = "พบหีบสมบัติในซากเรือ!", EN = "A sunken chest!",
		DescTH = "เสี่ยงเปิด: สำเร็จได้วัตถุดิบหายากเพิ่ม (LUK ช่วย) พลาดเสียเหรียญ 15% (VIT ช่วยกัน)", DescEN = "Risk it: success adds a rare material (LUK), failure loses 15% coins (VIT may save you).",
		Choices = { { Id = "Risk", TH = "เสี่ยงเปิด", EN = "Open it" }, { Id = "Safe", TH = "เดินทางผ่านไป", EN = "Sail past", Safe = true } } },
	{ Id = "Storm", Weight = 30, Icon = A.inc_storm,
		TH = "พายุหมอกลงจัด!", EN = "A storm rolls in!",
		DescTH = "ถ้ามีหมูตรงธีมโซน ให้หมูนำทาง ลดเวลาที่เหลือ 15%", DescEN = "A theme pig can guide the ship: -15% remaining time.",
		Choices = { { Id = "Guide", TH = "ให้หมูตรงธีมนำทาง", EN = "Theme pig guides", NeedTheme = true }, { Id = "Safe", TH = "ลอยรอพายุผ่าน", EN = "Wait it out", Safe = true } } },
	{ Id = "RareNode", Weight = 30, Icon = A.inc_rare_node,
		TH = "เจอจุดแร่ / เห็ดหายาก!", EN = "A rare resource node!",
		DescTH = "ส่งหมูเก็บเกี่ยว: ได้วัตถุดิบโซน +2 (โอกาสได้ของหายาก) แต่เวลาที่เหลือ +10%", DescEN = "Harvest: +2 zone materials (chance of rare) but +10% remaining time.",
		Choices = { { Id = "Harvest", TH = "ส่งหมูเก็บเกี่ยว", EN = "Harvest" }, { Id = "Safe", TH = "ไม่แวะ", EN = "Skip", Safe = true } } },
}
Config.IncidentsById = {}
for _, inc in ipairs(Config.Incidents) do Config.IncidentsById[inc.Id] = inc end

-- ---------------------------------------------------------------- relics (3 pieces per zone set)
-- [ExpeditionsRelics 2026-12-18] Zones[].Relic = owner-painted set pictures (assets/ui/expeditions_2026-12-17/owner_relics);
-- every piece of a set shows the set picture with a 1/2/3 number badge
Config.RelicPieces = 3
Config.Relics = {
	{ Zone = "mushroom_woods", TH = "ชุดเห็ดวิเศษ", EN = "Mushroom Set", BuffTH = "เหรียญจากการสำรวจ +5%", BuffEN = "+5% expedition coins", Buff = "Coins", Value = 0.05 },
	{ Zone = "treasure_island", TH = "ชุดโจรสลัด", EN = "Pirate Set", BuffTH = "โอกาส Great Success +3%", BuffEN = "+3% Great Success chance", Buff = "Great", Value = 0.03 },
	{ Zone = "sakura_valley", TH = "ชุดภูตซากุระ", EN = "Sakura Set", BuffTH = "เวลาพักฟื้น -10%", BuffEN = "-10% resting time", Buff = "Rest", Value = 0.10 },
	{ Zone = "abyssal_trench", TH = "ชุดห้วงสมุทร", EN = "Abyss Set", BuffTH = "เหตุการณ์เสี่ยงสำเร็จ +10%", BuffEN = "+10% incident success", Buff = "Incident", Value = 0.10 },
	{ Zone = "crystal_cavern", TH = "ชุดผลึกน้ำแข็ง", EN = "Ice Set", BuffTH = "คะแนนทีม +5%", BuffEN = "+5% team score", Buff = "Score", Value = 0.05 },
	{ Zone = "volcano_forge", TH = "ชุดเตาหลอมมังกร", EN = "Forge Set", BuffTH = "วัตถุดิบทั่วไป +10%", BuffEN = "+10% common materials", Buff = "Common", Value = 0.10 },
	{ Zone = "candy_cloud", TH = "ชุดฟาโรห์ทองคำ", EN = "Pharaoh Set", BuffTH = "โอกาสวัตถุดิบหายาก +5%", BuffEN = "+5% rare material chance", Buff = "Rare", Value = 0.05 },
	{ Zone = "clockwork_city", TH = "ชุดจักรกล", EN = "Clockwork Set", BuffTH = "ได้วัตถุดิบทั่วไปเพิ่ม 1 ชิ้น", BuffEN = "+1 common material", Buff = "CommonFlat", Value = 1 },
	{ Zone = "cosmic_ruins", TH = "ชุดอวกาศ", EN = "Cosmic Set", BuffTH = "เวลาเดินทางทุกโซน -5%", BuffEN = "-5% travel time", Buff = "Travel", Value = 0.05 },
	{ Zone = "star_palace", TH = "ชุดดาราสวรรค์", EN = "Star Palace Set", BuffTH = "โบนัสปาร์ตี้สูงสุด +40%", BuffEN = "Party bonus cap +40%", Buff = "PartyCap", Value = 0.10 },
}

-- ---------------------------------------------------------------- items used by expeditions
Config.Items = {
	VitalityTonic = "I033", -- skip resting instantly
	FocusRestat = "I034", -- reroll ONE chosen stat (floor 50% of cap)
	PrimeRestat = "I035", -- reroll all 4 stats (floor 45% of cap)
	CapReroll = "I036", -- re-roll the stat cap (Potential stars) - Secret pigs only
	SpeedTicket = "I037", -- finish one run now (only for the player who uses it)
}
Config.FocusFloor = 0.50
Config.PrimeFloor = 0.45
Config.CapRerollWeights = { [3] = 5, [4] = 35, [5] = 60 } -- Secret weights, never below (current - 1)

-- ---------------------------------------------------------------- legacy compat (old GameHUD block reads these at load)
Config.Durations = { { Id = "v2", Seconds = 900, Label = "V2", LabelTH = "V2", RewardMult = 1, LootRolls = 1 } }
Config.DurationsById = { v2 = Config.Durations[1] }
Config.MaxActiveExpeditions = Config.FreeSlots

return Config
