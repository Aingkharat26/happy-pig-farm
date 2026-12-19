--!strict
local HttpService = game:GetService("HttpService")
local Shared = game:GetService("ReplicatedStorage").Shared
local Config = require(Shared.Config.PigConfig)
local Species = require(Shared.Config.PigSpecies)
local BreedRegistry = require(Shared.Config.PigBreedRegistry)
local PigData = require(Shared.Types.PigData)
local Progression = require(script.Parent.Parent.Pigs.PigProgression)
local schema=4
local profileVersion=7
local EconomyConfig=require(Shared.Config.PigEconomyConfig)
local LaunchResetConfig=require(Shared.Config.LaunchResetConfig)
local EconomyItems=require(Shared.Config.ItemRegistry)
local MaterialRegistry=require(Shared.Config.MaterialRegistry)
local LegacyMaterialMap = require(game:GetService("ReplicatedStorage").Shared.Config.LegacyMaterialMap) -- [RemoveLegacyMats 2026-12-18]
local Growth = require(script.Parent.Parent.Pigs.PigGrowthService)
local PigStats = require(Shared.Modules.PigStats)
local GrowthConfig = require(Shared.Config.PigGrowthConfig)
local PigLocks = require(script.Parent.Parent.Pigs.PigLocks) -- [CoopBooth 2026-12-15]
type Data = PigData.Data

local Store = {}
Store.SchemaVersion = schema
Store.ProfileVersion = profileVersion

function Store.Create(ownerUserId: number, species: string, name: string, fixedId: string?): Data
    assert(Species[species] or BreedRegistry.BySpecies[species], "Unknown pig species")
    local growth=Growth.New(species,os.time())
    growth.Stage,growth.Progress,growth.IsMature="Baby",0,false
    local breedEntry = BreedRegistry.BySpecies[species]
    local rarity: PigData.Rarity = (breedEntry and breedEntry.Rarity :: PigData.Rarity) or "Common"
    local minStars = if rarity == "Legendary" or rarity == "Special" or rarity == "Secret" then 3 elseif rarity == "Epic" then 2 else 1
    local potential = PigStats.RollPotential(rarity, minStars)
    local gender: PigData.Gender = if breedEntry and breedEntry.FixedGender then breedEntry.FixedGender :: PigData.Gender elseif math.random(2) == 1 then "Female" else "Male"
    local appearance = PigStats.CreateAppearance(breedEntry and breedEntry.BreedId, species, gender)
    local stats = PigStats.Roll(rarity, potential)
    local data: Data = {
        BreedId=breedEntry and breedEntry.BreedId,
        DataVersion=schema, Hunger=74, Thirst=78, Happiness=90, Health=100, Generation=0,
        AcquisitionTimestamp=os.time(),
        Id = fixedId or HttpService:GenerateGUID(false),
        OwnerUserId = ownerUserId,
        Species = species,
        Rarity = rarity,
        Stage = growth.Stage,
        Name = name,
        Level = Config.DefaultLevel,
        Age = 0,
        Growth = 0,
        GrowthState = growth,
        Gender = gender,
        Appearance = appearance,
        Stats = stats,
        Potential = potential,
        RerollPity = 0,
        State = "Ready",
        Traits = {},
        Genetics = {},
        Cleanliness=100, IsDirty=false, LastBathTime=nil, IsBathing=false,
    }
    data.State = PigStats.ComputeState(data)
    -- [Feeding Queue 2026-12-08] หมูเกิดใหม่ทุกตัว (ซื้อ/ผสมพันธุ์/หมูเริ่มต้น) สุ่มน้ำหนักแรกเกิด 0.8-1.2 kg
    growth.BirthWeight = Progression.RollBirthWeight()
    Progression.Initialize(data,growth,growth,false)
    Progression.UpdateWeight(data)
    return data
end

local RunService=game:GetService("RunService")
local studio=RunService:IsStudio()
local activeStoreName = if LaunchResetConfig.ResetEnabled then LaunchResetConfig.LaunchStoreName else LaunchResetConfig.LegacyStoreName
local liveStore = game:GetService("DataStoreService"):GetDataStore(activeStoreName)
local legacyStore: DataStore? = if LaunchResetConfig.ResetEnabled then game:GetService("DataStoreService"):GetDataStore(LaunchResetConfig.LegacyStoreName) else nil
local backend: DataStore? = if studio then nil else liveStore
local memory={}
local sessions={}
local leaseSeconds=180
local autosaveSeconds=45

local function validProfile(value): boolean
    return type(value) == "table" and type(value.Version) == "number"
        and value.Version >= 1 and value.Version <= profileVersion and type(value.Pigs) == "table"
end

local function seedStudioProfile(key)
    -- Studio runs its own session and saves in memory. A read-only snapshot
    -- lets the developer test existing pigs while a live server owns the lock.
    if not studio or memory[key] ~= nil then return end
    local ok, snapshot = pcall(function()
        return liveStore:GetAsync(key)
    end)
    if not ok or (snapshot ~= nil and not validProfile(snapshot)) then
        warn("[PigDataStore] Studio could not use the stored snapshot; using a temporary inventory.")
        return
    end
    if snapshot then
        local lock = snapshot.Lock
        if type(lock) == "table" and type(lock.Expires) == "number" and lock.Expires > os.time() then
            print("[PigDataStore] Studio copied an inventory with an active live lock into its temporary session.")
        end
        memory[key] = table.clone(snapshot)
        memory[key].Lock = nil
    end
end

