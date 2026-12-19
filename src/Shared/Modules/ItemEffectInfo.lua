--!strict
-- ReplicatedStorage.Shared.Modules.ItemEffectInfo
-- [BagItemDetails 2026-12-17] ข้อความผลของไอเทมในกระเป๋า (เพิ่มน้ำหนัก / ความสุข / เร่งโตกี่นาที ...)
-- ตัวเลขทุกตัวอ่านจาก config ตัวจริงตอนรัน (ไม่ hard-code) เพื่อให้ตรงกับที่ Server ใช้จริง:
--   อาหาร        PigCareConfig.FoodMenu[FoodId].WeightGainKg / .Happiness  (FeedingManager.serve)
--                FarmLevelConfig.FeedExp[FoodId]                          (FeedingManager.serve)
--   เร่งโต       ItemRegistry.GrowthBoostSeconds / InstantAdult             (FarmUpgradeAndFactoryService GrowthPotion)
--   เร่งคลอด     ItemRegistry.LaborReduceSeconds                            (LaborPotion)
--   บำรุง        ItemRegistry.RecoveryReduceSeconds / InstantRecovery / OneUsePerPig (RecoveryPotion)
--   ขวดยีน      BreedingLogic.GetPotionBonus / GetChancesFromScore (luck)  (PigBreedingService)
--   รีสเตตัส     PigStats.GetRerollCost(0)                                  (RerollStats)
--   ยารักษา      ItemRegistry.I002.CureHealth                               (Cure)
--   ยาพิษ        ItemRegistry.I003.WeightLossFraction / PoisonSaleMultiplier
--   วัตถุดิบ     FactoryRecipeConfig.Recipes (ใช้ทำอะไรได้บ้าง)
-- ไอคอน = รูปที่เจนใหม่ (assets/ui/bag_item_details/asset_ids.json) ห้ามใช้ emoji

local Shared = script.Parent.Parent

local function safeRequire(inst: Instance?): any
	if not inst then return nil end
	local ok, mod = pcall(require, inst :: ModuleScript)
	return if ok then mod else nil
end

local ItemRegistry = safeRequire(Shared.Config:FindFirstChild("ItemRegistry")) or {}
local PigCareConfig = safeRequire(Shared.Config:FindFirstChild("PigCareConfig"))
local FarmLevelConfig = safeRequire(Shared.Config:FindFirstChild("FarmLevelConfig"))
local FactoryRecipeConfig = safeRequire(Shared.Config:FindFirstChild("FactoryRecipeConfig"))
local BreedingLogic = safeRequire(Shared.Modules:FindFirstChild("BreedingLogic"))
local PigStats = safeRequire(Shared.Modules:FindFirstChild("PigStats"))

local ItemEffectInfo = {}

ItemEffectInfo.Icons = table.freeze({
	WeightUp = "rbxassetid://85575845340912",
	Happy = "rbxassetid://137810870221468",
	Exp = "rbxassetid://79808545713919",
	GrowTime = "rbxassetid://128700416037349",
	GrowInstant = "rbxassetid://108560843361387",
	LaborTime = "rbxassetid://125578964200031",
	RecoveryTime = "rbxassetid://105601301614215",
	RecoveryInstant = "rbxassetid://119431352670117",
	Once = "rbxassetid://77541187242172",
	Cure = "rbxassetid://75643320085133",
	Health = "rbxassetid://107281148148064",
	GeneScore = "rbxassetid://79736469259526",
	Luck = "rbxassetid://112017426558518",
	Reroll = "rbxassetid://91840610570048",
	CoinCost = "rbxassetid://129304402462955",
	WeightDown = "rbxassetid://71058251453351",
	PriceDown = "rbxassetid://92414638548938",
	Craft = "rbxassetid://129426018793013",
	Info = "rbxassetid://86059691166653",
})

-- Note = true: a "how to use" hint (no number); the bag may hide it when space is tight
export type Line = { Icon: string, Text: string, Color: Color3, Note: boolean }

local GOOD = Color3.fromRGB(46, 140, 64)
local TIME = Color3.fromRGB(40, 112, 176)
local PINK = Color3.fromRGB(196, 58, 118)
local GENE = Color3.fromRGB(118, 66, 196)
local BAD = Color3.fromRGB(200, 52, 60)
local NOTE = Color3.fromRGB(120, 86, 52)

