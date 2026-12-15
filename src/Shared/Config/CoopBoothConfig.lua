--!strict
-- [CoopBooth 2026-12-15] ค่าตั้งต้นทั้งหมดของซุ้มยืมพ่อแม่พันธุ์ (Co-op Breeding Booth)
-- สเปก: docs/specs/Co-op_Breeding_Booth.md  |  Server: ServerScriptService.Services.CoopBoothService
-- ชื่อระดับใช้แบบ BreedingLogic ("Legend") ส่วน PigBreedRegistry ใช้ "Legendary" (แปลงด้วย BreedingLogic.ToLogicRarity)
local Config = {
	-- ปลดล็อก: ผสมในฟาร์มตัวเองสำเร็จ >= UnlockHomeBreeds ครั้ง หรือ FarmLevel >= UnlockFarmLevel
	UnlockHomeBreeds = 5,
	UnlockFarmLevel = 3,

	MaxRarityGap = 2, -- ยืมหมูที่สูงกว่าหมูตัวเองได้ไม่เกิน 2 ขั้น
	BorrowedGeneMultiplier = 0.8, -- ยีนหมูที่ยืมคิด 80%
	HostFeeTax = 0.10, -- ภาษี 10% จาก Host Fee เท่านั้น
	GuestPigCooldownMultiplier = 1.25, -- คูลดาวน์หมู Guest = PigBreedingConfig.Cooldown x 1.25
	OffspringCount = 1, -- ลูก 1 ตัวต่อครั้ง (ผสมในฟาร์มได้ครอกตาม PigBreedingConfig)

	MaxStamina = 5,
	StaminaRegenSeconds = 600, -- ฟื้น 1 แต้ม / 10 นาที (ผูกกับ HostUserId)
	GuestCooldownSeconds = 900, -- Guest ใช้ซุ้มของ Host เดิมซ้ำได้ทุก 15 นาที

	MaxDistance = 20, -- ระยะสูงสุดจากซุ้ม (studs) ที่กดผสม/เปิดซุ้มได้
	PromptDistance = 12,
	RequestInterval = 0.35, -- กัน spam remote (วินาที)
	RequestCacheSize = 50, -- จำผล RequestId ล่าสุดต่อ Guest

	-- ค่าบริการตามระดับหมูในซุ้ม: System Fee (บังคับ หายจากเกม) + Host Fee (ตั้งได้ 0..HostFeeMax)
	Fees = {
		Common = { SystemFee = 100, HostFeeMax = 400 },
		Uncommon = { SystemFee = 100, HostFeeMax = 400 },
		Rare = { SystemFee = 500, HostFeeMax = 2500 },
		Epic = { SystemFee = 2000, HostFeeMax = 5000 },
		Legend = { SystemFee = 10000, HostFeeMax = 15000 },
		Special = { SystemFee = 30000, HostFeeMax = 45000 },
		Secret = { SystemFee = 75000, HostFeeMax = 100000 },
	},

	-- น้ำยายีน Lv.1-3 = ไอเทมที่มี GeneTier ใน ItemRegistry
	PotionItems = { [1] = "I010", [2] = "I011", [3] = "I012" },

	-- ชื่อเสียงซุ้ม (นับเฉพาะการผสมสำเร็จ)
	PopularityMilestones = {
		{ Count = 10, SignTier = 1, TH = "ปลดล็อกป้ายซุ้มพิเศษ (สีเงิน)", EN = "Special booth sign unlocked (silver)" },
		{ Count = 50, ItemId = "I010", ItemQty = 1, TH = "คูปองน้ำยายีน Lv.1 x1", EN = "Gene Potion Lv.1 coupon x1" },
		{ Count = 200, SignTier = 2, Title = "[ยอดนักเพาะพันธุ์]", TH = "ป้ายสีทอง + ฉายา [ยอดนักเพาะพันธุ์]", EN = "Gold sign + title [Master Stud Breeder]" },
	},
	SignColors = {
		[0] = Color3.fromRGB(132, 86, 48), -- ไม้
		[1] = Color3.fromRGB(196, 204, 214), -- เงิน
		[2] = Color3.fromRGB(246, 196, 60), -- ทอง
	},

	AnnounceRarities = { Special = true, Secret = true }, -- ประกาศทั้งเซิร์ฟ
	SuccessSoundId = "rbxassetid://138081500", -- เสียงเบา ๆ (เสียงเดียวกับ SleighCoin)

	-- ไอคอนรูปภาพ (กฎเจ้าของเกม: ห้ามใช้ Emoji ในเกม) สร้างด้วย tools/gen_coop_booth_icons.py
	-- ไฟล์: assets/ui/coop_booth/*.png  อัปโหลด 2026-12-15
	Icons = {
		Booth = "rbxassetid://101951707267351",
		Pig = "rbxassetid://124662608575886",
		Gene = "rbxassetid://86972135127130",
		Coin = "rbxassetid://108138813772708",
		Stamina = "rbxassetid://78045363149522",
		Rest = "rbxassetid://87125682611510",
		Bell = "rbxassetid://80301301267571",
		Celebrate = "rbxassetid://112240773822689",
		Heart = "rbxassetid://129021255261524",
		Star = "rbxassetid://84596049031322",
		Lock = "rbxassetid://119133557142258",
		Warning = "rbxassetid://77007050449198",
		PotionLv1 = "rbxassetid://110178762026011",
		PotionLv2 = "rbxassetid://115040052080401",
		PotionLv3 = "rbxassetid://90876849785476",
		Male = "rbxassetid://131338234563371",
		Female = "rbxassetid://113061172488352",
		Check = "rbxassetid://110172871396999",
		Refresh = "rbxassetid://118733866088317",
		Stop = "rbxassetid://80202837262390",
	},

	-- ตำแหน่งซุ้ม: อ้างอิง EntranceGate ของแต่ละฟาร์ม (แกน Right / Look ของ gate)
	BoothOffsetRight = -24,
	BoothOffsetLook = 4,
}

function Config.FeeFor(logicRarity: string?): { SystemFee: number, HostFeeMax: number }?
	if type(logicRarity) ~= "string" then
		return nil
	end
	return Config.Fees[logicRarity]
end

-- totalCost / hostIncome / coinSink ตามสเปกข้อ 4
function Config.Split(systemFee: number, hostFee: number): (number, number, number)
	local total = systemFee + hostFee
	local hostIncome = math.floor(hostFee * (1 - Config.HostFeeTax))
	return total, hostIncome, total - hostIncome
end

return Config
