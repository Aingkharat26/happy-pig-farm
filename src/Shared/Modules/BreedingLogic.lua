--!strict
-- ReplicatedStorage.Shared.Modules.BreedingLogic
-- ระบบคำนวณและสุ่มระดับความหายากของลูกหมู (Pig Breeding System)
-- * รัน RollPigRarity ฝั่ง Server เพื่อป้องกันการโกง และแชร์ GetChances / GetPotionInfo ให้ฝั่ง UI แสดงผลแบบเรียลไทม์ *

local BreedingLogic = {}

-- ============================================================================
-- [1] ส่วนตั้งค่าสมดุลเกม (CONFIG) - ปรับจูนตัวเลขทั้งหมดได้จากตรงนี้
-- ============================================================================

-- ลำดับระดับหมูจากต่ำไปสูง (กฎเหล็ก: ห้ามใส่ "Limited" ในตารางสุ่มนี้เด็ดขาด — Limited หาได้จากอีเวนต์เท่านั้น)
local RARITY_ORDER: { string } = {
	"Common",
	"Uncommon",
	"Rare",
	"Epic",
	"Legend",
	"Special",
	"Secret",
}

-- น้ำหนักพื้นฐานในการสุ่มลูกหมู (Base Weights)
local BASE_WEIGHTS: { [string]: number } = {
	Common = 65,
	Uncommon = 24,
	Rare = 8,
	Epic = 2.3,
	Legend = 0.5,
	Special = 0.15,
	Secret = 0.05,
}

-- กลุ่มระดับที่จะได้รับตัวคูณโชค (Luck Multiplier)
local BOOSTED_RARITIES: { [string]: boolean } = {
	Rare = true,
	Epic = true,
	Legend = true,
	Special = true,
	Secret = true,
}

-- คะแนนยีนของพ่อแม่หมูแต่ละระดับ (Gene Scores)
local GENE_SCORES: { [string]: number } = {
	Common = 0,
	Uncommon = 10,
	Rare = 25,
	Epic = 50,
	Legend = 90,
	Special = 150,
	Secret = 250,
}

-- ข้อมูลน้ำยายีน (Gene Potions Config) สำหรับคำนวณโบนัสและแสดงผลบน UI / Shop / Tooltip
local POTIONS: { [number]: { Name: string, BonusScore: number, LuckPercentText: string, Description: string } } = {
	[0] = {
		Name = "None",
		BonusScore = 0,
		LuckPercentText = "+0%",
		Description = "ไม่ใช้น้ำยายีน (โอกาสปกติ)",
	},
	[1] = {
		Name = "Gene Potion Lv.1",
		BonusScore = 15,
		LuckPercentText = "+30% Rare Luck",
		Description = "เพิ่มโอกาสได้หมูระดับ Rare – Secret ขึ้น +30% (1.3 เท่า) สำหรับการผสมพันธุ์ 1 ครั้ง",
	},
	[2] = {
		Name = "Gene Potion Lv.2",
		BonusScore = 35,
		LuckPercentText = "+70% Rare Luck",
		Description = "เพิ่มโอกาสได้หมูระดับ Rare – Secret ขึ้น +70% (1.7 เท่า) สำหรับการผสมพันธุ์ 1 ครั้ง",
	},
	[3] = {
		Name = "Gene Potion Lv.3",
		BonusScore = 70,
		LuckPercentText = "+140% Rare Luck",
		Description = "เพิ่มโอกาสได้หมูระดับ Rare – Secret ขึ้น +140% (2.4 เท่า) สำหรับการผสมพันธุ์ 1 ครั้ง",
	},
}

-- ตัวแปรตั้งค่าสูตรตัวคูณโชค
local LUCK_SCORE_DIVISOR = 50        -- ตัวหารคะแนนรวม (1 + totalScore / 50)
local LUCKY_PASS_MULTIPLIER = 1.5    -- ตัวคูณพิเศษสำหรับผู้เล่นที่มี Lucky Pass
local MAX_LUCK_MULTIPLIER = 10       -- เพดานตัวคูณโชคสูงสุด (ไม่เกิน 10 เท่า)
local DEFAULT_RARITY = "Common"      -- ค่าเริ่มต้นปลอดภัยเมื่อส่ง Rarity ผิด
local DEFAULT_POTION_LEVEL = 0       -- ค่าเริ่มต้นปลอดภัยเมื่อส่ง Potion Level ผิด

-- ============================================================================
-- [2] ฟังก์ชันตรวจสอบความถูกต้อง (Validation) และคำนวณภายใน
-- ============================================================================

