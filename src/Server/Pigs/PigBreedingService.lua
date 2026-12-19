local Shared=game:GetService("ReplicatedStorage").Shared
local Http=game:GetService("HttpService")
local Config=require(Shared.Config.PigBreedingConfig)
local Market=require(Shared.Config.PigEconomyConfig)
local Registry=require(Shared.Config.PigBreedRegistry)
local PigStats=require(Shared.Modules.PigStats)
local Store=require(script.Parent.Parent.Data.PigDataStore)
local Economy=require(script.Parent.Parent.Services.EconomyService)
local TelemetryService=require(script.Parent.Parent.Services.TelemetryService)
local ItemRegistry=require(Shared.Config.ItemRegistry)
local BreedingLogic=require(Shared.Modules.BreedingLogic)
local PigLocks=require(script.Parent.PigLocks) -- [CoopBooth 2026-12-15]
local random=Random.new()
local Breeding={}

local function finite(value)
 return type(value)=="number" and value==value and math.abs(value)<math.huge
end

function Breeding.Available(player)
 local records,pregnancies=Store.List(player),Store.Pregnancies(player)
 if not records or not pregnancies then return 0 end
 local slots=player:GetAttribute("FarmCapacity") or Market.FarmCapacity
 for _,data in records do
  if not data.InStorage then slots-=1 end
 end
 for _,entry in pregnancies do
  if entry.Status=="Pregnant" then
   local mother=records[entry.MotherId]
   if mother and not mother.InStorage then
    slots-=entry.Reserved
   end
  end
 end
 return math.max(0,slots)
end

function Breeding.ReservedSlotsForMother(player, pigId)
 local pregnancies=Store.Pregnancies(player)
 local data=Store.Get(player, pigId)
 if not pregnancies or not data or not data.PregnancyId then return 0 end
 local entry=pregnancies[data.PregnancyId]
 if entry and entry.Status=="Pregnant" and entry.MotherId==pigId then
  return entry.Reserved or 0
 end
 return 0
end

-- [CoopBooth 2026-12-15] ignoreLock=true ใช้ตอนตรวจหมูในซุ้มเอง (หมูในซุ้มถูกล็อกไว้ไม่ให้ผสมในคอก)
function Breeding.Reason(data, ignoreLock)
 if not data then return "BreedOwner" end
 if not ignoreLock then
  local locked=PigLocks.Reason(data.Id)
  if locked then return locked end
 end
 if data.InStorage then return "BreedStorage" end
 if data.ExpeditionId or data.State=="Expedition" then return "OnExpedition" end
 local breed=Registry.ById[data.BreedId]
 if not breed or not breed.IsProductionEnabled or breed.BreedingEnabled==false then return "BreedUnavailable" end
 if data.PregnancyId then return "BreedReserved" end
 if (data.BreedingCooldownRemaining or 0)>0 then return "BreedCooldown" end
 local g=data.GrowthState
 if not g or g.Stage~="Adult" or not g.IsMature then return "BreedAdult" end
 if data.Gender~="Male" and data.Gender~="Female" then return "BreedSex" end
 if (data.Health or 0)<Config.Minimum.Health then return "BreedHealth" end
 if (data.Hunger or 0)<Config.Minimum.Hunger or (data.Thirst or 0)<Config.Minimum.Thirst
    or (data.Cleanliness or 0)<Config.Minimum.Cleanliness or (data.Happiness or 0)<Config.Minimum.Happiness then
  return "BreedCare"
 end
 return nil
end

function Breeding.PairReason(a,b)
 if a==b then return "BreedSamePig" end
 local blocked=Breeding.Reason(a) or Breeding.Reason(b)
 if blocked then return blocked end
 if a.Gender==b.Gender then return "BreedSex" end
 return nil
end

local TIER_ORDER = {"Common","Uncommon","Rare","Epic","Special","Legendary","Secret"}

local function normRarity(r: string): string
    return if r == "Legend" then "Legendary" else r
end

-- Auto-build breeding pools from PigBreedRegistry (includes every non-Limited pig automatically)
local TIER_POOLS: {[string]: {string}} = {}
for _, tierName in ipairs(TIER_ORDER) do
    TIER_POOLS[tierName] = {}
end
for _, id in ipairs(Registry.OrderedIds) do
    local breed = Registry.ById[id]
    local r = if breed and type(breed.Rarity) == "string" then normRarity(breed.Rarity) else ""
    if breed
        and breed.IsProductionEnabled ~= false
        and breed.IsObtainable ~= false
        and breed.BreedingEnabled ~= false
        and r ~= "Limited"
        and TIER_POOLS[r] then
        table.insert(TIER_POOLS[r], id)
    end
