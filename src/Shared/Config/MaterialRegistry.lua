--!strict
export type MaterialRarity = "Common" | "Rare" | "Legendary"
export type MaterialSpec = {
    Id: string,
    Name: string,
    TH: string,
    Rarity: MaterialRarity,
    Emoji: string,
    Icon: string,
    Accent: Color3,
    Desc: string,
    DescTH: string,
    MaxStack: number,
}

local Materials: {[string]: MaterialSpec} = {
    -- [RemoveLegacyMats 2026-12-18] old materials M001-M006 removed (saved data is converted by LegacyMaterialMap)
    -- [Expeditions 2026-12-17] วัตถุดิบจากการสำรวจ 10 โซน (ใช้คราฟที่โต๊ะคราฟ/โรงงานแปรรูป) ไอคอนเจนใหม่ทั้งหมด
    -- [ExpeditionsMaterials 2026-12-18] M101-M116 icons = owner pictures (assets/ui/expeditions_2026-12-17/owner_materials); M117-M120 still the old icons
    M101 = table.freeze({
        Id = "M101", Name = "Glow Cap", TH = "เห็ดหมวกเรืองแสง", Rarity = "Common",
        Emoji = "", Icon = "rbxassetid://86902862770403", Accent = Color3.fromRGB(232, 70, 74), Zone = 1,
        Desc = "Common material from Mushroom Woods (Expedition zone 1). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบจากโซนสำรวจ 1 ป่าเห็ดและทุ่งหญ้า ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M102 = table.freeze({
        Id = "M102", Name = "Fairy Clover", TH = "โคลเวอร์ภูติ", Rarity = "Rare",
        Emoji = "", Icon = "rbxassetid://134477149054540", Accent = Color3.fromRGB(110, 210, 110), Zone = 1,
        Desc = "Rare material from Mushroom Woods (Expedition zone 1). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบหายากจากโซนสำรวจ 1 ป่าเห็ดและทุ่งหญ้า ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M103 = table.freeze({
        Id = "M103", Name = "Pirate Doubloon", TH = "เหรียญโจรสลัด", Rarity = "Common",
        Emoji = "", Icon = "rbxassetid://140274496953500", Accent = Color3.fromRGB(255, 204, 64), Zone = 2,
        Desc = "Common material from Treasure Island (Expedition zone 2). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบจากโซนสำรวจ 2 เกาะมหาสมบัติ ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M104 = table.freeze({
        Id = "M104", Name = "Treasure Map Scrap", TH = "เศษแผนที่สมบัติ", Rarity = "Rare",
        Emoji = "", Icon = "rbxassetid://77193913269925", Accent = Color3.fromRGB(214, 186, 130), Zone = 2,
        Desc = "Rare material from Treasure Island (Expedition zone 2). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบหายากจากโซนสำรวจ 2 เกาะมหาสมบัติ ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M105 = table.freeze({
        Id = "M105", Name = "Sakura Petal", TH = "กลีบซากุระ", Rarity = "Common",
        Emoji = "", Icon = "rbxassetid://129517377779989", Accent = Color3.fromRGB(255, 180, 214), Zone = 3,
        Desc = "Common material from Sakura Spirit Valley (Expedition zone 3). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบจากโซนสำรวจ 3 หุบเขาภูตซากุระ ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M106 = table.freeze({
        Id = "M106", Name = "Spirit Lantern Ember", TH = "ประกายโคมภูต", Rarity = "Rare",
        Emoji = "", Icon = "rbxassetid://106015263920184", Accent = Color3.fromRGB(255, 150, 80), Zone = 3,
        Desc = "Rare material from Sakura Spirit Valley (Expedition zone 3). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบหายากจากโซนสำรวจ 3 หุบเขาภูตซากุระ ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M107 = table.freeze({
        Id = "M107", Name = "Sea Pearl", TH = "ไข่มุกทะเล", Rarity = "Common",
        Emoji = "", Icon = "rbxassetid://108195997589438", Accent = Color3.fromRGB(210, 200, 236), Zone = 4,
        Desc = "Common material from Abyssal Trench (Expedition zone 4). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบจากโซนสำรวจ 4 ร่องสมุทรลึก ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M108 = table.freeze({
        Id = "M108", Name = "Abyss Coral", TH = "ปะการังห้วงลึก", Rarity = "Rare",
        Emoji = "", Icon = "rbxassetid://77964246834340", Accent = Color3.fromRGB(255, 120, 150), Zone = 4,
        Desc = "Rare material from Abyssal Trench (Expedition zone 4). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบหายากจากโซนสำรวจ 4 ร่องสมุทรลึก ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M109 = table.freeze({
        Id = "M109", Name = "Frost Shard", TH = "เศษน้ำแข็ง", Rarity = "Common",
        Emoji = "", Icon = "rbxassetid://122381798678932", Accent = Color3.fromRGB(110, 180, 236), Zone = 5,
        Desc = "Common material from Crystal Ice Cavern (Expedition zone 5). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบจากโซนสำรวจ 5 ถ้ำผลึกน้ำแข็ง ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M110 = table.freeze({
        Id = "M110", Name = "Aurora Crystal", TH = "ผลึกออโรร่า", Rarity = "Rare",
        Emoji = "", Icon = "rbxassetid://127292985407784", Accent = Color3.fromRGB(90, 210, 200), Zone = 5,
        Desc = "Rare material from Crystal Ice Cavern (Expedition zone 5). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบหายากจากโซนสำรวจ 5 ถ้ำผลึกน้ำแข็ง ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M111 = table.freeze({
        Id = "M111", Name = "Lava Ore", TH = "แร่ลาวา", Rarity = "Common",
        Emoji = "", Icon = "rbxassetid://93802324004396", Accent = Color3.fromRGB(255, 120, 50), Zone = 6,
        Desc = "Common material from Volcano Forge (Expedition zone 6). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบจากโซนสำรวจ 6 โรงตีเหล็กภูเขาไฟ ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M112 = table.freeze({
        Id = "M112", Name = "Dragon Scale", TH = "เกล็ดมังกร", Rarity = "Rare",
        Emoji = "", Icon = "rbxassetid://135744572238076", Accent = Color3.fromRGB(220, 60, 70), Zone = 6,
        Desc = "Rare material from Volcano Forge (Expedition zone 6). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบหายากจากโซนสำรวจ 6 โรงตีเหล็กภูเขาไฟ ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M113 = table.freeze({
        Id = "M113", Name = "Golden Sand", TH = "ทรายทองคำ", Rarity = "Common", -- [ExpeditionsArt 2026-12-18] was Cloud Candy
        Emoji = "", Icon = "rbxassetid://82727657694579", Accent = Color3.fromRGB(255, 204, 90), Zone = 7,
        Desc = "Common material from the Golden Pyramid Desert (Expedition zone 7). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบจากโซนสำรวจ 7 ทะเลทรายพีระมิดทอง ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M114 = table.freeze({
        Id = "M114", Name = "Golden Scarab", TH = "ด้วงสคารับทอง", Rarity = "Rare", -- [ExpeditionsArt 2026-12-18] was Rainbow Sugar
        Emoji = "", Icon = "rbxassetid://132141309719020", Accent = Color3.fromRGB(240, 176, 48), Zone = 7,
        Desc = "Rare material from the Golden Pyramid Desert (Expedition zone 7). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบหายากจากโซนสำรวจ 7 ทะเลทรายพีระมิดทอง ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M115 = table.freeze({
        Id = "M115", Name = "Brass Gear", TH = "เฟืองทองเหลือง", Rarity = "Rare",
        Emoji = "", Icon = "rbxassetid://88523032354456", Accent = Color3.fromRGB(230, 180, 70), Zone = 8,
        Desc = "Rare material from Clockwork Sky City (Expedition zone 8). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบหายากจากโซนสำรวจ 8 นครฟ้าจักรกล ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M116 = table.freeze({
        Id = "M116", Name = "Sky Core", TH = "แกนพลังเมฆา", Rarity = "Legendary",
        Emoji = "", Icon = "rbxassetid://133370194078127", Accent = Color3.fromRGB(100, 220, 255), Zone = 8,
        Desc = "Rare material from Clockwork Sky City (Expedition zone 8). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบหายากจากโซนสำรวจ 8 นครฟ้าจักรกล ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M117 = table.freeze({
        Id = "M117", Name = "Stardust", TH = "ละอองดาว", Rarity = "Rare",
        Emoji = "", Icon = "rbxassetid://133438691541360", Accent = Color3.fromRGB(255, 220, 110), Zone = 9,
        Desc = "Rare material from Astro Cosmic Ruins (Expedition zone 9). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบหายากจากโซนสำรวจ 9 วิหารห้วงอวกาศ ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M118 = table.freeze({
        Id = "M118", Name = "Nebula Essence", TH = "แก่นเนบิวลา", Rarity = "Legendary",
        Emoji = "", Icon = "rbxassetid://130185801453965", Accent = Color3.fromRGB(180, 110, 240), Zone = 9,
        Desc = "Rare material from Astro Cosmic Ruins (Expedition zone 9). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบหายากจากโซนสำรวจ 9 วิหารห้วงอวกาศ ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M119 = table.freeze({
        Id = "M119", Name = "Celestial Feather", TH = "ขนนกสวรรค์", Rarity = "Rare",
        Emoji = "", Icon = "rbxassetid://92775786730743", Accent = Color3.fromRGB(240, 226, 200), Zone = 10,
        Desc = "Rare material from Celestial Star Palace (Expedition zone 10). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบหายากจากโซนสำรวจ 10 พระราชวังดาราสวรรค์ ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M120 = table.freeze({
        Id = "M120", Name = "Heart of Stars", TH = "หัวใจดารา", Rarity = "Legendary",
        Emoji = "", Icon = "rbxassetid://125286520973209", Accent = Color3.fromRGB(255, 170, 80), Zone = 10,
        Desc = "Rare material from Celestial Star Palace (Expedition zone 10). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบหายากจากโซนสำรวจ 10 พระราชวังดาราสวรรค์ ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
}

return table.freeze(Materials)