local rng = Random.new()

-- ตรวจสอบชื่อระดับหมู ห้ามเป็น Limited และต้องมีอยู่ในตาราง BASE_WEIGHTS
local function validateRarity(rarityInput: any, label: string): string
	if type(rarityInput) ~= "string" then
		warn(("[BreedingLogic] %s ไม่ใช่ string (%s) -> fallback เป็น '%s'"):format(label, typeof(rarityInput), DEFAULT_RARITY))
		return DEFAULT_RARITY
	end
	if rarityInput == "Legendary" then
		rarityInput = "Legend" -- PigBreedRegistry ใช้ "Legendary" ส่วนตารางนี้ใช้ "Legend"
	end
	if rarityInput == "Limited" then
		warn(("[BreedingLogic] %s เป็น 'Limited' ซึ่งห้ามใช้ในระบบสุ่มผสมพันธุ์ -> fallback เป็น '%s'"):format(label, DEFAULT_RARITY))
		return DEFAULT_RARITY
	end
	if BASE_WEIGHTS[rarityInput] == nil or GENE_SCORES[rarityInput] == nil then
		warn(("[BreedingLogic] ไม่พบระดับ '%s' สำหรับ %s -> fallback เป็น '%s'"):format(rarityInput, label, DEFAULT_RARITY))
		return DEFAULT_RARITY
	end
	return rarityInput
end

-- ตรวจสอบระดับน้ำยายีน (ต้องเป็นจำนวนเต็ม 0 ถึง 3)
local function validatePotionLevel(levelInput: any): number
	if type(levelInput) ~= "number" then
		if levelInput ~= nil then
			warn(("[BreedingLogic] potionLevel ไม่ใช่ตัวเลข (%s) -> fallback เป็น %d"):format(typeof(levelInput), DEFAULT_POTION_LEVEL))
		end
		return DEFAULT_POTION_LEVEL
	end
	local floored = math.floor(levelInput)
	if floored ~= levelInput or floored < 0 or floored > 3 then
		warn(("[BreedingLogic] potionLevel (%s) อยู่นอกช่วง 0-3 -> fallback เป็น %d"):format(tostring(levelInput), DEFAULT_POTION_LEVEL))
		return DEFAULT_POTION_LEVEL
	end
	return floored
end

-- คำนวณตัวคูณโชคและตารางน้ำหนักสุ่มใหม่ตามสูตร 5 ขั้นตอน
-- availableTiers (ไม่บังคับ): set ของระดับที่มีหมูให้สุ่มจริง เช่น { Common = true, ..., Special = true }
-- ระดับที่ไม่อยู่ใน set (เช่น Secret ที่ยังไม่มีหมู) จะได้น้ำหนัก 0 และไม่ถูกนับในเปอร์เซ็นต์
-- [CoopBooth 2026-12-15] แยกส่วนคำนวณจาก "ค่าเฉลี่ยยีนพ่อแม่" ออกมา เพื่อให้ซุ้มยืมพ่อแม่พันธุ์ส่งค่ายีนที่ปรับแล้ว (Host x0.8) ได้
-- โดย computeWeights เดิม (รับ Rarity) เรียกผ่านฟังก์ชันนี้ ผลลัพธ์จึงเหมือนเดิมทุกค่า
local function computeWeightsFromScore(avgParentScore: number, potionLevel: any, hasLuckyPass: any, availableTiers: any): ({ [string]: number }, number, number, number)
	local pLevel = validatePotionLevel(potionLevel)
	local luckyPass = (hasLuckyPass == true)
	if type(avgParentScore) ~= "number" or avgParentScore ~= avgParentScore or math.abs(avgParentScore) == math.huge then
		avgParentScore = 0
	end
	avgParentScore = math.max(0, avgParentScore)

	-- ขั้นที่ 2: บวกคะแนนโบนัสจากน้ำยายีน
	local potionData = POTIONS[pLevel] or POTIONS[DEFAULT_POTION_LEVEL]
	local totalScore = avgParentScore + potionData.BonusScore

	-- ขั้นที่ 3: คำนวณตัวคูณโชคพื้นฐาน
	local luckMultiplier = 1 + (totalScore / LUCK_SCORE_DIVISOR)

	-- ขั้นที่ 4: คูณเพิ่ม 1.5 เท่าถ้ามี Lucky Pass แล้วล็อกเพดานสูงสุดไม่ให้เกิน 10
	if luckyPass then
		luckMultiplier *= LUCKY_PASS_MULTIPLIER
	end
	luckMultiplier = math.min(luckMultiplier, MAX_LUCK_MULTIPLIER)

	-- ขั้นที่ 5: คำนวณน้ำหนักสุ่มใหม่ของแต่ละระดับ
	local weights: { [string]: number } = {}
	local totalWeight = 0
	for _, rarityName in ipairs(RARITY_ORDER) do
		local baseW = BASE_WEIGHTS[rarityName]
		local finalW = if BOOSTED_RARITIES[rarityName] then (baseW * luckMultiplier) else baseW
		if type(availableTiers) == "table" and availableTiers[rarityName] ~= true and rarityName ~= DEFAULT_RARITY then
			finalW = 0
		end
		weights[rarityName] = finalW
		totalWeight += finalW
	end

	return weights, totalWeight, luckMultiplier, totalScore