local function fmtNum(n: number): string
	if math.abs(n - math.round(n)) < 0.001 then
		return tostring(math.round(n))
	end
	return ("%.1f"):format(n)
end

-- 300 -> "5 นาที", 3600 -> "1 ชั่วโมง", 5400 -> "1 ชม. 30 นาที"
function ItemEffectInfo.FormatDuration(sec: number, isEn: boolean): string
	local total = math.max(0, math.floor(sec + 0.5))
	local h = total // 3600
	local m = (total % 3600) // 60
	local s = total % 60
	if h > 0 and m == 0 and s == 0 then
		return if isEn then ("%d hr"):format(h) else ("%d ชั่วโมง"):format(h)
	elseif h > 0 then
		return if isEn then ("%d hr %d min"):format(h, m) else ("%d ชม. %d นาที"):format(h, m)
	elseif m > 0 and s == 0 then
		return if isEn then ("%d min"):format(m) else ("%d นาที"):format(m)
	elseif m > 0 then
		return if isEn then ("%d min %d s"):format(m, s) else ("%d นาที %d วินาที"):format(m, s)
	end
	return if isEn then ("%d s"):format(s) else ("%d วินาที"):format(s)
end

local function line(icon: string, text: string, color: Color3): Line
	return { Icon = icon, Text = text, Color = color, Note = (color == NOTE and icon == ItemEffectInfo.Icons.Info) }
end

local function itemName(id: string, isEn: boolean): string
	local spec = ItemRegistry[id]
	if type(spec) ~= "table" then return id end
	return tostring(if isEn then spec.Name else spec.TH)
end