local function update(key, transform)
    for attempt=1,3 do
        local ok,result=pcall(function()
            if backend then return backend:UpdateAsync(key,transform) end
            local nextValue=transform(memory[key])
            if nextValue then memory[key]=nextValue end
            return nextValue
        end)
        if ok then return true,result end
        task.wait(attempt)
    end
    return false,nil
end

local function copy(value)
    if type(value)~="table" then return value end
    local result={}
    for key,entry in value do result[key]=copy(entry) end
    return result
end

local function migrate(raw, userId)
    local records={}
    for id,entry in raw or {} do
        if type(id)=="string" and type(entry)=="table" and entry.Id==id and entry.OwnerUserId==userId then
            local record=copy(entry)
            local resolvedId=if type(record.BreedId)=="string" then BreedRegistry.ResolveId(record.BreedId) else nil
            local breed=if resolvedId then BreedRegistry.ById[resolvedId] else BreedRegistry.BySpecies[record.Species]
            if breed and (record.DataVersion==nil or (type(record.DataVersion)=="number" and record.DataVersion<=schema)) then
                local prevVersion = record.DataVersion
                local legacy = prevVersion ~= schema
                record.BreedId,record.Species,record.DataVersion=breed.BreedId,breed.Species,schema
                record.Rarity=(breed.Rarity :: PigData.Rarity) or "Common"
                local rawPot=record.Potential
                if type(rawPot)=="number" and rawPot==rawPot and rawPot>=1 and rawPot<=5 then
                    record.Potential=math.clamp(math.floor(rawPot+0.5),1,5)
                else
                    local minStars=if record.Rarity=="Legendary" or record.Rarity=="Special" or record.Rarity=="Secret" then 3 elseif record.Rarity=="Epic" then 2 else 1
                    record.Potential=PigStats.RollPotential(record.Rarity,minStars)
                end
                local prevStats = record.Stats
                local isUniformV3 = type(prevVersion) == "number" and prevVersion < 4 and type(prevStats) == "table" and (
                    (prevStats.STR == 16 and prevStats.VIT == 18 and prevStats.LUK == 4 and prevStats.AGI == 14)
                    or (prevStats.STR == 10 and prevStats.VIT == 12 and prevStats.LUK == 1 and prevStats.AGI == 8)
                    or (prevStats.STR == 19 and prevStats.VIT == 21 and prevStats.LUK == 5 and prevStats.AGI == 17)
                )
                if isUniformV3 then
                    record.Stats = PigStats.Roll(record.Rarity, record.Potential)
                else
                    record.Stats = PigStats.Normalize(prevStats, record.Rarity, record.Potential)
                end
                record.Gender=if breed.FixedGender then breed.FixedGender elseif record.Gender=="Female" then "Female" else "Male"
                record.Appearance=PigStats.CreateAppearance(breed.BreedId,breed.Species,record.Gender,record.Appearance)
                local saved=record.GrowthState
                local growth=Growth.New(breed.Species,if type(saved)=="table" then saved.BirthTimestamp else nil)
                if type(saved)=="table" and (saved.Stage=="Baby" or saved.Stage=="Juvenile" or saved.Stage=="Adult") then
                    growth.Stage=saved.Stage
                    growth.IsMature=saved.Stage=="Adult"
                    if type(saved.Progress)=="number" then growth.Progress=math.clamp(saved.Progress,0,1) end
                end
                record.GrowthState=growth
                record.Stage=growth.Stage
                record.Cleanliness=if type(record.Cleanliness)=="number" then record.Cleanliness else 100
                record.Level=if type(record.Level)=="number" then record.Level else Config.DefaultLevel
                record.Name=if type(record.Name)=="string" then record.Name else breed.DisplayName
                for _,need in {"Hunger","Thirst","Cleanliness","Happiness","Health"} do
                    local value=record[need]
                    record[need]=if type(value)=="number" and value==value then math.clamp(value,0,100) else 100
                end
                Progression.Initialize(record,growth,if type(saved)=="table" then saved else growth,legacy)
                Progression.UpdateWeight(record)
                record.IsBathing=false
                record.InStorage=if entry.InStorage==true then true else nil
                record.StoredAt=if record.InStorage and type(entry.StoredAt)=="number" then entry.StoredAt else nil
                record.RecoveryPotionUsed=if entry.RecoveryPotionUsed==true then true else nil
                record.IsSick=if entry.IsSick==true then true else nil
                record.IsPoisoned=if entry.IsPoisoned==true then true else nil
                record.GoldenStruck=if entry.GoldenStruck==true then true else nil
                record.ChainStrikeCount=if type(entry.ChainStrikeCount)=="number" and entry.ChainStrikeCount>0 then math.floor(entry.ChainStrikeCount) else nil
                record.FoxFireBlessed=if entry.FoxFireBlessed==true then true else nil
                record.FoxFireBonusPct=if record.FoxFireBlessed and type(entry.FoxFireBonusPct)=="number" then math.clamp(math.floor(entry.FoxFireBonusPct),35,55) elseif record.FoxFireBlessed then 45 else nil
                record.FoxFireProdBonus=if record.FoxFireBlessed and type(entry.FoxFireProdBonus)=="number" and entry.FoxFireProdBonus>0 then math.clamp(entry.FoxFireProdBonus,0,1) else nil
                record.Locked=if entry.Locked==true then true else nil -- [PigLock 2026-12-15] ผู้เล่นล็อกหมู (ขาย/แปรรูป/ลบไม่ได้) เซฟถาวร
                record.IsTutorialLocked=if entry.IsTutorialLocked==true then true else nil -- [BeginnerTutorial 2026-12-16]
                record.IsTutorialOffspring=if entry.IsTutorialOffspring==true then true else nil -- [BeginnerTutorial 2026-12-16]
                record.ExpeditionId=if type(entry.ExpeditionId)=="string" and entry.ExpeditionId~="" then entry.ExpeditionId else nil
                record.ExpRestUntil=if type(entry.ExpRestUntil)=="number" and entry.ExpRestUntil>os.time() then math.floor(entry.ExpRestUntil) else nil -- [Expeditions 2026-12-17] resting after a run
                record.RerollPity=if type(entry.RerollPity)=="number" and entry.RerollPity>=0 then math.clamp(math.floor(entry.RerollPity),0,Config.Reroll.PityThreshold) else 0
                record.State=if entry.State=="Expedition" and record.ExpeditionId then "Expedition" else PigStats.ComputeState(record)
                records[id]=record
            elseif breed then
                records[id]=record
            end
        end
    end
    return records