end

local function computeWeights(parent1Rarity: any, parent2Rarity: any, potionLevel: any, hasLuckyPass: any, availableTiers: any): ({ [string]: number }, number, number)
	local p1 = validateRarity(parent1Rarity, "parent1Rarity")
	local p2 = validateRarity(parent2Rarity, "parent2Rarity")

	-- ขั้นที่ 1: หาค่าเฉลี่ยคะแนนยีนของพ่อแม่หมู
	local avgParentScore = (GENE_SCORES[p1] + GENE_SCORES[p2]) / 2

	local weights, totalWeight, luckMultiplier = computeWeightsFromScore(avgParentScore, potionLevel, hasLuckyPass, availableTiers)
	return weights, totalWeight, luckMultiplier
end

local function rollWeights(weights: { [string]: number }, totalWeight: number): string
	local roll = rng:NextNumber() * totalWeight
	local cumulative = 0
	for _, rarityName in ipairs(RARITY_ORDER) do
		cumulative += weights[rarityName]
		if weights[rarityName] > 0 and roll <= cumulative then
			return rarityName
		end
	end
	return DEFAULT_RARITY
end

local function toChances(weights: { [string]: number }, totalWeight: number): { [string]: number }
	local chances: { [string]: number } = {}
	for _, rarityName in ipairs(RARITY_ORDER) do
		local pct = (weights[rarityName] / totalWeight) * 100
		chances[rarityName] = math.floor(pct * 100 + 0.5) / 100
	end
	return chances
end

-- ============================================================================
-- [3] ฟังก์ชันสาธารณะ (Public API)
-- ============================================================================

-- 1) สุ่มระดับลูกหมู 1 ตัว (แนะนำให้เรียกใช้ฝั่ง Server เท่านั้นเพื่อป้องกันการโกง)
function BreedingLogic.RollPigRarity(
	parent1Rarity: string,
	parent2Rarity: string,
	potionLevel: number?,
	hasLuckyPass: boolean?,
	availableTiers: { [string]: boolean }?
): string
	local weights, totalWeight = computeWeights(parent1Rarity, parent2Rarity, potionLevel or 0, hasLuckyPass, availableTiers)

	-- ขั้นที่ 6: Weighted Random สุ่มหาระดับลูกหมู 1 ตัว
	local roll = rng:NextNumber() * totalWeight
	local cumulative = 0
	for _, rarityName in ipairs(RARITY_ORDER) do
		cumulative += weights[rarityName]
		if weights[rarityName] > 0 and roll <= cumulative then
			return rarityName
		end
	end

	return DEFAULT_RARITY
end

-- 2) คืนค่าตารางเปอร์เซ็นต์โอกาสออกจริงของแต่ละระดับ (ทศนิยม 2 ตำแหน่ง) สำหรับโชว์บนหน้า UI แบบเรียลไทม์
function BreedingLogic.GetChances(
	parent1Rarity: string,
	parent2Rarity: string,
	potionLevel: number?,
	hasLuckyPass: boolean?,
	availableTiers: { [string]: boolean }?
): ({ [string]: number }, number)
	local weights, totalWeight, luckMultiplier = computeWeights(parent1Rarity, parent2Rarity, potionLevel or 0, hasLuckyPass, availableTiers)
	local chances: { [string]: number } = {}

	for _, rarityName in ipairs(RARITY_ORDER) do
		local pct = (weights[rarityName] / totalWeight) * 100
		-- ปัดเศษเป็นทศนิยม 2 ตำแหน่ง
		chances[rarityName] = math.floor(pct * 100 + 0.5) / 100
	end

	return chances, luckMultiplier
end

