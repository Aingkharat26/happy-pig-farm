--!strict
local rows = {
    {"C001", "PinkPig", "Pink Pig", "หมูชมพู", "Common", 1, 20, "Starter / Shop"},
    {"U001", "SpottedMochaPig", "Spotted Mocha Pig", "หมูมอคค่าลายด่าง", "Uncommon", 2, 28, "Breeding"},
    {"C002", "CreamyVanillaPig", "Creamy Vanilla Pig", "หมูครีมวนิลา", "Common", 1, 22, "Shop / Breeding"},
    {"C003", "PeachApricotPig", "Peach Apricot Pig", "หมูพีชแอปริคอต", "Common", 1, 22, "Shop / Breeding"},
    {"C004", "CharcoalBerkshirePig", "Charcoal Berkshire Pig", "หมูดำเบิร์กเชียร์", "Common", 1, 24, "Shop / Breeding"},
    {"C005", "DustyLavenderPig", "Dusty Lavender Pig", "หมูลาเวนเดอร์", "Common", 1, 24, "Shop / Breeding"},
    {"U002", "OreoSaddlePig", "Oreo Saddle Pig", "หมูโอรีโอ้คาดเอว", "Uncommon", 2, 30, "Breeding"},
    {"U003", "StrawberryMilkPig", "Strawberry Milk Pig", "หมูสตรอว์เบอร์รี่มิลค์", "Uncommon", 2, 30, "Breeding"},
    {"U004", "CalicoTriColorPig", "Calico Tri-Color Pig", "หมูสามสีคาลิโก้", "Uncommon", 2, 32, "Breeding"},
    {"U005", "MintChocoChipPig", "Mint Choco Chip Pig", "หมูมิ้นต์ช็อกโกแลต", "Uncommon", 2, 32, "Breeding"},
    {"R001", "MatchaSproutPig", "Matcha Sprout Pig", "หมูมัทฉะใบอ่อน", "Rare", 3, 42, "Breeding"},
    {"R002", "HoneybeePig", "Honeybee Pig", "หมูผึ้งน้อย", "Rare", 3, 44, "Breeding"},
    {"R003", "SailorBerryPig", "Sailor Berry Pig", "หมูกะลาสี", "Rare", 3, 45, "Breeding"},
    {"R004", "SakuraBlossomPig", "Sakura Blossom Pig", "หมูซากุระ", "Rare", 3, 46, "Breeding"},
    {"E001", "RoyalCrownPig", "Royal Crown Pig", "หมูมงกุฎราชา", "Epic", 4, 60, "Breeding"},
    {"E002", "StarlightAstroPig", "Starlight Astro Pig", "หมูดวงดาวจักรวาล", "Epic", 4, 62, "Breeding"},
    {"E003", "CrystalAmethystPig", "Crystal Amethyst Pig", "หมูคริสตัลอเมทิสต์", "Epic", 4, 64, "Breeding"},
    {"E004", "NinjaShadowPig", "Ninja Shadow Pig", "หมูนินจาเงา", "Epic", 4, 65, "Breeding"},
    {"L001", "GoldenSunPig", "Golden Sun Pig", "หมูสุริยันทองคำ", "Legendary", 5, 75, "Breeding"},
    {"L002", "CelestialAngelPig", "Celestial Angel Pig", "หมูนางฟ้าสวรรค์", "Legendary", 5, 78, "Breeding"},
    {"SP001", "CelestialStarPrincessPig", "Celestial Star Princess Pig", "หมูเจ้าหญิงดาวกาแล็กซี่", "Special", 5, 80, "Breeding"}, -- [SP001 2026-12-09] built in Blender as C007
    {"L003", "MagmaDragonPig", "Magma Dragon Pig", "หมูมังกรแมกมา", "Legendary", 5, 80, "Breeding"},
    {"LM001", "AeroMechaPig", "AeroPig Mk-II", "หมูหุ่นรบเจ็ต", "Limited", 6, 100, "Event / Activities"},
    {"L004", "RainbowNebulaPig", "Rainbow Nebula Pig", "หมูเนบิวลาสายรุ้ง", "Legendary", 5, 85, "Shop / Breeding"},
    {"LM002", "SleighPig", "Christmas Magic Sleigh Pig", "หมูรถเลื่อนเวทมนตร์คริสต์มาส", "Limited", 6, 100, "Event / Activities"},
    {"C006", "BlueMistPig", "Blue Mist Pig", "หมูหมอกสีฟ้า", "Common", 1, 24, "Shop / Breeding"},
    {"C007", "HoneyCreamPig", "Honey Cream Pig", "หมูครีมน้ำผึ้ง", "Common", 1, 24, "Shop / Breeding"},
    {"C008", "CocoaSpotPig", "Cocoa Spot Pig", "หมูโกโก้ลายจุด", "Common", 1, 24, "Shop / Breeding"},
    {"C009", "ApricotStripePig", "Apricot Stripe Pig", "หมูแอปริคอตลายทาง", "Common", 1, 24, "Shop / Breeding"},
    {"U006", "CloverMeadowPig", "Clover Meadow Pig", "หมูทุ่งโคลเวอร์", "Uncommon", 2, 32, "Breeding"},
    {"U007", "ButtercupPig", "Buttercup Pig", "หมูเนยสด", "Uncommon", 2, 32, "Breeding"},
    {"U008", "PebbleGrayPig", "Pebble Gray Pig", "หมูหินกรวด", "Uncommon", 2, 34, "Breeding"},
    {"U009", "CinnamonToastPig", "Cinnamon Toast Pig", "หมูขนมปังอบเชย", "Uncommon", 2, 34, "Breeding"},
    {"R005", "PumpkinHarvestPig", "Pumpkin Harvest Pig", "หมูฟักทองเก็บเกี่ยว", "Rare", 3, 42, "Breeding"},
    {"R006", "SunflowerFieldPig", "Sunflower Field Pig", "หมูทุ่งทานตะวัน", "Rare", 3, 44, "Breeding"},
    {"R007", "AcornSquirrelPig", "Acorn Squirrel Pig", "หมูลูกโอ๊ค", "Rare", 3, 45, "Breeding"},
    {"R008", "BlueberryMuffinPig", "Blueberry Muffin Pig", "หมูมัฟฟินบลูเบอร์รี", "Rare", 3, 46, "Breeding"},
    {"LM003", "MechaTigerV2", "Mecha White Tiger Pig V2", "หมูหุ่นรบเสือขาว V2", "Limited", 6, 100, "Event / Activities"},
    {"E005", "BakerBriochePig", "Baker Brioche Pig", "หมูเชฟขนมปัง", "Epic", 4, 60, "Breeding"},
    {"E006", "GardenerBotanistPig", "Gardener Botanist Pig", "หมูนักจัดสวน", "Epic", 4, 62, "Breeding"},
    {"E007", "PostmanParcelPig", "Postman Parcel Pig", "หมูบุรุษไปรษณีย์", "Epic", 4, 64, "Breeding"},
    {"E008", "MinerLanternPig", "Miner Lantern Pig", "หมูนักขุดเหมือง", "Epic", 4, 65, "Breeding"},
    {"SP002", "UnicornPig", "Unicorn Pig", "หมูยูนิคอน", "Special", 5, 85, "Breeding"},
    {"SP003", "FrostQueenPig", "Frost Queen Pig", "หมูราชินีน้ำแข็ง", "Special", 5, 85, "Breeding"},
    {"SC001", "AstralThunderPig", "Astral Thunder Pig", "หมูมังกรอัสนีทอง", "Secret", 6, 95, "Breeding"},
    {"SC002", "NineTailFoxPig", "Nine-Tail Fox Pig", "หมูจิ้งจอกเก้าหาง", "Secret", 6, 98, "Breeding"},
}