end

local function save(session, close)
    if session.Saving then return false end
    session.Saving=true
    local payload=copy(session.Pigs)
    local discoveries=copy(session.Discoveries)
    local albumMilestones=copy(session.AlbumMilestones or {})
    local playMetrics=copy(session.PlayMetrics or {})
    local economy=copy(session.Economy)
    local pregnancies=copy(session.Pregnancies)
    local expeditions=copy(session.Expeditions or {})
    local dailyQuests=copy(session.DailyQuests or {})
    for _,row in pregnancies do row.RetryAt=nil end
    for _,record in payload do
        if record.DataVersion==schema and BreedRegistry.ById[record.BreedId] then
            record.IsBathing=false
            if record.GrowthState and (record.GrowthState.Stage=="Baby" or record.GrowthState.Stage=="Juvenile" or record.GrowthState.Stage=="Adult") then
                record.Stage=record.GrowthState.Stage
            end
            record.State=PigStats.ComputeState(record)
        end
    end
    if type(economy)=="table" then
        local fl=tonumber(session.Player:GetAttribute("FarmLevel"))
        local facl=tonumber(session.Player:GetAttribute("FactoryLevel"))
        if fl and fl>=1 then economy.FarmLevel=math.floor(fl) end
        if facl and facl>=1 then economy.FactoryLevel=math.floor(facl) end
        -- [OfflineProgress 2026-12-15] เวลาเซิร์ฟเวอร์ตอนเซฟล่าสุด (autosave / ออกเกม / BindToClose) ใช้คำนวณเวลาออฟไลน์ตอนเข้าเกมครั้งถัดไป
        economy.LastOnlineAt=Store.Now()
    end
    local ok,result=update(session.Key,function(old)
        if type(old)~="table" or not old.Lock or old.Lock.Token~=session.Token then return nil end
        return {Version=profileVersion,Pregnancies=pregnancies,Expeditions=expeditions,DailyQuests=dailyQuests,Economy=economy,Pigs=payload,Discoveries=discoveries,AlbumMilestones=albumMilestones,PlayMetrics=playMetrics,StarterGranted=session.StarterGranted,
            Lock=if close then nil else {Token=session.Token,Expires=os.time()+leaseSeconds}}
    end)
    session.Saving=false
    if ok and result then session.Expires=os.time()+leaseSeconds end
    if ok and not result then session.Lost=true end
    return ok and result~=nil
end

-- [OfflineProgress 2026-12-15] ใส่เวลาที่ผู้เล่นออฟไลน์ให้หมู (ทำครั้งเดียวตอน Open ก่อน spawn หมู)
-- - โต: EffectiveGrowthSeconds += offline * Rate (อัตราเดียวกับออนไลน์ คิดจากค่าอิ่ม/น้ำ/สะอาด/ความสุขที่เซฟไว้) เปลี่ยนร่าง Baby->Juvenile->Adult ให้เองตอน spawn (Growth.RequestAutomatic)
-- - ตั้งท้อง: Remaining -= offline; ถ้าครบ 0 = พร้อมคลอด (ไม่คลอดอัตโนมัติ) ผู้เล่นต้องกดที่แม่หมูเอง [PlayerBirth 2026-12-19] (Breeding.Deliver)
-- - คูลดาวน์ผสมพันธุ์: ลดตามเวลาออฟไลน์
-- - หมูในโกดัง (InStorage) / ออกสำรวจ ไม่นับ เหมือนตอนออนไลน์
-- - ไม่ลดค่าหิว/กระหาย/ความสะอาด/สุขภาพตอนออฟไลน์ (หมูไม่ตาย/ไม่ป่วยเพราะผู้เล่นไม่อยู่)
local function applyOffline(session, lastOnlineAt)
    if type(lastOnlineAt)~="number" or lastOnlineAt~=lastOnlineAt then return nil end
    local raw=Store.Now()-lastOnlineAt -- Store.Now()==os.time() ในเซิร์ฟจริง (Studio เลื่อนเวลาทดสอบด้วย TestTimeOffset)
    local seconds=math.clamp(raw,0,GrowthConfig.OfflineMaxSeconds or 172800)
    if seconds<=0 then return nil end
    local grown,births,piglets=0,0,0
    for _,record in session.Pigs do
        local state=record.GrowthState
        if record.DataVersion==schema and type(state)=="table" and not record.InStorage and not record.ExpeditionId then
            local rate=Progression.Rate(record)
            local d=Progression.Durations(record)
            local was=state.EffectiveGrowthSeconds or 0
            if rate>0 and was<d.AdultSeconds then
                state.TargetAdultSeconds=d.AdultSeconds
                state.EffectiveGrowthSeconds=math.clamp(was+seconds*rate,0,d.AdultSeconds)
                state.Progress=state.EffectiveGrowthSeconds/d.AdultSeconds
                Progression.UpdateWeight(record)
                if Progression.Stage(state.EffectiveGrowthSeconds,record)~=Progression.Stage(was,record) then grown+=1 end
            end
            local cd=record.BreedingCooldownRemaining
            if type(cd)=="number" and cd>0 then record.BreedingCooldownRemaining=math.max(0,cd-seconds) end
        end
    end
    for _,row in session.Pregnancies do
        if type(row)=="table" and row.Status=="Pregnant" and type(row.Remaining)=="number" and row.Remaining>0 then
            local mother=session.Pigs[row.MotherId]
            if not (mother and mother.InStorage) then
                row.Remaining=math.max(0,row.Remaining-seconds)
                if row.Remaining==0 then
                    births+=1
                    piglets+=if type(row.Children)=="table" then #row.Children else 1
                end
            end
        end
    end
    return {Seconds=seconds,RawSeconds=raw,Capped=raw>seconds,Grown=grown,Births=births,Piglets=piglets}