-- 3) คืนค่าข้อมูลน้ำยายีน (Name, LuckPercentText, Description) สำหรับแสดงใน Shop และ Tooltip
function BreedingLogic.GetPotionInfo(potionLevel: number?): { Name: string, LuckPercentText: string, Description: string }
	local validLevel = validatePotionLevel(potionLevel)
	local info = POTIONS[validLevel] or POTIONS[DEFAULT_POTION_LEVEL]
	return {
		Name = info.Name,
		LuckPercentText = info.LuckPercentText,
		Description = info.Description,
	}
end

-- 4) แปลงชื่อระดับระหว่าง PigBreedRegistry ("Legendary") กับตารางนี้ ("Legend")
function BreedingLogic.ToLogicRarity(registryRarity: string?): string
	if registryRarity == "Legendary" then
		return "Legend"
	end
	return registryRarity or DEFAULT_RARITY
end

function BreedingLogic.ToRegistryRarity(logicRarity: string?): string
	if logicRarity == "Legend" then
		return "Legendary"
	end
	return logicRarity or DEFAULT_RARITY
end

-- 5) set ของระดับที่มีหมูผสมได้จริงใน PigBreedRegistry (ไม่รวม Limited) — ใช้ร่วมกันทั้ง Server และ UI ให้ตัวเลขตรงกัน
function BreedingLogic.IsBreedablePig(breed: any): boolean
	return type(breed) == "table"
		and breed.IsProductionEnabled ~= false
		and breed.IsObtainable ~= false
		and breed.BreedingEnabled ~= false
		and type(breed.Rarity) == "string"
		and breed.Rarity ~= "Limited"
end

function BreedingLogic.BuildAvailableTiers(registry: any): { [string]: boolean }
	local tiers: { [string]: boolean } = {}
	if type(registry) == "table" and type(registry.ById) == "table" then
		for _, breed in registry.ById do
			if BreedingLogic.IsBreedablePig(breed) then
				local logicName = BreedingLogic.ToLogicRarity(breed.Rarity)
				if BASE_WEIGHTS[logicName] ~= nil then
					tiers[logicName] = true
				end
			end
		end
	end
	tiers[DEFAULT_RARITY] = true
	return tiers
end

-- ============================================================================
-- [CoopBooth 2026-12-15] ฟังก์ชันที่รับ "ค่าเฉลี่ยยีนพ่อแม่ที่คำนวณแล้ว" (ไม่แก้ตาราง GENE_SCORES)
-- ============================================================================

-- 6) คะแนนยีนของระดับหมู (รับ "Legendary" ได้, Limited/ไม่รู้จัก = 0)
function BreedingLogic.GetGeneScore(rarity: string?): number
	if rarity == "Legendary" then rarity = "Legend" end
	local s = if type(rarity) == "string" then GENE_SCORES[rarity] else nil
	return s or 0
end

-- 7) ค่าเฉลี่ยยีนแบบซุ้ม: (Guest + Host x borrowedMultiplier) / 2
function BreedingLogic.GetCoopParentScore(guestRarity: string?, hostRarity: string?, borrowedMultiplier: number?): (number, number, number)
	local guest = BreedingLogic.GetGeneScore(guestRarity)
	local borrowed = BreedingLogic.GetGeneScore(hostRarity) * (if type(borrowedMultiplier) == "number" then borrowedMultiplier else 1)
	return (guest + borrowed) / 2, guest, borrowed
end

-- 8) ตารางเปอร์เซ็นต์จากค่าเฉลี่ยยีน: คืน chances, luckMultiplier, totalScore (= avg + potion)
function BreedingLogic.GetChancesFromScore(avgParentScore: number, potionLevel: number?, hasLuckyPass: boolean?, availableTiers: { [string]: boolean }?): ({ [string]: number }, number, number)
	local weights, totalWeight, luck, totalScore = computeWeightsFromScore(avgParentScore, potionLevel or 0, hasLuckyPass, availableTiers)
	return toChances(weights, totalWeight), luck, totalScore
end

-- 9) สุ่มระดับลูกหมูจากค่าเฉลี่ยยีน (Server เท่านั้น)
function BreedingLogic.RollFromScore(avgParentScore: number, potionLevel: number?, hasLuckyPass: boolean?, availableTiers: { [string]: boolean }?): string
	local weights, totalWeight = computeWeightsFromScore(avgParentScore, potionLevel or 0, hasLuckyPass, availableTiers)
	return rollWeights(weights, totalWeight)
end

function BreedingLogic.GetPotionBonus(potionLevel: number?): number
	local info = POTIONS[validatePotionLevel(potionLevel)]
	return if info then info.BonusScore else 0
end

BreedingLogic.RARITY_ORDER = table.freeze(table.clone(RARITY_ORDER))

return BreedingLogic
