--!strict
--[[ [FarmLevel 2026-12-15] เลเวลฟาร์มของผู้เล่น (Farm Level + EXP bar)
     แยกจาก "FarmLevel" เดิมที่เป็นระดับอัปเกรดตัวฟาร์ม 1-5 (Economy.FarmLevel / attribute FarmLevel)
     ระบบนี้เซฟที่ Economy.FarmExpLevel / Economy.FarmExp และตั้ง attribute บนผู้เล่น:
       FarmExpLevel, FarmExp (EXP ภายในเลเวลปัจจุบัน), FarmExpToNext, FarmExpTotal
     Server: ServerScriptService.Services.FarmLevelService (AddExp)
     Client: StarterPlayerScripts.UI.FarmLevelUI
     Remote: ReplicatedStorage.Remotes.FarmLevelEvent (RemoteEvent: "Exp" / "LevelUp")
]]

local Config = {}

Config.MaxLevel = 50

-- EXP ที่ต้องใช้จากเลเวล L ไป L+1 (ปัดเป็นหลักสิบ): Lv1 100, Lv5 ~600, Lv10 ~1,550, Lv20 ~4,040, Lv49 ~14,000
function Config.ExpToNext(level: number): number
	if level >= Config.MaxLevel then return 0 end
	local raw = 60 * level ^ 1.4 + 40
	return math.max(100, math.floor(raw / 10 + 0.5) * 10)
end