end

function Store.Open(player: Player): boolean
    local userId=player.UserId
    if sessions[userId] then return false end
    local session={Player=player,Key="user:"..userId,Token=HttpService:GenerateGUID(false),Opening=true}
    sessions[userId]=session
    seedStudioProfile(session.Key)
    local refusal
    local ok,result=update(session.Key,function(old)
        refusal = nil
        if old ~= nil and not validProfile(old) then
            refusal = "profile schema is invalid or newer than this server"
            return nil
        end
        if old and old.Lock and old.Lock.Token~=session.Token and old.Lock.Expires>os.time() then
            refusal = "inventory is locked by another server"
            return nil
        end
        return {Version=profileVersion,Pregnancies=old and old.Pregnancies,Expeditions=old and old.Expeditions,DailyQuests=old and old.DailyQuests,Economy=old and old.Economy,Pigs=old and old.Pigs or {},Discoveries=old and old.Discoveries or {},AlbumMilestones=old and old.AlbumMilestones or {},PlayMetrics=old and old.PlayMetrics or {},StarterGranted=old and old.StarterGranted==true,
            Lock={Token=session.Token,Expires=os.time()+leaseSeconds}}
    end)
    if not ok or not result then
        sessions[userId] = nil
        warn("[PigDataStore] Inventory open failed: " .. (refusal or "DataStore request failed after retries"))
        return false
    end
    local economy=if type(result.Economy)=="table" then copy(result.Economy) else {}
    local coins=economy.Coins
    economy.Coins=if type(coins)=="number" and coins==coins and coins%1==0 and coins>=0 and coins<=EconomyConfig.MaxCoins
        then coins else if result.Economy==nil then EconomyConfig.StartingCoins else 0
    local validItems={}
    if type(economy.Items)=="table" then
        for itemId,qty in economy.Items do
            if type(itemId)=="string" and EconomyItems[itemId] and type(qty)=="number" and qty==qty and qty%1==0 and qty>0 then
                validItems[itemId]=math.min(qty,EconomyConfig.MaxStack)
            end
        end
    end
    economy.Items=validItems
    local validMaterials={}
    if type(economy.Materials)=="table" then
        -- [RemoveLegacyMats 2026-12-18] old M001-M006 are converted 1:1 (LegacyMaterialMap) and the old keys dropped
        local legacyMoved=0
        for matId,qty in economy.Materials do
            local mapped=if type(matId)=="string" then LegacyMaterialMap[matId] else nil
            local target=mapped or matId
            local spec=if type(target)=="string" then MaterialRegistry[target] else nil
            if spec and type(qty)=="number" and qty==qty and qty%1==0 and qty>0 then
                validMaterials[target]=math.min((validMaterials[target] or 0)+qty,spec.MaxStack or EconomyConfig.MaxStack)
                if mapped then legacyMoved+=qty end
            end
        end
        if legacyMoved>0 then
            print(("[PigDataStore] RemoveLegacyMats: user %d converted %d old materials"):format(userId,legacyMoved))
        end
    end
    economy.Materials=validMaterials
    economy.LegacyMatsMigrated=1
    economy.FarmLevel=if type(economy.FarmLevel)=="number" and economy.FarmLevel>=1 and economy.FarmLevel%1==0 then economy.FarmLevel else 1
    economy.FactoryLevel=if type(economy.FactoryLevel)=="number" and economy.FactoryLevel>=1 and economy.FactoryLevel%1==0 then economy.FactoryLevel else 1
    economy.LooseFeed=0
    economy.Sequence=if type(economy.Sequence)=="number" and economy.Sequence%1==0 and economy.Sequence>=0 and economy.Sequence<1e12 then economy.Sequence else 0
    economy.History=if type(economy.History)=="table" then economy.History else {}
    economy.Mailbox=if type(economy.Mailbox)=="table" then economy.Mailbox else {}
    for _, mail in pairs(economy.Mailbox) do
        if type(mail)=="table" and type(mail.Rewards)=="table" and type(mail.Rewards.PigBreedId)=="string" then
            mail.Rewards.PigBreedId = BreedRegistry.ResolveId(mail.Rewards.PigBreedId)
        end
    end
    economy.GiftedPasses=if type(economy.GiftedPasses)=="table" then economy.GiftedPasses else {}
    -- [CandyCanes 2026-12-13] Santa event currency, saved with Economy; old saves start at 0
    economy.CandyCanes=if type(economy.CandyCanes)=="number" and economy.CandyCanes==economy.CandyCanes and economy.CandyCanes%1==0 and economy.CandyCanes>=0 and economy.CandyCanes<=EconomyConfig.MaxCoins then economy.CandyCanes else 0
    -- [EconomyBalance 2026-12-13] persisted anti-farm data (old saves start empty)
    economy.RedeemedCodes=if type(economy.RedeemedCodes)=="table" then economy.RedeemedCodes else {}
    economy.Daily=if type(economy.Daily)=="table" and type(economy.Daily.Day)=="number" then economy.Daily else {}
    economy.SantaQuota=if type(economy.SantaQuota)=="table" then economy.SantaQuota else {}
    -- [NewSystems 2026-12-13] login streak / weekly leaderboard stats / NPC orders (old saves start empty)
    economy.LoginStreak=if type(economy.LoginStreak)=="table" then economy.LoginStreak else {}
    economy.Weekly=if type(economy.Weekly)=="table" and type(economy.Weekly.Week)=="number" then economy.Weekly else {}
    economy.WeeklyRewardWeek=if type(economy.WeeklyRewardWeek)=="number" then economy.WeeklyRewardWeek else nil
    economy.NPCOrders=if type(economy.NPCOrders)=="table" then economy.NPCOrders else {}
    -- [CandyCaneShop 2026-12-13] Farm Entrance Gate Skins unlocked via Candy Cane Exchange Shop
    economy.UnlockedGateSkins=if type(economy.UnlockedGateSkins)=="table" then economy.UnlockedGateSkins else {}
    economy.EquippedGateSkin=if type(economy.EquippedGateSkin)=="string" then economy.EquippedGateSkin else ""
    economy.RedeemedCandyShopItems=if type(economy.RedeemedCandyShopItems)=="table" then economy.RedeemedCandyShopItems else {}
    local maxStLv=#EconomyConfig.StorageUpgrades
    economy.StorageLevel=if type(economy.StorageLevel)=="number" and economy.StorageLevel%1==0 and economy.StorageLevel>=1 and economy.StorageLevel<=maxStLv then economy.StorageLevel else 1
    local okAC, AdminConfig = pcall(function() return require(game:GetService("ServerStorage").Modules.AdminConfig) end)
    local isBetaOpen = okAC and type(AdminConfig) == "table" and AdminConfig.IS_BETA_TEST == true
    economy.BetaTester = if (economy.BetaTester == true) or isBetaOpen then true else nil
    economy.CustomTag = if type(economy.CustomTag) == "string" then string.sub(economy.CustomTag, 1, 24) else ""
    economy.CustomTagStyle = if type(economy.CustomTagStyle) == "string" and economy.CustomTagStyle ~= "" then economy.CustomTagStyle else "Normal"
    economy.CustomTagColor = if type(economy.CustomTagColor) == "string" and economy.CustomTagColor:match("^#%x%x%x%x%x%x$") then economy.CustomTagColor else "#FFD24C"
    -- [BeginnerTutorial 2026-12-16]
    economy.TutorialStep = if type(economy.TutorialStep) == "number" then math.clamp(math.floor(economy.TutorialStep), 0, 6) else 0
    economy.TutorialCompleted = (economy.TutorialCompleted == true) or (economy.TutorialStep >= 6)
    if economy.TutorialCompleted then
        economy.TutorialStep = 6
    end
    economy.TutorialLockedItems = if type(economy.TutorialLockedItems) == "table" then economy.TutorialLockedItems else {}
    economy.TutorialParentIds = if type(economy.TutorialParentIds) == "table" then economy.TutorialParentIds else {}
    economy.TutorialOffspringId = if type(economy.TutorialOffspringId) == "string" and economy.TutorialOffspringId ~= "" then economy.TutorialOffspringId else nil
    player:SetAttribute("TutorialStep", economy.TutorialStep)
    player:SetAttribute("BenTutorialDone", economy.TutorialCompleted == true)
    session.Economy=economy
    session.Pregnancies=if type(result.Pregnancies)=="table" then copy(result.Pregnancies) else {}
    local validExpeditions={}
    if type(result.Expeditions)=="table" then
        for expId,exp in result.Expeditions do
            if type(expId)=="string" and type(exp)=="table" and type(exp.ZoneId)=="string"
                and type(exp.EndsAt)=="number" and type(exp.PigIds)=="table" then
                validExpeditions[expId]=copy(exp)
            end
        end
    end
    session.Expeditions=validExpeditions
    session.DailyQuests=if type(result.DailyQuests)=="table" then copy(result.DailyQuests) else {}
    session.AlbumMilestones=if type(result.AlbumMilestones)=="table" then copy(result.AlbumMilestones) else {}
    session.PlayMetrics=if type(result.PlayMetrics)=="table" then copy(result.PlayMetrics) else {}
    player:SetAttribute("Coins",economy.Coins)
    player:SetAttribute("CandyCanes",economy.CandyCanes)
    player:SetAttribute("FarmLevel",economy.FarmLevel)
    player:SetAttribute("FactoryLevel",economy.FactoryLevel)
    player:SetAttribute("IsBetaTester",economy.BetaTester==true)
    player:SetAttribute("CustomTag",economy.CustomTag)
    player:SetAttribute("CustomTagStyle",economy.CustomTagStyle)
    player:SetAttribute("CustomTagColor",economy.CustomTagColor)
    local stSpec=EconomyConfig.StorageUpgrades[economy.StorageLevel] or EconomyConfig.StorageUpgrades[1]
    player:SetAttribute("StorageCapacity",stSpec and stSpec.Capacity or 5)
    session.Pigs=migrate(result.Pigs,userId)
    for _,record in session.Pigs do
        if record.ExpeditionId and not session.Expeditions[record.ExpeditionId] then
            record.ExpeditionId=nil
            record.State=PigStats.ComputeState(record)
        end
    end
    for expId,exp in session.Expeditions do
        for _,pigId in exp.PigIds do
            local rec=session.Pigs[pigId]
            if rec then
                rec.ExpeditionId=expId
                rec.State="Expedition"
            end
        end
    end
    local cleanDiscoveries = {}
    if type(result.Discoveries)=="table" then
        for id, at in result.Discoveries do
            if type(id)=="string" then
                local rid = BreedRegistry.ResolveId(id)
                if BreedRegistry.ById[rid] then
                    local earlier = cleanDiscoveries[rid]
                    cleanDiscoveries[rid] = if type(earlier)=="number" and type(at)=="number" then math.min(earlier, at) else at
                end
            end
        end
    end
    session.Discoveries=cleanDiscoveries
    -- [OfflineProgress 2026-12-15] ใช้เวลาออฟไลน์ครั้งเดียวต่อการเปิด session; เซฟถัดไปจะเขียน LastOnlineAt=now ทับ (กันนับซ้ำ)
    local lastOnlineAt=economy.LastOnlineAt
    economy.LastOnlineAt=nil
    local okOffline,offline=pcall(applyOffline,session,lastOnlineAt)
    if not okOffline then warn("[PigDataStore] offline progress failed: "..tostring(offline)) offline=nil end
    session.OfflineSummary=offline
    player:SetAttribute("OfflineSeconds",if offline then offline.Seconds else 0)
    for _,record in session.Pigs do
        local id,at=record.BreedId,record.AcquisitionTimestamp
        if type(id)=="string" and BreedRegistry.ById[id] and type(at)=="number" then
            local earlier=session.Discoveries[id]
            session.Discoveries[id]=if type(earlier)=="number" then math.min(earlier,at) else at
        end
    end
    session.StarterGranted=result.StarterGranted
    session.Expires=result.Lock.Expires
    session.Opening=false
    if player.Parent~=game:GetService("Players") then Store.Close(player) return false end
    return true