local config = require(script.Parent.PigGrowthConfig)
local growth = table.freeze({Baby=config.Looks.Baby.Scale, Juvenile=config.Looks.Juvenile.Scale, Adult=1})
local starterMethods = table.freeze({"Starter"})
local groupLikeMethods = table.freeze({"GroupLikeReward"})
local noMethods = table.freeze({})
local sexSymbols = table.freeze({Male="M",Female="F"})
local effects = table.freeze({})
local motions = table.freeze({
    LM001="AeroJetTransform",
    LM002="SleighTransform",
    LM003="MechaTigerTransform",
})
local modelRefs = table.freeze({
    C001="PinkPigMaster",
    U001="U001",
    C002="C002",
    C003="C003",
    C004="C004",
    C005="C005",
    U002="U002",
    U003="U003",
    U004="U004",
    U005="U005",
    R001="R001",
    R002="R002",
    R003="R003",
    R004="R004",
    E001="E001",
    E002="E002",
    E003="E003",
    E004="E004",
    L001="L001",
    L002="L002",
    SP001="SP001",
    L003="L003",
    LM001="LM001",
    L004="L004",
    LM002="LM002",
    C006="C006",
    C007="C007",
    C008="C008",
    C009="C009",
    U006="U006",
    U007="U007",
    U008="U008",
    U009="U009",
    R005="R005",
    R006="R006",
    R007="R007",
    R008="R008",
    LM003="LM003",
    E005="E005",
    E006="E006",
    E007="E007",
    E008="E008",
    SP002="SP002",
    SP003="SP003",
    SC001="SC001",
    SC002="SC002",
})
local bodyScales = table.freeze({
    SP001=1.5,   -- adult SP001 (3.06 studs tall at 1x) = 1.5x an adult Pink Pig; aura rings ~8.4 studs wide
    SP003=1.35,
    SP002=1.35,  -- adult SP002 Unicorn Pig (3.22 studs tall at 1x) = ~4.34 studs tall Special royal presence
    SC001=1.45,  -- adult SC001 Astral Thunder Pig (3.25 studs tall at 1x) = ~4.71 studs tall Secret presence
    SC002=1.32,  -- adult SC002 Nine-Tail Fox Pig (4.07 studs tall at 1x) = ~5.37 studs tall Secret presence
    LM001=2.0,
    LM002=2.8,   -- adult LM002 (2.2 studs at 1x) = 2x the height of an adult Pink Pig (3.05 studs)
    LM003=1.65,  -- adult LM003 (3.13 studs at 1x) = ~5.2 studs Pig / ~8.6 studs tall, ~12 studs long Tiger
})
local animProfiles = table.freeze({
    C001="StandardPigLegacy",
    U001="StandardPigLegacy",
    C002="StandardPigLegacy",
    C003="StandardPigLegacy",
    C004="StandardPigLegacy",
    C005="StandardPigLegacy",
    U002="StandardPigLegacy",
    U003="StandardPigLegacy",
    U004="StandardPigLegacy",
    U005="StandardPigLegacy",
    R001="StandardPigLegacy",
    R002="StandardPigLegacy",
    R003="StandardPigLegacy",
    R004="StandardPigLegacy",
    E001="StandardPigLegacy",
    E002="StandardPigLegacy",
    E003="StandardPigLegacy",
    E004="StandardPigLegacy",
    L001="StandardPigLegacy",
    L002="StandardPigLegacy",
    SP001="CelestialAura",
    L003="StandardPigLegacy",
    LM001="AeroJetTransformer",
    L004="StandardPigLegacy",
    LM002="SleighTransformer",
    C006="StandardPigLegacy",
    C007="StandardPigLegacy",
    C008="StandardPigLegacy",
    C009="StandardPigLegacy",
    U006="StandardPigLegacy",
    U007="StandardPigLegacy",
    U008="StandardPigLegacy",
    U009="StandardPigLegacy",
    R005="StandardPigLegacy",
    R006="StandardPigLegacy",
    R007="StandardPigLegacy",
    R008="StandardPigLegacy",
    LM003="MechaTigerTransformer",
    E005="StandardPigLegacy",
    E006="StandardPigLegacy",
    E007="StandardPigLegacy",
    E008="StandardPigLegacy",
    SP002="UnicornAura",
    SP003="FrostAura",
    SC001="AstralThunderAura",
    SC002="NineTailFoxAura",
})
local byId = {}
local bySpecies = {}
local orderedIds = {}
for _, row in rows do
    local id, species, name, thai, rarity, stars, basePower, obtainMethod = table.unpack(row)
    table.insert(orderedIds, id)
    local isObtainable = true
    local methodList = if obtainMethod then table.freeze({ obtainMethod }) elseif id == "C001" then starterMethods else noMethods
    local entry = table.freeze({
        BreedId=id, Species=species, DisplayName=name, DisplayNameTH=thai, Rarity=rarity,
        CollectionCategory=rarity, ModelReference=modelRefs[id] or id,
        IconReference=nil, IconKey=id, AnimationProfile=animProfiles[id] or "StandardizedPig/1", SpecialMotion=motions[id],
        SpecialEffects=effects[id], BodyScale=bodyScales[id] or 1, GrowthProfile=growth,
        GrowthProfileId=(config.Overrides[id] or config.Standard).Id,
        AdultScale=1,
        IsProductionEnabled=true, IsObtainable=isObtainable, ObtainMethods=methodList,
        FixedGender=if id=="LM001" or id=="LM003" then "None" else nil,
        FemaleOnly=false,
        Stars=stars or (if id=="L002" then 5 elseif id=="SP001" then 4 else 1),
        BasePower=basePower or (if id=="L002" then 60 elseif id=="SP001" then 40 else 20),
        BreedingProbability=nil,
        BaseWeight=nil, MaxWeight=nil, BasePrice=nil, BreedingEnabled=(rarity ~= "Limited"),
        ObtainMethod=obtainMethod, IsLimited=(rarity=="Limited"), IsTradeable=false,
        Description=thai,
    })
    byId[id]=entry
    bySpecies[species]=entry
end

local LegacyIdMap: {[string]: string} = table.freeze({
    P001="C001", P003="C002", P004="C003", P005="C004", P006="C005",
    P026="C006", P027="C007", P028="C008", P029="C009",
    P002="U001", P007="U002", P008="U003", P009="U004", P010="U005",
    P011="R001", P012="R002", P013="R003", P014="R004",
    P015="E001", P016="E002", P017="E003", P018="E004",
    P019="L001", P020="L002", P022="L003", P024="L004",
    P021="SP001",
    P023="LM001", P025="LM002", P030="LM003",
})
local function ResolveId(id: string): string
    if type(id) ~= "string" then return id end
    return LegacyIdMap[id] or id
end

return table.freeze({ById=table.freeze(byId), BySpecies=table.freeze(bySpecies), OrderedIds=table.freeze(orderedIds), GrowthProfile=growth, SexSymbols=sexSymbols, LegacyIdMap=LegacyIdMap, ResolveId=ResolveId})