-- คืนรายการบรรทัดผลของไอเทม (1-3 บรรทัด) สำหรับแผงรายละเอียดในกระเป๋า
function ItemEffectInfo.Get(id: string, isEn: boolean): { Line }
	local I = ItemEffectInfo.Icons
	local spec = ItemRegistry[id]
	local out: { Line } = {}
	if type(spec) ~= "table" then return out end

	-- อาหารหมู (I016-I025)
	if spec.Category == "Food" and type(spec.FoodId) == "string" then
		local menu = PigCareConfig and PigCareConfig.FoodMenu
		local food = if type(menu) == "table" then menu[spec.FoodId] else nil
		local kg = tonumber(food and food.WeightGainKg) or tonumber(spec.WeightGainKg)
		if kg then
			table.insert(out, line(I.WeightUp, if isEn then ("+%s kg weight per pig"):format(fmtNum(kg)) else ("น้ำหนัก +%s กก./ตัว"):format(fmtNum(kg)), GOOD))
		end
		local happy = tonumber(food and food.Happiness)
		if happy then
			table.insert(out, line(I.Happy, if isEn then ("+%d Happiness"):format(happy) else ("ความสุข +%d"):format(happy), PINK))
		end
		local exp = FarmLevelConfig and type(FarmLevelConfig.FeedExp) == "table" and tonumber(FarmLevelConfig.FeedExp[spec.FoodId])
		if exp then
			table.insert(out, line(I.Exp, if isEn then ("+%d Farm EXP"):format(exp) else ("EXP ฟาร์ม +%d"):format(exp), TIME))
		end
		return out
	end

	-- โพชั่นเร่งโต (I004/I007/I008/I009)
	if spec.GrowthTier then
		if spec.InstantAdult == true then
			table.insert(out, line(I.GrowInstant, if isEn then "Grows to Adult instantly (100%)" else "โตเต็มวัยทันที (100%)", GOOD))
		else
			local sec = tonumber(spec.GrowthBoostSeconds)
			if sec and sec > 0 then
				local d = ItemEffectInfo.FormatDuration(sec, isEn)
				table.insert(out, line(I.GrowTime, if isEn then ("Grow time -%s"):format(d) else ("เร่งโต %s"):format(d), TIME))
			elseif tonumber(spec.GrowthBoostFrac) then
				local pct = math.round(spec.GrowthBoostFrac * 100)
				table.insert(out, line(I.GrowTime, if isEn then ("Grow +%d%%"):format(pct) else ("เร่งโต +%d%%"):format(pct), TIME))
			end
		end
		table.insert(out, line(I.Info, if isEn then "For pigs not yet Adult" else "ใช้กับน้องหมูที่ยังไม่โตเต็มวัย", NOTE))
		return out
	end

	-- น้ำยาเร่งคลอด (I026-I028)
	if spec.LaborTier then
		local d = ItemEffectInfo.FormatDuration(tonumber(spec.LaborReduceSeconds) or 0, isEn)
		table.insert(out, line(I.LaborTime, if isEn then ("Pregnancy time -%s"):format(d) else ("ลดเวลาตั้งท้อง %s"):format(d), PINK))
		table.insert(out, line(I.Info, if isEn then "For pregnant mother pigs" else "ใช้กับแม่หมูที่กำลังตั้งท้อง", NOTE))
		return out
	end

	-- น้ำยาบำรุง / ฟื้นพลังผสม (I029-I032)
	if spec.RecoveryTier then
		if spec.InstantRecovery == true then
			table.insert(out, line(I.RecoveryInstant, if isEn then "Clears breeding cooldown instantly" else "ล้างเวลาพักฟื้นหลังผสมทันที", GOOD))
			table.insert(out, line(I.Info, if isEn then "Ready to breed again right away" else "พร้อมผสมพันธุ์ใหม่ได้เลย", NOTE))
		else
			local d = ItemEffectInfo.FormatDuration(tonumber(spec.RecoveryReduceSeconds) or 0, isEn)
			table.insert(out, line(I.RecoveryTime, if isEn then ("Breeding cooldown -%s"):format(d) else ("ลดเวลาพักฟื้นหลังผสม %s"):format(d), TIME))
			if spec.OneUsePerPig == true then
				table.insert(out, line(I.Once, if isEn then "1 use per pig (Lv.1-3 shared)" else "ใช้ได้ 1 ครั้ง/ตัว (รวม Lv.1-3)", NOTE))
			end
		end
		return out
	end

	-- ขวดยีนกลายพันธุ์ (I010-I012)
	if spec.GeneTier then
		local tier = tonumber(spec.GeneTier) or 0
		local bonus = if BreedingLogic and BreedingLogic.GetPotionBonus then BreedingLogic.GetPotionBonus(tier) else nil
		if bonus then
			table.insert(out, line(I.GeneScore, if isEn then ("+%d Gene Score"):format(bonus) else ("คะแนนยีน +%d"):format(bonus), GENE))
		end
		if BreedingLogic and BreedingLogic.GetChancesFromScore then
			local ok, _, luck = pcall(BreedingLogic.GetChancesFromScore, 0, tier, false, nil)
			if ok and type(luck) == "number" then
				table.insert(out, line(I.Luck, if isEn then ("Rare-Secret luck x%s"):format(fmtNum(luck)) else ("โชค Rare-Secret x%s"):format(fmtNum(luck)), GOOD))
			end
		end
		table.insert(out, line(I.Info, if isEn then "Use when breeding (1 time)" else "ใช้ตอนกดผสมพันธุ์ (1 ครั้ง)", NOTE))
		return out
	end

	-- น้ำยารีสเตตัส (I013)
	if spec.RerollPotion == true then
		table.insert(out, line(I.Reroll, if isEn then "Re-rolls STR/VIT/LUK/AGI" else "สุ่ม STR/VIT/LUK/AGI ใหม่", GENE))
		local cost = if PigStats and PigStats.GetRerollCost then PigStats.GetRerollCost(0) else nil
		if type(cost) == "table" then
			local coins = tonumber(cost.Coins) or 0
			local potions = tonumber(cost.Potions) or 1
			table.insert(out, line(I.CoinCost, if isEn then ("Uses %d bottle + %d coins"):format(potions, coins) else ("ใช้ %d ขวด + %d เหรียญ/ครั้ง"):format(potions, coins), NOTE))
		end
		return out
	end

	-- [Expeditions 2026-12-17] ไอเทมสำรวจ (I033-I037)
	if spec.ExpVitalityTonic == true then
		table.insert(out, line(I.RecoveryInstant, if isEn then "Ends expedition Resting instantly" else "ล้างเวลาพักฟื้นหลังสำรวจทันที", GOOD))
		table.insert(out, line(I.Info, if isEn then "For pigs Resting after an expedition" else "ใช้กับหมูที่กำลังพักฟื้นหลังกลับจากสำรวจ", NOTE))
		return out
	end
	if spec.ExpFocusRestat == true then
		table.insert(out, line(I.Reroll, if isEn then "Re-rolls ONE chosen stat (min 50% of cap)" else "สุ่มใหม่ 1 ค่าที่เลือก (ขั้นต่ำ 50% ของเพดาน)", GENE))
		table.insert(out, line(I.Info, if isEn then "Pick STR / VIT / LUK / AGI" else "เลือก STR / VIT / LUK / AGI ได้เอง", NOTE))
		return out
	end
	if spec.ExpPrimeRestat == true then
		table.insert(out, line(I.Reroll, if isEn then "Re-rolls all 4 stats (min 45% of cap)" else "สุ่มใหม่ทั้ง 4 ค่า (ขั้นต่ำ 45% ของเพดาน)", GENE))
		table.insert(out, line(I.Info, if isEn then "No coin cost, 1 bottle per use" else "ไม่เสียเหรียญ ใช้ 1 ขวด/ครั้ง", NOTE))
		return out
	end
	if spec.ExpCapReroll == true then
		table.insert(out, line(I.GeneScore, if isEn then "Re-rolls the stat CAP (Potential stars)" else "สุ่มเพดานสเตตัสใหม่ (ดาว Potential)", GENE))
		table.insert(out, line(I.Once, if isEn then "Secret pigs only - never drops below current-1" else "ใช้ได้กับหมู Secret เท่านั้น - ไม่ต่ำกว่าเดิม 1 ดาว", BAD))
		return out
	end
	if spec.ExpSpeedTicket == true then
		table.insert(out, line(I.GrowInstant, if isEn then "Finishes one expedition now" else "ทำให้การสำรวจ 1 รอบเสร็จทันที", TIME))
		table.insert(out, line(I.Info, if isEn then "Use from the airship dock" else "กดใช้ที่ท่าเรือเหาะ", NOTE))
		return out
	end

	-- ยารักษา / ยาแก้พิษ (I002)
	if id == "I002" then
		table.insert(out, line(I.Cure, if isEn then "Cures sickness & poison" else "หายป่วย / หายพิษทันที", BAD))
		local hp = tonumber(spec.CureHealth) or 100
		table.insert(out, line(I.Health, if isEn then ("Health back to %d%%"):format(hp) else ("พลังชีวิตกลับเป็น %d%%"):format(hp), GOOD))
		return out
	end

	-- ยาพิษแกล้งเพื่อน (I003)
	if id == "I003" then
		local wl = tonumber(spec.WeightLossFraction)
		if wl then
			local pct = math.round(wl * 100)
			table.insert(out, line(I.WeightDown, if isEn then ("Friend's pig weight -%d%%"):format(pct) else ("น้ำหนักหมูเพื่อน -%d%%"):format(pct), BAD))
		end
		local sm = tonumber(spec.PoisonSaleMultiplier)
		if sm then
			local pct = math.round((1 - sm) * 100)
			table.insert(out, line(I.PriceDown, if isEn then ("Sale price -%d%% until cured"):format(pct) else ("ราคาขาย -%d%% จนกว่าจะรักษา"):format(pct), BAD))
		end
		return out
	end

	-- อื่น ๆ: ใช้คำอธิบายจาก ItemRegistry
	local desc = if isEn then spec.Desc else spec.DescTH
	if type(desc) == "string" and desc ~= "" then
		table.insert(out, line(I.Info, desc, NOTE))
	end
	return out
end

-- วัตถุดิบ: ใช้ทำอะไรได้บ้าง (จากสูตรโรงงาน FactoryRecipeConfig) -> ข้อความ 1 บรรทัด หรือ nil
function ItemEffectInfo.GetMaterialUse(matId: string, isEn: boolean): Line?
	local recipes = FactoryRecipeConfig and FactoryRecipeConfig.Recipes
	if type(recipes) ~= "table" then return nil end
	local names: { string } = {}
	local seen: { [string]: boolean } = {}
	for _, r in ipairs(recipes) do
		for _, ing in ipairs(r.Ingredients or {}) do
			if ing.MaterialId == matId and not seen[r.OutputItemId] then
				seen[r.OutputItemId] = true
				table.insert(names, ("%s (x%d)"):format(itemName(r.OutputItemId, isEn), tonumber(ing.Qty) or 1))
			end
		end
	end
	if #names == 0 then return nil end
	return line(ItemEffectInfo.Icons.Craft, (if isEn then "Crafts: " else "ใช้ทำ: ") .. table.concat(names, ", "), TIME)
end

return ItemEffectInfo