end

local function ready(player)
    local session=sessions[player.UserId]
    if session and session.Player==player and not session.Opening and not session.Closing
        and not session.Lost and (studio or session.Expires>os.time()) then return session end
    return nil
end

function Store.Pregnancies(player)
    local session=ready(player)
    return session and session.Pregnancies
end

function Store.Expeditions(player)
    local session=ready(player)
    return session and session.Expeditions
end

function Store.DailyQuests(player)
    local session=ready(player)
    return session and session.DailyQuests
end

function Store.Economy(player)
    local session=ready(player)
    return session and session.Economy
end

-- [NewSystems 2026-12-13] day = 00:00 Thailand time (UTC+7), week starts Monday 00:00 Thailand time.
-- Store.TestTimeOffset shifts the clock in Studio only (for testing day/week changes).
Store.TestTimeOffset = 0
function Store.Now(): number
    return os.time() + (if studio then (tonumber(Store.TestTimeOffset) or 0) else 0)
end
function Store.DayKey(t: number?): number
    return math.floor(((t or Store.Now()) + 25200) / 86400)
end
function Store.WeekKey(t: number?): number
    return math.floor((Store.DayKey(t) + 3) / 7)
end

-- [NewSystems 2026-12-13] weekly counters for the weekly leaderboards (reset every Monday, Thailand time)
function Store.Weekly(player)
    local session=ready(player)
    local economy=session and session.Economy
    if not economy then return nil end
    local wk=Store.WeekKey()
    local w=economy.Weekly
    if type(w)~="table" or w.Week~=wk then
        w={Week=wk,FactoryCoins=0,FactoryPigs=0,Likes=0}
        economy.Weekly=w
    end
    w.FactoryCoins=tonumber(w.FactoryCoins) or 0
    w.FactoryPigs=tonumber(w.FactoryPigs) or 0
    w.Likes=tonumber(w.Likes) or 0
    return w
