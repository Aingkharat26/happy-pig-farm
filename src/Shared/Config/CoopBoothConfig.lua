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
		Booth = "rbxassetid://93493775465074",
		Pig = "rbxassetid://106271003565094",
		Gene = "rbxassetid://137931952956585",
		Coin = "rbxassetid://120310693369252",
		Stamina = "rbxassetid://131902281604443",
		Rest = "rbxassetid://114850616815488",
		Bell = "rbxassetid://108936565458851",
		Celebrate = "rbxassetid://125660001469334",
		Heart = "rbxassetid://126390393603483",
		Star = "rbxassetid://97295943947623",
		Lock = "rbxassetid://121310243103946",
		Warning = "rbxassetid://100716515249267",
		PotionLv1 = "rbxassetid://137435582268856",
		PotionLv2 = "rbxassetid://88278257456697",
		PotionLv3 = "rbxassetid://82866117022093",
		Male = "rbxassetid://113026737948930",
		Female = "rbxassetid://101598301576879",
		Check = "rbxassetid://82614168117049",
		Refresh = "rbxassetid://83983206285179",
		Stop = "rbxassetid://114957282797962",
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
