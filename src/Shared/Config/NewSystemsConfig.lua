--!strict
-- Studio path: ReplicatedStorage.Shared.Config.NewSystemsConfig
-- [NewSystems 2026-12-13] 7-day login streak + NPC order board settings (shared by server and UI)
-- Day = 00:00 Thailand time (UTC+7). Missing a full day resets the streak to Day 1. After Day 7 it loops to Day 1.

local LoginRewards = table.freeze({
    table.freeze({ Coins = 300 }),
    table.freeze({ Coins = 500 }),
    table.freeze({ Coins = 500, Items = table.freeze({ I004 = 2 }) }),
    table.freeze({ Coins = 800 }),
    table.freeze({ Coins = 1000, Items = table.freeze({ I010 = 1 }) }),
    table.freeze({ Coins = 1500 }),
    table.freeze({ Coins = 3000, Items = table.freeze({ I008 = 1 }), RarePig = true }),
})

local Orders = table.freeze({
    Slots = 3,
    MinKg = 35,
    MaxKg = 50,
    KgStep = 5,
    -- reward value budget = PigPrices[breed] x ValueMult x (kg / 30)^1.5, paid in ITEMS only (no coins / CandyCanes)
    ValueMult = 3.0,
    RefreshSeconds = 20 * 60,      -- a completed slot gets a new order after 20 minutes
    RefreshAllCooldown = 20 * 60,  -- free "refresh all" once every 20 minutes
    DailyCap = 15,                 -- completed orders per day
    MinOwnedSeconds = 10 * 60,     -- pig must be owned at least 10 minutes
    AnyRarityChance = 0.35,        -- chance the order accepts "any Common" / "any Uncommon"
    -- Common + Uncommon shop breeds only (never Rare+, keeps the Legendary/factory loop out)
    BreedPool = table.freeze({ "P001", "P003", "P004", "P005", "P006", "P002", "P007", "P008", "P009", "P010" }),
    -- reward pool: valued at the item's current coin shop price. Never Lv.4 potion / Robux items.
    ItemPool = table.freeze({
        table.freeze({ Id = "I004", W = 30 }), -- Growth Potion Lv.1
        table.freeze({ Id = "I007", W = 20 }), -- Growth Potion Lv.2
        table.freeze({ Id = "I008", W = 10 }), -- Growth Potion Lv.3
        table.freeze({ Id = "I010", W = 12 }), -- Gene Lv.1
        table.freeze({ Id = "I011", W = 5 }),  -- Gene Lv.2
        table.freeze({ Id = "I020", W = 12 }), -- Sweet Pumpkin
        table.freeze({ Id = "I021", W = 8 }),  -- Red Apple
        table.freeze({ Id = "I022", W = 5 }),  -- Baked Sweet Potato
        table.freeze({ Id = "I023", W = 3 }),  -- Premium Pellets
    }),
    MaxItemTypes = 3,
    Customers = table.freeze({
        table.freeze({ TH = "ป้าแดง ร้านข้าวขาหมู", EN = "Auntie Daeng's Pork Leg Rice" }),
        table.freeze({ TH = "ลุงสมชาย ร้านหมูกระทะ", EN = "Uncle Somchai's BBQ" }),
        table.freeze({ TH = "เชฟมะลิ ภัตตาคารหมูหัน", EN = "Chef Mali's Roast Pig" }),
        table.freeze({ TH = "พี่ต้น ร้านก๋วยเตี๋ยวหมูตุ๋น", EN = "Ton's Pork Noodles" }),
        table.freeze({ TH = "คุณยายบุญมี ร้านไส้อั่ว", EN = "Grandma Boonmee's Sausages" }),
        table.freeze({ TH = "นายกฯ ฮ็อกวูด งานเลี้ยงหมู่บ้าน", EN = "Mayor Hogwood's Village Feast" }),
    }),
})

return table.freeze({
    LoginRewards = LoginRewards,
    LoginRarePigPool = table.freeze({ "P011", "P012", "P013", "P014" }), -- Rare shop breeds
    Orders = Orders,
})