end

-- [EconomyBalance 2026-12-13] per-day counters saved with Economy (Adventure runs, Social coins, playtime claims)
-- [NewSystems 2026-12-13] day now uses Thailand midnight (Store.DayKey)
function Store.Daily(player)
    local session=ready(player)
    local economy=session and session.Economy
    if not economy then return nil end
    local day=Store.DayKey()
    local d=economy.Daily
    if type(d)~="table" or d.Day~=day then
        d={Day=day,AdventureRuns=0,SocialCoins=0,Playtime={}}
        economy.Daily=d
    end
    d.AdventureRuns=tonumber(d.AdventureRuns) or 0
    d.SocialCoins=tonumber(d.SocialCoins) or 0
    if type(d.Playtime)~="table" then d.Playtime={} end
    return d
end

function Store.Get(player, id)
    local session=ready(player)
    return session and session.Pigs[id]
end

function Store.List(player)
    local session=ready(player)
    return session and session.Pigs
end

function Store.Insert(player, record)
    local session=ready(player)
    if not session or record.OwnerUserId~=player.UserId or session.Pigs[record.Id] then return false end
    session.Pigs[record.Id]=record
    local id=record.BreedId
    if id and not session.Discoveries[id] then session.Discoveries[id]=record.AcquisitionTimestamp end
    if record.AcquisitionMethod=="Starter" then session.StarterGranted=true end
    return true
end