end

local function pickPoolForTier(targetTier: string): {string}
    local direct = TIER_POOLS[targetTier]
    if direct and #direct > 0 then
        return direct
    end
    local idx = table.find(TIER_ORDER, targetTier) or 2
    for i = idx, 1, -1 do
        local p = TIER_POOLS[TIER_ORDER[i]]
        if p and #p > 0 then
            return p
        end
    end
    return {"C001"}
end
-- Gene Score spec (2026-12-14): offspring rarity comes ONLY from BreedingLogic.RollPigRarity.
-- Tiers with no breedable pig (e.g. Secret) get weight 0 there, so they are never rolled.
local AVAILABLE_TIERS = BreedingLogic.BuildAvailableTiers(Registry)
local function logicRank(registryRarity)
    return table.find(BreedingLogic.RARITY_ORDER, BreedingLogic.ToLogicRarity(registryRarity)) or 1
end

-- All outcome inputs are server-owned and resolved only on a committed pregnancy.
function Breeding.ResolveOffspring(father,mother,geneTier,hasLuckyPass)
 local entry
 local breedSource = "Inherited"
 local recipeId: string? = nil
 local fBreed = Registry.ById[father.BreedId]
 local mBreed = Registry.ById[mother.BreedId]

 local secretRecipe = if Config.FindSecretRecipe then Config.FindSecretRecipe(father.BreedId, mother.BreedId, geneTier) else nil
 if secretRecipe then
  local rChance = if geneTier and geneTier > 0 then secretRecipe.GeneChance else secretRecipe.BaseChance
  if random:NextNumber() < rChance then
   entry = secretRecipe.ResultBreedId
   recipeId = secretRecipe.Id
   breedSource = "SecretRecipe"
  end
 end

 if not entry then
  -- Gene Score spec: rarity = weighted roll from both parents' gene scores + potion + Lucky Pass.
  local fRarity = if fBreed then fBreed.Rarity else "Common"
  local mRarity = if mBreed then mBreed.Rarity else "Common"
  local potionLevel = if type(geneTier) == "number" then math.clamp(math.floor(geneTier), 0, 3) else 0
  local rolled = BreedingLogic.RollPigRarity(
   BreedingLogic.ToLogicRarity(fRarity), BreedingLogic.ToLogicRarity(mRarity),
   potionLevel, hasLuckyPass == true, AVAILABLE_TIERS
  )
  local tier = BreedingLogic.ToRegistryRarity(rolled)
  local pool = pickPoolForTier(tier)
  entry = pool[random:NextInteger(1, #pool)]
  breedSource = if logicRank(tier) > math.max(logicRank(fRarity), logicRank(mRarity)) then "TierMutation" else "Inherited"
 end

 if not Registry.ById[entry] then
  entry = "C001"
 end
 local function generation(v) return if finite(v) then math.max(0,math.floor(v)) else 0 end
 local offspringBreed = Registry.ById[entry]
 local nextGen = math.max(generation(father.Generation),generation(mother.Generation))+1
 local childStats, childPotential, genetics = PigStats.InheritFromParents(
  father, mother, offspringBreed.Rarity, geneTier, nextGen, random
 )
 genetics.BreedSource = breedSource
 if recipeId then
  genetics.RecipeId = recipeId
 end

 return {
  Id=Http:GenerateGUID(false),BreedId=entry,
  Gender=if offspringBreed and offspringBreed.FixedGender then offspringBreed.FixedGender elseif random:NextNumber()<Config.MaleProbability then "Male" else "Female",
  Generation=nextGen,
  Stats=childStats,
  Potential=childPotential,
  Genetics=genetics,
 }
end

function Breeding.Begin(player,a,b,sequence,geneItemId)
 if type(sequence)~="number" then return false,"Invalid" end
 local geneSpec = if type(geneItemId) == "string" and geneItemId ~= "" then ItemRegistry[geneItemId] else nil
 if type(geneItemId) == "string" and geneItemId ~= "" then
  if not geneSpec or not geneSpec.GeneTier then return false,"InvalidGene" end
  if not Economy.HasItem(player, geneItemId, 1) then return false,"NoGeneVial" end
 end
 local blocked=Breeding.PairReason(a,b)
 if blocked then return false,blocked end
 if Store.Get(player,a.Id)~=a or Store.Get(player,b.Id)~=b then return false,"BreedOwner" end
 if Breeding.Available(player)<Config.OffspringCount then return false,"FarmFull" end
 local pregnancies=Store.Pregnancies(player)
 if not pregnancies then return false,"Unavailable" end
 return Economy.Transaction(player,sequence,"Breeding", -Config.Fee,function()
  local father=if a.Gender=="Male" then a else b
  local mother=if a.Gender=="Female" then a else b
  local id=Http:GenerateGUID(false)
  -- Lucky Pass: no game pass exists yet; a future pass only has to set this player attribute.
  local hasLuckyPass = player:GetAttribute("HasLuckyPass") == true
  local geneTier = if geneSpec then geneSpec.GeneTier else nil
  if geneSpec and geneItemId then
   if not Economy.RemoveItem(player, geneItemId, 1) then
    return false,"NoGeneVial"
   end
  end
  local outcome=Breeding.ResolveOffspring(father,mother,geneTier,hasLuckyPass)
  local breed=Registry.ById[outcome.BreedId]
  if not breed or not breed.IsProductionEnabled then return false,"BreedUnavailable" end
  local children={outcome}
  for i=2,Config.OffspringCount do children[i]=Breeding.ResolveOffspring(father,mother,geneTier,hasLuckyPass) end
  local pregDuration = Config.Duration
  if mother.FoxFireBlessed == true or father.FoxFireBlessed == true then
   pregDuration = math.max(1, math.floor(pregDuration * 0.80 + 0.5))
  end
  pregnancies[id]={
   Id=id,Status="Pregnant",MotherId=mother.Id,FatherId=father.Id,
   MotherBreedId=mother.BreedId,FatherBreedId=father.BreedId,
   MotherName=mother.Name,FatherName=father.Name,
   Remaining=pregDuration,Duration=pregDuration,Reserved=#children,Children=children,
   Sequence=sequence,
  }
  father.PregnancyId,mother.PregnancyId=id,id
  return true,id
 end)
end

function Breeding.PendingBirth(player,data)
 local pregnancies=Store.Pregnancies(player)
 return data.BirthPregnancyId~=nil and pregnancies~=nil and pregnancies[data.BirthPregnancyId]~=nil
end

function Breeding.Status(player,data)
 local pregnancies=Store.Pregnancies(player)
 local row=pregnancies and data.PregnancyId and pregnancies[data.PregnancyId]
 local isMother=row~=nil and row.MotherId==data.Id and row.Status=="Pregnant"
 return {
  Pregnant=isMother,Reserved=data.PregnancyId~=nil,
  Ready=isMother and (row.Remaining or 0)<=0, -- [PlayerBirth 2026-12-19]
  Remaining=if isMother then math.max(0,math.ceil(row.Remaining)) else 0,
  Duration=if isMother then row.Duration else Config.Duration,
  FatherName=if isMother then row.FatherName else nil,
  Cooldown=math.ceil(data.BreedingCooldownRemaining or 0),Reason=Breeding.Reason(data),
 }
end

function Breeding.Publish(player,data,model)
 local s=Breeding.Status(player,data)
 local attrs={IsPregnant=s.Pregnant,BreedingReserved=s.Reserved,PregnancyRemaining=s.Remaining,
  PregnancyDuration=s.Duration,PregnancyFather=s.FatherName or "",BreedingCooldown=s.Cooldown,BreedingReason=s.Reason or "BreedEligible",
  RecoveryPotionUsed=(data.RecoveryPotionUsed==true),
  ReadyToBirth=(s.Ready==true)} -- [PlayerBirth 2026-12-19] ครบกำหนดแล้ว รอผู้เล่นกดคลอด
 for k,v in attrs do if model:GetAttribute(k)~=v then model:SetAttribute(k,v) end end
end

local function grant(player,row,records)
 local first,second=records[row.FatherId],records[row.MotherId]
 if not first or not second or first.PregnancyId~=row.Id or second.PregnancyId~=row.Id then return false end
 local born={}
 for i,child in row.Children do
  local breed=Registry.ById[child.BreedId]
  if not breed or not breed.IsProductionEnabled then return false end
  local old=records[child.Id]
  if old and old.BirthPregnancyId~=row.Id then return false end
  if not old then
   local data=Store.Create(player.UserId,breed.Species,breed.DisplayName,child.Id)
   data.Gender,data.Generation,data.AcquisitionMethod=child.Gender,child.Generation,"Breeding"
   data.ParentAId,data.ParentBId=row.FatherId,row.MotherId
   data.FatherBreedId,data.MotherBreedId=row.FatherBreedId,row.MotherBreedId
   data.FatherName,data.MotherName=row.FatherName,row.MotherName
   data.BirthPregnancyId=row.Id
   if type(child.Potential)=="number" then
    data.Potential=math.clamp(math.floor(child.Potential+0.5),1,5)
   end
   if type(child.Stats)=="table" then
    data.Stats=PigStats.Normalize(child.Stats,breed.Rarity,data.Potential)
   end
   if type(child.Genetics)=="table" then
    data.Genetics=table.clone(child.Genetics)
   end
   data.State=PigStats.ComputeState(data)
   born[i]=data
  end
 end
 for _,data in born do
  if not Store.Insert(player,data) then return false end
  TelemetryService.RecordBreedBorn(player, data.Genetics and data.Genetics.BreedSource, data.Genetics and data.Genetics.MutationTag)
 end
 row.Status,row.Reserved="PendingSpawn",0
 for _,parent in {first,second} do
  parent.PregnancyId=nil
  local cd = Config.Cooldown
  if parent.FoxFireBlessed == true then
   cd = math.max(1, math.floor(cd * 0.80 + 0.5))
  end
  parent.BreedingCooldownRemaining=cd
  parent.LastBirthTimestamp=os.time()
 end
 -- [CoopBooth 2026-12-15] นับการผสมในฟาร์มตัวเองที่สำเร็จ (คลอดแล้ว) ใช้ปลดล็อกซุ้มยืมพ่อแม่พันธุ์ (5 ครั้ง)
 Breeding.AddHomeBreed(player)
 return true
end

-- [PlayerBirth 2026-12-19] ผู้เล่นกดคลอดเอง: ครรภ์ครบเวลา (Remaining==0) จะค้างสถานะ "Pregnant" ไว้จนกว่าจะเรียก Breeding.Deliver
function Breeding.ReadyRow(player,data)
 local pregnancies=Store.Pregnancies(player)
 local row=pregnancies and data and data.PregnancyId and pregnancies[data.PregnancyId]
 if row and row.Status=="Pregnant" and row.MotherId==data.Id and (row.Remaining or 0)<=0 then return row end
 return nil
end

function Breeding.IsReady(player,data)
 return Breeding.ReadyRow(player,data)~=nil
end

function Breeding.Deliver(player,motherId)
 if type(motherId)~="string" then return false,"Invalid" end
 local records=Store.List(player)
 local data=records and records[motherId]
 if not data or data.OwnerUserId~=player.UserId then return false,"BreedOwner" end
 if data.InStorage then return false,"BreedStorage" end
 local row=Breeding.ReadyRow(player,data)
 if not row then return false,"BirthNotReady" end
 -- ช่องของลูกถูกจองไว้ตั้งแต่ตอนผสม (Reserved) แต่ถ้าความจุฟาร์มลดลง/มีหมูเกิน ให้รอก่อน (ครรภ์ไม่หาย)
 local cap=player:GetAttribute("FarmCapacity") or Market.FarmCapacity
 local activeCount=0
 for _,record in records do
  if not record.InStorage then activeCount+=1 end
 end
 if activeCount+#row.Children>cap then return false,"FarmFull" end
 if not grant(player,row,records) then return false,"Unavailable" end
 return true,row.Id
end

function Breeding.AddHomeBreed(player)
 local econ=Store.Economy(player)
 if not econ then return end
 local coop=if type(econ.CoopBooth)=="table" then econ.CoopBooth else {}
 econ.CoopBooth=coop
 coop.HomeBreeds=(if type(coop.HomeBreeds)=="number" and coop.HomeBreeds>=0 then math.floor(coop.HomeBreeds) else 0)+1
 player:SetAttribute("HomeBreeds",coop.HomeBreeds)
end

-- [CoopBooth 2026-12-15] ลูกหมูจากซุ้ม: ระดับมาจาก BreedingLogic.RollFromScore(avgScore) (ยีน Host x0.8 คิดมาแล้ว)
-- สเตตัส/Potential ใช้ PigStats.InheritFromParents เหมือนผสมในฟาร์ม โดยใช้ snapshot ของหมู Host เป็นพ่อ/แม่อีกตัว
function Breeding.ResolveCoopOffspring(guestPig,hostPig,avgScore,potionLevel,hasLuckyPass)
 local father=if guestPig.Gender=="Male" then guestPig else hostPig
 local mother=if father==guestPig then hostPig else guestPig
 local level=if type(potionLevel)=="number" then math.clamp(math.floor(potionLevel),0,3) else 0
 local rolled=BreedingLogic.RollFromScore(avgScore,level,hasLuckyPass==true,AVAILABLE_TIERS)
 local tier=BreedingLogic.ToRegistryRarity(rolled)
 local pool=pickPoolForTier(tier)
 local entry=pool[random:NextInteger(1,#pool)]
 if not Registry.ById[entry] then entry="C001" end
 local gBreed,hBreed=Registry.ById[guestPig.BreedId],Registry.ById[hostPig.BreedId]
 local breedSource=if logicRank(tier)>math.max(logicRank(gBreed and gBreed.Rarity or "Common"),logicRank(hBreed and hBreed.Rarity or "Common")) then "TierMutation" else "Inherited"
 local function generation(v) return if finite(v) then math.max(0,math.floor(v)) else 0 end
 local offspringBreed=Registry.ById[entry]
 local nextGen=math.max(generation(father.Generation),generation(mother.Generation))+1
 local geneTier=if level>0 then level else nil
 local childStats,childPotential,genetics=PigStats.InheritFromParents(father,mother,offspringBreed.Rarity,geneTier,nextGen,random)
 genetics.BreedSource=breedSource
 genetics.CoopBreeding=true
 return {
  Id=Http:GenerateGUID(false),BreedId=entry,
  Gender=if offspringBreed.FixedGender then offspringBreed.FixedGender elseif random:NextNumber()<Config.MaleProbability then "Male" else "Female",
  Generation=nextGen,Stats=childStats,Potential=childPotential,Genetics=genetics,
  FatherId=father.Id,MotherId=mother.Id,FatherBreedId=father.BreedId,MotherBreedId=mother.BreedId,
  FatherName=father.Name,MotherName=mother.Name,Rarity=tier,
 }
end

-- สร้าง record ลูกหมู (ยังไม่ Insert) ให้เหมือน grant() ทุกอย่าง ยกเว้น AcquisitionMethod="CoopBreeding" และไม่มี BirthPregnancyId
function Breeding.CreateCoopChildRecord(player,child)
 local breed=Registry.ById[child.BreedId]
 if not breed or not breed.IsProductionEnabled then return nil end
 local data=Store.Create(player.UserId,breed.Species,breed.DisplayName,child.Id)
 data.Gender,data.Generation,data.AcquisitionMethod=child.Gender,child.Generation,"CoopBreeding"
 data.ParentAId,data.ParentBId=child.FatherId,child.MotherId
 data.FatherBreedId,data.MotherBreedId=child.FatherBreedId,child.MotherBreedId
 data.FatherName,data.MotherName=child.FatherName,child.MotherName
 if type(child.Potential)=="number" then
  data.Potential=math.clamp(math.floor(child.Potential+0.5),1,5)
 end
 if type(child.Stats)=="table" then
  data.Stats=PigStats.Normalize(child.Stats,breed.Rarity,data.Potential)
 end
 if type(child.Genetics)=="table" then
  data.Genetics=table.clone(child.Genetics)
 end
 data.State=PigStats.ComputeState(data)
 return data
end

-- One synchronous ownership commit precedes world spawning. Failed world spawns retry existing IDs.
function Breeding.Step(player,elapsed,spawnChild,notify)
 local pregnancies,records=Store.Pregnancies(player),Store.List(player)
 if not pregnancies or not records or not finite(elapsed) or elapsed<0 then return end
 for _,data in records do
  if not data.InStorage and (data.BreedingCooldownRemaining or 0)>0 then
   data.BreedingCooldownRemaining=math.max(0,data.BreedingCooldownRemaining-elapsed)
  end
 end
 for id,row in pregnancies do
  if row.Status=="Pregnant" then
   local mother=records[row.MotherId]
   if mother and mother.InStorage then
    continue
   end
   row.Remaining=math.max(0,row.Remaining-elapsed)
   -- [PlayerBirth 2026-12-19] ไม่คลอดอัตโนมัติแล้ว: Remaining==0 = พร้อมคลอด รอผู้เล่นกดที่แม่หมู (Breeding.Deliver)
  end
  if row.Status=="PendingSpawn" and (not row.RetryAt or row.RetryAt<=os.clock()) then
   local done=true
   for _,child in row.Children do
    local data=records[child.Id]
    local ok,model=pcall(spawnChild,child.Id)
    if not ok or not model or not data then done=false end
   end
   if done then
    pregnancies[id]=nil
    for _,child in row.Children do notify(player,child) end
   else
    row.RetryAt=os.clock()+Config.SpawnRetry
   end
  end
 end
end

return Breeding