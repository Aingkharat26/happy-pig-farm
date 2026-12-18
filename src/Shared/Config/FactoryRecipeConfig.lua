--!strict
export type Ingredient = {
    MaterialId: string,
    Qty: number,
}

export type RecipeSpec = {
    Id: string,
    Category: "Growth" | "Medicine" | "Breeding" | "Reroll",
    OutputItemId: string,
    OutputQty: number,
    CoinCost: number,
    Ingredients: { Ingredient },
    Name: string,
    NameTH: string,
}

local Recipes: { RecipeSpec } = {
    table.freeze({
        Id = "R_GROW_1",
        Category = "Growth",
        OutputItemId = "I004",
        OutputQty = 1,
        CoinCost = 20,
        Name = "Growth Potion Lv.1",
        NameTH = "อาหารเร่งโต (โพชั่น Lv.1)",
        Ingredients = table.freeze({
            table.freeze({ MaterialId = "M001", Qty = 2 }),
            table.freeze({ MaterialId = "M004", Qty = 2 }),
        }),
    }),
    table.freeze({
        Id = "R_GROW_2",
        Category = "Growth",
        OutputItemId = "I007",
        OutputQty = 1,
        CoinCost = 50,
        Name = "Growth Potion Lv.2",
        NameTH = "อาหารเร่งโตเข้มข้น (Lv.2)",
        Ingredients = table.freeze({
            table.freeze({ MaterialId = "M001", Qty = 3 }),
            table.freeze({ MaterialId = "M004", Qty = 3 }),
            table.freeze({ MaterialId = "M002", Qty = 1 }),
        }),
    }),
    table.freeze({
        Id = "R_MED",
        Category = "Medicine",
        OutputItemId = "I002",
        OutputQty = 1,
        CoinCost = 15,
        Name = "Medicine & Antidote",
        NameTH = "ยารักษา / ยาแก้พิษ",
        Ingredients = table.freeze({
            table.freeze({ MaterialId = "M001", Qty = 2 }),
            table.freeze({ MaterialId = "M002", Qty = 1 }),
        }),
    }),
    table.freeze({
        Id = "R_GENE_1",
        Category = "Breeding",
        OutputItemId = "I010",
        OutputQty = 1,
        CoinCost = 80,
        Name = "Mutation Gene Lv.1",
        NameTH = "น้ำยาผสมพันธุ์ (ยีน Lv.1)",
        Ingredients = table.freeze({
            table.freeze({ MaterialId = "M002", Qty = 2 }),
            table.freeze({ MaterialId = "M005", Qty = 2 }),
        }),
    }),
    table.freeze({
        Id = "R_GENE_2",
        Category = "Breeding",
        OutputItemId = "I011",
        OutputQty = 1,
        CoinCost = 160,
        Name = "Mutation Gene Lv.2",
        NameTH = "น้ำยาผสมพันธุ์เข้มข้น (ยีน Lv.2)",
        Ingredients = table.freeze({
            table.freeze({ MaterialId = "M005", Qty = 2 }),
            table.freeze({ MaterialId = "M003", Qty = 1 }),
            table.freeze({ MaterialId = "M006", Qty = 1 }),
        }),
    }),
    -- [Expeditions 2026-12-17] สูตรจากวัตถุดิบสำรวจ (ผู้เล่นหาของมาทำรีสเตตัสเอง) — ดูตารางใน docs/HANDOFF_EXPEDITIONS_V2_2026-12-17.md
    table.freeze({
        Id = "R_REROLL",
        Category = "Reroll",
        OutputItemId = "I013",
        OutputQty = 1,
        CoinCost = 200,
        Name = "Stat Reroll Potion",
        NameTH = "น้ำยารีสเตตัส",
        Ingredients = table.freeze({
            table.freeze({ MaterialId = "M101", Qty = 6 }),
            table.freeze({ MaterialId = "M103", Qty = 4 }),
            table.freeze({ MaterialId = "M105", Qty = 3 }),
            table.freeze({ MaterialId = "M102", Qty = 1 }),
        }),
    }),
    table.freeze({
        Id = "R_REROLL_OLD",
        Category = "Reroll",
        OutputItemId = "I013",
        OutputQty = 1,
        CoinCost = 120,
        Name = "Stat Reroll Potion (old recipe)",
        NameTH = "น้ำยารีสเตตัส (สูตรวัตถุดิบเก่า)",
        Ingredients = table.freeze({
            table.freeze({ MaterialId = "M002", Qty = 2 }),
            table.freeze({ MaterialId = "M005", Qty = 2 }),
            table.freeze({ MaterialId = "M003", Qty = 1 }),
        }),
    }),
    table.freeze({
        Id = "R_VIT_TONIC",
        Category = "Medicine",
        OutputItemId = "I033",
        OutputQty = 1,
        CoinCost = 300,
        Name = "Vitality Tonic",
        NameTH = "ยาฟื้นพลังสำรวจ",
        Ingredients = table.freeze({
            table.freeze({ MaterialId = "M107", Qty = 4 }),
            table.freeze({ MaterialId = "M105", Qty = 3 }),
            table.freeze({ MaterialId = "M108", Qty = 1 }),
        }),
    }),
    table.freeze({
        Id = "R_SPEED_TICKET",
        Category = "Medicine",
        OutputItemId = "I037",
        OutputQty = 1,
        CoinCost = 500,
        Name = "Airship Speed-up Ticket",
        NameTH = "ตั๋วเร่งเรือเหาะ",
        Ingredients = table.freeze({
            table.freeze({ MaterialId = "M103", Qty = 6 }),
            table.freeze({ MaterialId = "M109", Qty = 4 }),
            table.freeze({ MaterialId = "M113", Qty = 4 }),
        }),
    }),
    table.freeze({
        Id = "R_FOCUS",
        Category = "Reroll",
        OutputItemId = "I034",
        OutputQty = 1,
        CoinCost = 900,
        Name = "Focus Re-stat Potion",
        NameTH = "น้ำยารีสเตตัสเจาะจง",
        Ingredients = table.freeze({
            table.freeze({ MaterialId = "M109", Qty = 6 }),
            table.freeze({ MaterialId = "M111", Qty = 5 }),
            table.freeze({ MaterialId = "M110", Qty = 2 }),
            table.freeze({ MaterialId = "M112", Qty = 1 }),
        }),
    }),
    table.freeze({
        Id = "R_PRIME",
        Category = "Reroll",
        OutputItemId = "I035",
        OutputQty = 1,
        CoinCost = 2500,
        Name = "Prime Re-stat Potion",
        NameTH = "น้ำยารีสเตตัสพรีเมียม",
        Ingredients = table.freeze({
            table.freeze({ MaterialId = "M113", Qty = 8 }),
            table.freeze({ MaterialId = "M115", Qty = 6 }),
            table.freeze({ MaterialId = "M114", Qty = 2 }),
            table.freeze({ MaterialId = "M116", Qty = 1 }),
        }),
    }),
    table.freeze({
        Id = "R_CAP",
        Category = "Reroll",
        OutputItemId = "I036",
        OutputQty = 1,
        CoinCost = 25000,
        Name = "Cap Reroll Potion (Secret only)",
        NameTH = "น้ำยารีเพดาน (หมู Secret เท่านั้น)",
        Ingredients = table.freeze({
            table.freeze({ MaterialId = "M116", Qty = 3 }),
            table.freeze({ MaterialId = "M118", Qty = 3 }),
            table.freeze({ MaterialId = "M120", Qty = 2 }),
            table.freeze({ MaterialId = "M117", Qty = 15 }),
            table.freeze({ MaterialId = "M119", Qty = 10 }),
            table.freeze({ MaterialId = "M110", Qty = 4 }),
        }),
    }),
}

local ById: { [string]: RecipeSpec } = {}
for _, r in ipairs(Recipes) do
    ById[r.Id] = r
end

return table.freeze({
    Recipes = table.freeze(Recipes),
    ById = table.freeze(ById),
})