function Store.Remove(player, id)
    local session=ready(player)
    if not session or not session.Pigs[id] or session.Pigs[id].PregnancyId or session.Pigs[id].ExpeditionId then return false end
    -- [CoopBooth 2026-12-15] หมูที่ตั้งในซุ้มยืมพ่อแม่พันธุ์ (หรือล็อกอื่น) ลบ/ขาย/แปรรูปไม่ได้
    if PigLocks.IsLocked(id) then return false end
    if session.Pigs[id].Locked==true then return false end -- [PigLock 2026-12-15] หมูที่ผู้เล่นล็อกไว้ ลบ/ขาย/แปรรูป/ส่งออเดอร์ไม่ได้
    if session.Pigs[id].IsTutorialLocked==true then return false end -- [BeginnerTutorial 2026-12-16]
    local birth=session.Pigs[id].BirthPregnancyId
    if birth and session.Pregnancies[birth] then return false end
    session.Pigs[id]=nil
    return true
end

-- [PigLock 2026-12-15] ล็อก/ปลดล็อกหมูของผู้เล่นเอง (ค่า Locked อยู่ในเรคคอร์ดหมู เซฟไปกับ Pigs)
-- คืน true,locked หรือ false,reason
function Store.SetLocked(player, id, locked: boolean)
    local session=ready(player)
    if not session then return false,"Unavailable" end
    local record=if type(id)=="string" then session.Pigs[id] else nil
    if not record or record.OwnerUserId~=player.UserId then return false,"Denied" end
    record.Locked=if locked==true then true else nil
    return true,record.Locked==true
end

function Store.IsLocked(player, id): boolean
    local session=ready(player)
    local record=session and session.Pigs[id]
    return record~=nil and record.Locked==true
end

function Store.Discoveries(player)
    local session=ready(player)
    return if session then table.clone(session.Discoveries) else {}
end

function Store.RecordDiscovery(player, breedId: string)
    local session=ready(player)
    if session and type(breedId)=="string" and not session.Discoveries[breedId] then
        session.Discoveries[breedId]=os.time()
    end
end

function Store.AlbumMilestones(player)
    local session=ready(player)
    return if session then table.clone(session.AlbumMilestones or {}) else {}
end

function Store.ClaimAlbumMilestone(player, countKey: string): boolean
    local session=ready(player)
    if not session then return false end
    session.AlbumMilestones=session.AlbumMilestones or {}
    if session.AlbumMilestones[countKey] then return false end
    session.AlbumMilestones[countKey]=true
    return true
end

function Store.PlayMetrics(player)
    local session=ready(player)
    return if session then session.PlayMetrics else nil
end

function Store.RecordMetric(player, key: string, delta: number?, subKey: string?)
    local session=ready(player)
    if not session then return end
    session.PlayMetrics=session.PlayMetrics or {}
    local pm=session.PlayMetrics
    local amt=if type(delta)=="number" and delta==delta then delta else 1
    if subKey and subKey~="" then
        if type(pm[key])~="table" then pm[key]={} end
        pm[key][subKey]=(tonumber(pm[key][subKey]) or 0)+amt
    else
        pm[key]=(tonumber(pm[key]) or 0)+amt
    end
end

function Store.StarterGranted(player)
    local session=ready(player)
    return session and (session.StarterGranted or next(session.Pigs)~=nil)
end

function Store.GetTutorialStep(player): number
    local session=ready(player)
    local e=session and session.Economy
    return if e and type(e.TutorialStep)=="number" then e.TutorialStep else 0
end

function Store.SetTutorialStep(player, step: number)
    local session=ready(player)
    local e=session and session.Economy
    if not e then return end
    local s=math.clamp(math.floor(step), 0, 6)
    e.TutorialStep=s
    if s >= 6 then
        e.TutorialCompleted=true
        player:SetAttribute("BenTutorialDone", true)
    end
    player:SetAttribute("TutorialStep", s)
end

function Store.SavePlayer(player): boolean
    local session=ready(player)
    if not session or session.Opening or session.Closing or session.Lost then return false end
    local expires=os.clock()+5
    while session.Saving and os.clock()<expires do task.wait(0.05) end
    return save(session, false)
end

function Store.ClearAllTutorialLocks(player)
    local session=ready(player)
    if not session then return end
    if type(session.Economy)=="table" then
        session.Economy.TutorialLockedItems={}
    end
    for _, record in session.Pigs do
        record.IsTutorialLocked=nil
        record.IsTutorialOffspring=nil
    end
end

-- [OfflineProgress 2026-12-15] สรุปผลออฟไลน์ (คืนค่าได้ครั้งเดียว): nil = session ยังไม่พร้อม, false = ไม่มีอะไรแจ้ง
function Store.TakeOfflineSummary(player)
    local session=ready(player)
    if not session then return nil end
    local summary=session.OfflineSummary
    session.OfflineSummary=nil
    if type(summary)~="table" or summary.Seconds<(GrowthConfig.OfflineMinNotifySeconds or 60) then return false end
    return summary
end

function Store.Close(player)
    local session=sessions[player.UserId]
    if not session or session.Player~=player or session.Opening or session.Closing then return end
    session.Closing=true
    while session.Saving do task.wait() end
    local saved=false
    for _=1,3 do
        if session.Lost then break end
        saved=save(session,true)
        if saved then break end
    end
    if not saved then warn("[PigData] Inventory close failed for user "..player.UserId) end
    sessions[player.UserId]=nil
end

-- [AdminReboot 2026-12-13] save every open session right now (lock kept); used by Admin Console REBOOT SERVER
-- returns savedCount, totalCount (waits up to 20 s)
function Store.SaveAll(): (number, number)
    local savedCount, total, pending = 0, 0, 0
    for _,session in sessions do
        if not session.Opening and not session.Closing and not session.Lost then
            total += 1
            pending += 1
            task.spawn(function()
                local expires=os.clock()+10
                while session.Saving and os.clock()<expires do task.wait() end
                if save(session,false) then savedCount += 1 end
                pending -= 1
            end)
        end
    end
    local expires=os.clock()+20
    while pending>0 and os.clock()<expires do task.wait(.1) end
    return savedCount, total