-- ไอคอน (อัปโหลด 2026-12-15, ไฟล์ต้นฉบับ assets/ui/farm_level/*.png)
Config.Icons = {
	Badge = "rbxassetid://88903535505422",
	ExpOrb = "rbxassetid://84603549498225",
	LevelUpBurst = "rbxassetid://73593833816877",
	RewardChest = "rbxassetid://76250911893895",
	Feed = "rbxassetid://104968238239291",
	Water = "rbxassetid://107439289741088",
	Bath = "rbxassetid://107345718933102",
	Pet = "rbxassetid://96848813736883",
	Adventure = "rbxassetid://124685533642555",
	Growth = "rbxassetid://109545158698355",
	Breed = "rbxassetid://90804049499289",
	Order = "rbxassetid://123671012793373",
	Factory = "rbxassetid://98519219818375",
	Login = "rbxassetid://116399862483962",
}

-- EXP ต่ออาหาร 1 มื้อ (ต่อหมู 1 ตัวที่กินจริง) ตามระดับอาหาร PigCareConfig.FoodMenu
Config.FeedExp = {
	RiceBran = 4, FreshCabbage = 5, SweetCorn = 6, CrunchyCarrot = 8, SweetPumpkin = 10,
	RedApple = 12, BakedSweetPotato = 15, PremiumPellets = 18, BlackTruffle = 22, GoldenApple = 28,
}

-- EXP ผจญภัย (AdventureConfig.Stages 1-4) ชนะ / แพ้
Config.AdventureWinExp = { 20, 35, 55, 80 }
Config.AdventureLoseExp = 5

--[[ แหล่ง EXP
  Exp        = EXP พื้นฐาน (ถ้า AddExp ส่ง amount มาจะใช้ค่านั้นแทน เช่น Feed/Adventure)
  PerPigCooldown = วินาที: หมูตัวเดิม + action เดิม ซ้ำภายในเวลานี้ = ไม่ได้ EXP (กันสแปม)
  PlayerCooldown = วินาที: ผู้เล่นได้ EXP จาก source นี้ได้ 1 ครั้งต่อช่วงเวลา
  Daily      = true → นับรวมเพดานรายวัน DailyCareCap (action เล็ก ๆ ที่ทำซ้ำได้บ่อย)
  Icon       = key ใน Config.Icons สำหรับป้าย +EXP ]]
Config.Sources = {
	Feed       = { Exp = 4,  PerPigCooldown = 60,  Daily = true, Icon = "Feed",
		TH = "ให้อาหารหมู", EN = "Feed pigs", HowTH = "หมูกินอาหาร 1 มื้อ (อาหารดียิ่งได้มาก 4-28)", HowEN = "Each meal eaten (better food = 4-28)" },
	Water      = { Exp = 2,  PerPigCooldown = 120, Daily = true, Icon = "Water",
		TH = "ให้น้ำหมู", EN = "Give water", HowTH = "หมูดื่มน้ำจากราง (+2)", HowEN = "A pig drinks from the trough (+2)" },
	Bath       = { Exp = 6,  PerPigCooldown = 180, Daily = true, Icon = "Bath",
		TH = "อาบน้ำหมู", EN = "Bathe pigs", HowTH = "หมูอาบน้ำสะอาด 1 ตัว (+6)", HowEN = "Each pig cleaned in the shower (+6)" },
	Pet        = { Exp = 3,  PerPigCooldown = 90,  Daily = true, Icon = "Pet",
		TH = "ลูบหมู", EN = "Pet pigs", HowTH = "ลูบหมู (+3, ตัวเดิมทุก 90 วิ)", HowEN = "Pet a pig (+3, same pig every 90s)" },
	GrowJuvenile = { Exp = 25, PerPigCooldown = 1e9, Icon = "Growth",
		TH = "หมูโตเป็นวัยรุ่น", EN = "Pig grew to Juvenile", HowTH = "หมูโตขึ้น: วัยรุ่น +25 / โตเต็มวัย +50", HowEN = "Pig grows: Juvenile +25 / Adult +50" },
	GrowAdult  = { Exp = 50, PerPigCooldown = 1e9, Icon = "Growth", TH = "หมูโตเต็มวัย", EN = "Pig grew to Adult" },
	Breed      = { Exp = 20, PerPigCooldown = 60, Icon = "Breed",
		TH = "ผสมพันธุ์", EN = "Breeding", HowTH = "ผสมพันธุ์ +20 / ลูกหมูเกิด +40", HowEN = "Breed +20 / Piglet born +40" },
	Birth      = { Exp = 40, PerPigCooldown = 1e9, Icon = "Breed", TH = "ลูกหมูเกิด", EN = "Piglet born" },
	Adventure  = { Exp = 20, Icon = "Adventure",
		TH = "ผจญภัย", EN = "Adventure", HowTH = "ชนะด่าน 1-4: +20/+35/+55/+80 (แพ้ +5)", HowEN = "Win stage 1-4: +20/+35/+55/+80 (lose +5)" },
	Expedition = { Exp = 30, Icon = "Adventure",
		TH = "ออกสำรวจ", EN = "Expedition", HowTH = "รับรางวัลออกสำรวจ (+30)", HowEN = "Claim an expedition (+30)" },
	CoopExpedition = { Exp = 40, Icon = "Adventure",
		TH = "สำรวจทีม", EN = "Co-op expedition", HowTH = "รับรางวัลสำรวจทีม (+40) / ตีบอสโลก (+3, ล้มบอส +60)", HowEN = "Co-op claim (+40) / World boss hit (+3, kill +60)" },
	BossHit    = { Exp = 3, PlayerCooldown = 8, Daily = true, Icon = "Adventure", TH = "ตีบอสโลก", EN = "World boss hit" },
	BossKill   = { Exp = 60, Icon = "Adventure", TH = "ล้มบอสโลก", EN = "World boss defeated" },
	NPCOrder   = { Exp = 40, Icon = "Order",
		TH = "ส่งออเดอร์ NPC", EN = "NPC order", HowTH = "ส่งหมูตามออเดอร์ NPC (+40)", HowEN = "Deliver an NPC order (+40)" },
	FactoryPig = { Exp = 15, Icon = "Factory",
		TH = "โรงงานแปรรูป", EN = "Factory", HowTH = "หมูเข้าโรงงานเสร็จ +15 / คราฟต์ +10", HowEN = "Factory job done +15 / Craft +10" },
	Craft      = { Exp = 10, Icon = "Factory", TH = "คราฟต์ไอเทม", EN = "Crafting" },
	SellPig    = { Exp = 10, Icon = "Factory",
		TH = "ขายหมู", EN = "Sell a pig", HowTH = "ขายหมูที่ตลาด (+10)", HowEN = "Sell a pig at the market (+10)" },
	DailyLogin = { Exp = 50, Icon = "Login",
		TH = "ล็อกอินรายวัน", EN = "Daily login", HowTH = "รับรางวัลล็อกอินรายวัน (+50)", HowEN = "Claim the daily login reward (+50)" },
	-- [Forage 2026-12-19] เก็บของป่า +2 (จุดวิบวับ +6) นับรวมเพดานรายวัน
	Forage     = { Exp = 2, Daily = true, Icon = "Feed",
		TH = "หาของป่า", EN = "Foraging", HowTH = "เก็บวัตถุดิบในโซนหาของป่า (+2, จุดวิบวับ +6)", HowEN = "Gather in forage zones (+2, sparkling +6)" },
	Admin      = { Exp = 0, Icon = "ExpOrb", TH = "แอดมิน", EN = "Admin" },
}

-- ลำดับที่แสดงในหน้าต่าง "วิธีได้ EXP" (เฉพาะ source ที่มี HowTH)
Config.HowToOrder = { "Feed", "Water", "Bath", "Pet", "GrowJuvenile", "Breed", "Adventure", "Expedition",
	"CoopExpedition", "NPCOrder", "Forage", "FactoryPig", "SellPig", "DailyLogin" }

-- เพดาน EXP ต่อวัน (เวลาไทย, Store.Daily) จาก action เล็กที่ทำซ้ำได้ (Daily=true): Feed/Water/Bath/Pet/BossHit
Config.DailyCareCap = 2500

-- ======================================================= รางวัลเลเวล
-- ทุกเลเวล: เหรียญ = CoinsBase + CoinsPerLevel × เลเวลใหม่ (Lv2 = 140, Lv10 = 300, Lv50 = 1,100)
Config.CoinsBase = 100
Config.CoinsPerLevel = 20

-- ทุก 5 เลเวล: ไอเทมโบนัส (ItemRegistry: ใช้เฉพาะของที่ซื้อด้วยเหรียญได้อยู่แล้ว / I013 ที่ใช้เป็นรางวัล)
Config.MilestoneItems = {
	[5]  = { I017 = 5, I004 = 1 },
	[10] = { I019 = 5, I007 = 1 },
	[15] = { I020 = 5, I002 = 2 },
	[20] = { I021 = 5, I008 = 1 }, -- + ปลดล็อกระบบเติมน้ำอัตโนมัติ (Auto Water Refill ใน Settings > Gameplay)
	[25] = { I022 = 5, I010 = 1 },
	[30] = { I023 = 5, I013 = 1 },
	[35] = { I023 = 8, I011 = 1 },
	[40] = { I024 = 5, I008 = 2 },
	[45] = { I024 = 8, I012 = 1 },
	[50] = { I025 = 5, I013 = 2, I012 = 1 }, -- + ปลดล็อกระบบเติมอาหารอัตโนมัติ (Auto Feed ใน Settings > Gameplay)
}

-- ฉายาที่ปลดล็อก (แสดงผลอย่างเดียว ยังไม่มีระบบอื่นใช้)
Config.Titles = {
	{ Level = 1,  TH = "ชาวไร่มือใหม่", EN = "Rookie Farmer" },
	{ Level = 5,  TH = "คนเลี้ยงหมูขยัน", EN = "Busy Pig Keeper" },
	{ Level = 10, TH = "เจ้าของฟาร์มน้อย", EN = "Little Ranch Owner" },
	{ Level = 20, TH = "ผู้เชี่ยวชาญหมู", EN = "Pig Expert" },
	{ Level = 30, TH = "ปรมาจารย์ฟาร์ม", EN = "Farm Master" },
	{ Level = 40, TH = "ตำนานแห่งหุบเขา", EN = "Valley Legend" },
	{ Level = 50, TH = "ราชาฟาร์มหมู", EN = "Pig Farm King" },
}

function Config.TitleFor(level: number)
	local best = Config.Titles[1]
	for _, t in ipairs(Config.Titles) do
		if level >= t.Level then best = t end
	end
	return best
end

function Config.RewardFor(level: number)
	return {
		Coins = Config.CoinsBase + Config.CoinsPerLevel * level,
		Items = Config.MilestoneItems[level],
	}
end

return Config
