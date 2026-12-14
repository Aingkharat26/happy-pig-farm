--!strict
local stages = table.freeze({"Baby", "Juvenile", "Adult"})
local looks = table.freeze({
    Baby = table.freeze({Scale=.48, Pace=1.22, Tail=1.65, Play=1.45, MilkEligible=true}),
    Juvenile = table.freeze({Scale=.74, Pace=1.12, Tail=1.25, Play=1.25, MilkEligible=false}),
    Adult = table.freeze({Scale=1, Pace=1, Tail=1, Play=1, MilkEligible=false}),
})
local overrides = table.freeze({
    -- ทุกสายพันธุ์มีขนาดโตเต็มวัย (Adult) เท่ากันทั้งหมด 100%
})
local standard = table.freeze({Id="Standard", AdultMultiplier=1})
local rarityOrder = table.freeze({"Common", "Uncommon", "Rare", "Epic", "Legendary", "Special", "Secret", "Limited"})
local rarityDurations = table.freeze({
    Common    = table.freeze({ JuvenileSeconds = 180,   AdultSeconds = 480 }),   -- 3m / 8m
    Uncommon  = table.freeze({ JuvenileSeconds = 450,   AdultSeconds = 1200 }),  -- 7m 30s / 20m
    Rare      = table.freeze({ JuvenileSeconds = 1020,  AdultSeconds = 2700 }),  -- 17m / 45m
    Epic      = table.freeze({ JuvenileSeconds = 2025,  AdultSeconds = 5400 }),  -- 33m 45s / 1h 30m
    Legendary = table.freeze({ JuvenileSeconds = 4050,  AdultSeconds = 10800 }), -- 1h 7m 30s / 3h
    Special   = table.freeze({ JuvenileSeconds = 8100,  AdultSeconds = 21600 }), -- 2h 15m / 6h
    Secret    = table.freeze({ JuvenileSeconds = 16200, AdultSeconds = 43200 }), -- 4h 30m / 12h
    Limited   = table.freeze({ JuvenileSeconds = 32400, AdultSeconds = 86400 }), -- 9h / 24h
})
local function forRarity(rarity: string?)
    return (type(rarity) == "string" and rarityDurations[rarity]) or rarityDurations.Common
end
return table.freeze({
    Stages=stages, Looks=looks, Overrides=overrides, Standard=standard,
    RarityOrder=rarityOrder, RarityDurations=rarityDurations, ForRarity=forRarity,
    DeveloperTransitionSeconds=1.6,
    JuvenileSeconds=180, AdultSeconds=480, ProgressInterval=2, StudioMultiplier=60,
    -- [OfflineProgress 2026-12-15] เวลาออฟไลน์สูงสุดที่นับให้ (กันปรับนาฬิกา/หายนานเกิน) = 48 ชม.
    -- OfflineMinNotifySeconds: ออฟไลน์น้อยกว่านี้ไม่ต้องแจ้งเตือนผู้เล่น
    OfflineMaxSeconds=48*3600, OfflineMinNotifySeconds=60,
    CareBands=table.freeze({Critical=15, Excellent=85, ExcellentNeeds=60, Normal=60, Poor=40,
        ExcellentRate=1.5, NormalRate=1, PoorRate=.75, VeryPoorRate=.4}),
    Health=table.freeze({Grace=300, DirtyThreshold=15, CriticalRate=1.8, DirtRate=.55, MaximumDecay=2,
        Recovery=1, Fullness=70, Hydration=70, Cleanliness=60, Happiness=50,
        Warning=50, SlowPace=.82}),
    DefaultWeight=table.freeze({Birth=3, Target=30, Curve=.9, Maximum=34}),
    -- [Feeding Queue 2026-12-08] น้ำหนักแรกเกิดสุ่ม math.random(80,120)/100 = 0.8-1.2 kg (เฉพาะหมูที่เกิดใหม่ หมูเก่าไม่มี BirthWeight จะใช้ Birth=3 เดิม)
    BirthWeightRoll=table.freeze({Min=80, Max=120, Divisor=100}),
    Weights=table.freeze({}),
})
