--!strict
-- Studio path: ReplicatedStorage.Shared.Config.LeaderboardConfig
export type CategorySpec = {
    Id: "Power" | "Collector" | "Style" | "Farm",
    StoreName: string,
    Icon: string,
    TitleTH: string,
    TitleEN: string,
    DescTH: string,
    DescEN: string,
    Accent: Color3,
}

local Categories: { CategorySpec } = {
    table.freeze({
        Id = "Power",
        StoreName = "Leaderboard_Power_v1",
        Icon = "rbxassetid://97359819555902",
        TitleTH = "สายพลัง",
        TitleEN = "Power",
        DescTH = "คะแนนจากพลังรวมของทีมหมูที่เก่งที่สุด 3 อันดับแรก + พลังรบ Expedition",
        DescEN = "Score from top 3 strongest pigs + Expedition Combat Power.",
        Accent = Color3.fromRGB(228, 76, 86),
    }),
    table.freeze({
        Id = "Collector",
        StoreName = "Leaderboard_Collector_v1",
        Icon = "rbxassetid://105077428143749",
        TitleTH = "สายสะสม",
        TitleEN = "Collector",
        DescTH = "คะแนนจากจำนวนสายพันธุ์ที่ค้นพบใน Pig Album + สูตรลับ + จำนวนหมูทั้งหมด",
        DescEN = "Score from discovered Pig Album breeds, secret recipes & herd count.",
        Accent = Color3.fromRGB(232, 146, 52),
    }),
    table.freeze({
        Id = "Style",
        StoreName = "Leaderboard_Style_v1",
        Icon = "rbxassetid://123271059426343",
        TitleTH = "สายน่ารัก/ดูแล",
        TitleEN = "Style & Care",
        DescTH = "สายเลี้ยงชิลล์ไม่เน้นสู้: ความหลากหลายสายพันธุ์ ความสุข ความสะอาด และระดับดาว ★",
        DescEN = "Cozy lifestyle score: breed variety, happiness, cleanliness & star tiers.",
        Accent = Color3.fromRGB(218, 92, 168),
    }),
    table.freeze({
        Id = "Farm",
        StoreName = "Leaderboard_Farm_v1",
        Icon = "rbxassetid://128362991878915",
        TitleTH = "สายฟาร์ม",
        TitleEN = "Farm Tycoon",
        DescTH = "คะแนนจากเลเวลฟาร์ม เลเวลโรงงาน เหรียญสะสม และภารกิจ/สำรวจ",
        DescEN = "Score from Farm Level, Factory Level, Wealth & Expeditions.",
        Accent = Color3.fromRGB(58, 168, 98),
    }),
}

-- [NewSystems 2026-12-13] weekly boards (reset Monday 00:00 Thailand time). Stores are keyed by week id.
local WeeklyCategories: { any } = {
    table.freeze({
        Id = "WeeklyFarmValue",
        Weekly = true,
        StoreName = "Weekly_FarmValue_v1",
        Icon = "rbxassetid://128362991878915",
        TitleTH = "มูลค่าฟาร์ม",
        TitleEN = "Farm Value",
        DescTH = "มูลค่าขายหมูทุกตัวในฟาร์ม (ไม่นับในคลัง) + เหรียญที่ใช้อัปเกรดฟาร์ม/โรงงาน (รีเซ็ตทุกวันจันทร์)",
        DescEN = "Market value of the pigs on your farm (not storage) + coins spent on farm/factory upgrades (resets Monday).",
        Accent = Color3.fromRGB(58, 168, 98),
    }),
    table.freeze({
        Id = "WeeklyFactory",
        Weekly = true,
        StoreName = "Weekly_FactoryCoins_v1",
        Icon = "rbxassetid://100206500686583",
        TitleTH = "ยอดโรงงาน",
        TitleEN = "Factory Coins",
        DescTH = "เหรียญที่ได้จากโรงงานแปรรูปในสัปดาห์นี้ (รีเซ็ตทุกวันจันทร์)",
        DescEN = "Coins earned from the processing factory this week (resets Monday).",
        Accent = Color3.fromRGB(218, 128, 22),
    }),
    table.freeze({
        Id = "WeeklyLikes",
        Weekly = true,
        StoreName = "Weekly_FarmLikes_v1",
        Icon = "rbxassetid://93480935521391",
        TitleTH = "ไลก์ฟาร์ม",
        TitleEN = "Farm Likes",
        DescTH = "จำนวนไลก์ที่ฟาร์มได้รับในสัปดาห์นี้ (รีเซ็ตทุกวันจันทร์)",
        DescEN = "Likes your farm received this week (resets Monday).",
        Accent = Color3.fromRGB(218, 92, 168),
    }),
}

-- rank range -> coins, per board, sent by mail on the first join after the week ends
local WeeklyRewards = table.freeze({
    table.freeze({ MaxRank = 1, Coins = 20000 }),
    table.freeze({ MaxRank = 3, Coins = 10000 }),
    table.freeze({ MaxRank = 10, Coins = 5000 }),
    table.freeze({ MaxRank = 50, Coins = 1500 }),
})

local ById: { [string]: any } = {}
for _, cat in ipairs(Categories) do
    ById[cat.Id] = cat
end
for _, cat in ipairs(WeeklyCategories) do
    ById[cat.Id] = cat
end

local BalanceThresholds = table.freeze({
    TargetSinkRatioMin = 0.25, -- ideally players sink >= 25% of earned coins into upgrades/rerolls/entries
    TargetSinkRatioMax = 0.90,
    TargetHardZoneMinShare = 0.12,
    TargetMutationRate = 0.20,
    MaxTopEntries = 25,
    SyncIntervalSeconds = 60,
    ManualRefreshCooldown = 5,
})

return table.freeze({
    Categories = table.freeze(Categories),
    WeeklyCategories = table.freeze(WeeklyCategories),
    WeeklyRewards = WeeklyRewards,
    WeeklyMaxEntries = 50,
    ById = table.freeze(ById),
    BalanceThresholds = BalanceThresholds,
})