end

function Store.Start()
    if not studio then
        task.spawn(function()
            while task.wait(5) do
                for _,session in sessions do
                    if not session.Opening and not session.Closing and (session.Lost or os.time()>=session.Expires-10) then
                        session.Player:Kick("Pig inventory session expired. Please rejoin.")
                    end
                end
            end
        end)
    end
    task.spawn(function()
        while task.wait(autosaveSeconds) do
            for _,session in sessions do
                if not session.Opening and not session.Closing and not session.Saving then
                    task.spawn(function()
                        if not save(session,false) and (session.Lost or os.time()>=session.Expires) then
                            session.Player:Kick("Pig inventory session expired. Please rejoin.")
                        end
                    end)
                end
            end
        end
    end)
    -- [OfflineProgress 2026-12-15] client ขอสรุปผลออฟไลน์ครั้งเดียวหลังเข้าเกม (OfflineProgressToast)
    task.spawn(function()
        local rs=game:GetService("ReplicatedStorage")
        local remotes=rs:WaitForChild("Remotes",30) or rs
        local fn=remotes:FindFirstChild("OfflineProgressSummary")
        if not fn then
            fn=Instance.new("RemoteFunction")
            fn.Name="OfflineProgressSummary"
            fn.Parent=remotes
        end
        (fn :: RemoteFunction).OnServerInvoke=function(player)
            return Store.TakeOfflineSummary(player)
        end
    end)
    game:BindToClose(function()
        for _,session in sessions do task.spawn(Store.Close,session.Player) end
        local expires=os.clock()+25
        while next(sessions) and os.clock()<expires do task.wait(.1) end
    end)
end

function Store.Inspect(data: Data): PigData.Inspection
    return {
        Id = data.Id,
        Name = data.Name,
        Species = data.Species,
        Rarity = data.Rarity,
        Stage = data.Stage or (data.GrowthState and data.GrowthState.Stage) or "Baby",
        BreedId=data.BreedId, Gender=data.Gender,
        Level = data.Level,
        Potential = data.Potential,
        RerollPity = data.RerollPity or 0,
        State = data.State or PigStats.ComputeState(data),
        Appearance = copy(data.Appearance),
        Stats = table.clone(data.Stats),
    }
end

function Store.ConsumeLegacyCompensation(player: Player)
    if not LaunchResetConfig.ResetEnabled then
        return nil
    end
    local session = ready(player)
    if not session then
        return nil
    end
    if session.Economy[LaunchResetConfig.ClaimFlag] == true then
        return nil
    end
    if type(session.Economy.History) == "table" and session.Economy.History[LaunchResetConfig.ClaimFlag] == true then
        session.Economy[LaunchResetConfig.ClaimFlag] = true
        return nil
    end
    if type(session.Economy.Mailbox) == "table" then
        for _, m in ipairs(session.Economy.Mailbox) do
            if type(m) == "table" and (m.TitleEN == "Official Launch Gift (Beta Thank You!)" or m.TitleEN == "Restored Robux Items from Beta") then
                session.Economy[LaunchResetConfig.ClaimFlag] = true
                return nil
            end
        end
    end

    local old: any = nil
    if legacyStore then
        local ok, res = pcall(function()
            return (legacyStore :: DataStore):GetAsync(session.Key)
        end)
        if not ok then
            warn("[PigDataStore] Failed to read legacy store for compensation:", res)
            return nil
        end
        old = res
    end

    session.Economy[LaunchResetConfig.ClaimFlag] = true
    if type(old) ~= "table" then
        return { HadLegacy = false, GiftedPasses = {}, LimitedPigs = {}, RobuxItems = {} }
    end

    local giftedPasses: { [string]: boolean } = {}
    if LaunchResetConfig.PreserveGiftedPasses and type(old.Economy) == "table" and type(old.Economy.GiftedPasses) == "table" then
        for passId, owned in pairs(old.Economy.GiftedPasses) do
            if type(passId) == "string" and owned == true then
                giftedPasses[passId] = true
            end
        end
    end

    local limitedPigs: { [string]: number } = {}
    if LaunchResetConfig.PreserveLimitedPigs and type(old.Pigs) == "table" then
        for _, rec in pairs(old.Pigs) do
            if type(rec) == "table" then
                local bId = rec.BreedId
                local b = if type(bId) == "string" then BreedRegistry.ById[BreedRegistry.ResolveId(bId)] else BreedRegistry.BySpecies[rec.Species]
                if b and b.IsLimited == true then
                    limitedPigs[b.BreedId] = (limitedPigs[b.BreedId] or 0) + 1
                end
            end
        end
    end

    local robuxItems: { [string]: number } = {}
    if LaunchResetConfig.RestoreRobuxItems and type(old.Economy) == "table" and type(old.Economy.Items) == "table" then
        for itemId, qty in pairs(old.Economy.Items) do
            local spec = if type(itemId) == "string" then EconomyItems[itemId] else nil
            if spec and type(spec.RobuxPrice) == "number" and spec.RobuxPrice > 0 and type(qty) == "number" and qty > 0 then
                robuxItems[itemId] = math.floor(qty)
            end
        end
    end

    return {
        HadLegacy = true,
        GiftedPasses = giftedPasses,
        LimitedPigs = limitedPigs,
        RobuxItems = robuxItems,
    }
end

return Store
