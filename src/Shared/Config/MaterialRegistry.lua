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
    -- [ExpeditionsMaterials 2026-12-18] M101-M120 icons = owner pictures (assets/ui/expeditions_2026-12-17/owner_materials)
    M101 = table.freeze({
        Id = "M101", Name = "Glow Cap", TH = "เห็ดหมวกเรืองแสง", Rarity = "Common",
        Emoji = "", Icon = "rbxassetid://109112431570919", Accent = Color3.fromRGB(232, 70, 74), Zone = 1,
        Desc = "Common material from Mushroom Woods (Expedition zone 1). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบจากโซนสำรวจ 1 ป่าเห็ดและทุ่งหญ้า ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M102 = table.freeze({
        Id = "M102", Name = "Fairy Clover", TH = "โคลเวอร์ภูติ", Rarity = "Rare",
        Emoji = "", Icon = "rbxassetid://85434724068347", Accent = Color3.fromRGB(110, 210, 110), Zone = 1,
        Desc = "Rare material from Mushroom Woods (Expedition zone 1). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบหายากจากโซนสำรวจ 1 ป่าเห็ดและทุ่งหญ้า ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M103 = table.freeze({
        Id = "M103", Name = "Pirate Doubloon", TH = "เหรียญโจรสลัด", Rarity = "Common",
        Emoji = "", Icon = "rbxassetid://107557786363732", Accent = Color3.fromRGB(255, 204, 64), Zone = 2,
        Desc = "Common material from Treasure Island (Expedition zone 2). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบจากโซนสำรวจ 2 เกาะมหาสมบัติ ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M104 = table.freeze({
        Id = "M104", Name = "Treasure Map Scrap", TH = "เศษแผนที่สมบัติ", Rarity = "Rare",
        Emoji = "", Icon = "rbxassetid://138551897063155", Accent = Color3.fromRGB(214, 186, 130), Zone = 2,
        Desc = "Rare material from Treasure Island (Expedition zone 2). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบหายากจากโซนสำรวจ 2 เกาะมหาสมบัติ ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M105 = table.freeze({
        Id = "M105", Name = "Sakura Petal", TH = "กลีบซากุระ", Rarity = "Common",
        Emoji = "", Icon = "rbxassetid://101233942680339", Accent = Color3.fromRGB(255, 180, 214), Zone = 3,
        Desc = "Common material from Sakura Spirit Valley (Expedition zone 3). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบจากโซนสำรวจ 3 หุบเขาภูตซากุระ ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M106 = table.freeze({
        Id = "M106", Name = "Spirit Lantern Ember", TH = "ประกายโคมภูต", Rarity = "Rare",
        Emoji = "", Icon = "rbxassetid://100044339583520", Accent = Color3.fromRGB(255, 150, 80), Zone = 3,
        Desc = "Rare material from Sakura Spirit Valley (Expedition zone 3). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบหายากจากโซนสำรวจ 3 หุบเขาภูตซากุระ ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M107 = table.freeze({
        Id = "M107", Name = "Sea Pearl", TH = "ไข่มุกทะเล", Rarity = "Common",
        Emoji = "", Icon = "rbxassetid://101488695159158", Accent = Color3.fromRGB(210, 200, 236), Zone = 4,
        Desc = "Common material from Abyssal Trench (Expedition zone 4). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบจากโซนสำรวจ 4 ร่องสมุทรลึก ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M108 = table.freeze({
        Id = "M108", Name = "Abyss Coral", TH = "ปะการังห้วงลึก", Rarity = "Rare",
        Emoji = "", Icon = "rbxassetid://124224218585082", Accent = Color3.fromRGB(255, 120, 150), Zone = 4,
        Desc = "Rare material from Abyssal Trench (Expedition zone 4). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบหายากจากโซนสำรวจ 4 ร่องสมุทรลึก ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M109 = table.freeze({
        Id = "M109", Name = "Frost Shard", TH = "เศษน้ำแข็ง", Rarity = "Common",
        Emoji = "", Icon = "rbxassetid://100234873768482", Accent = Color3.fromRGB(110, 180, 236), Zone = 5,
        Desc = "Common material from Crystal Ice Cavern (Expedition zone 5). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบจากโซนสำรวจ 5 ถ้ำผลึกน้ำแข็ง ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M110 = table.freeze({
        Id = "M110", Name = "Aurora Crystal", TH = "ผลึกออโรร่า", Rarity = "Rare",
        Emoji = "", Icon = "rbxassetid://91776791170283", Accent = Color3.fromRGB(90, 210, 200), Zone = 5,
        Desc = "Rare material from Crystal Ice Cavern (Expedition zone 5). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบหายากจากโซนสำรวจ 5 ถ้ำผลึกน้ำแข็ง ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M111 = table.freeze({
        Id = "M111", Name = "Lava Ore", TH = "แร่ลาวา", Rarity = "Common",
        Emoji = "", Icon = "rbxassetid://91770724987112", Accent = Color3.fromRGB(255, 120, 50), Zone = 6,
        Desc = "Common material from Volcano Forge (Expedition zone 6). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบจากโซนสำรวจ 6 โรงตีเหล็กภูเขาไฟ ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M112 = table.freeze({
        Id = "M112", Name = "Dragon Scale", TH = "เกล็ดมังกร", Rarity = "Rare",
        Emoji = "", Icon = "rbxassetid://120956809262065", Accent = Color3.fromRGB(220, 60, 70), Zone = 6,
        Desc = "Rare material from Volcano Forge (Expedition zone 6). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบหายากจากโซนสำรวจ 6 โรงตีเหล็กภูเขาไฟ ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M113 = table.freeze({
        Id = "M113", Name = "Golden Sand", TH = "ทรายทองคำ", Rarity = "Common", -- [ExpeditionsArt 2026-12-18] was Cloud Candy
        Emoji = "", Icon = "rbxassetid://128376823702089", Accent = Color3.fromRGB(255, 204, 90), Zone = 7,
        Desc = "Common material from the Golden Pyramid Desert (Expedition zone 7). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบจากโซนสำรวจ 7 ทะเลทรายพีระมิดทอง ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M114 = table.freeze({
        Id = "M114", Name = "Golden Scarab", TH = "ด้วงสคารับทอง", Rarity = "Rare", -- [ExpeditionsArt 2026-12-18] was Rainbow Sugar
        Emoji = "", Icon = "rbxassetid://108370715698462", Accent = Color3.fromRGB(240, 176, 48), Zone = 7,
        Desc = "Rare material from the Golden Pyramid Desert (Expedition zone 7). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบหายากจากโซนสำรวจ 7 ทะเลทรายพีระมิดทอง ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M115 = table.freeze({
        Id = "M115", Name = "Brass Gear", TH = "เฟืองทองเหลือง", Rarity = "Rare",
        Emoji = "", Icon = "rbxassetid://117908521289644", Accent = Color3.fromRGB(230, 180, 70), Zone = 8,
        Desc = "Rare material from Clockwork Sky City (Expedition zone 8). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบหายากจากโซนสำรวจ 8 นครฟ้าจักรกล ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M116 = table.freeze({
        Id = "M116", Name = "Sky Core", TH = "แกนพลังเมฆา", Rarity = "Legendary",
        Emoji = "", Icon = "rbxassetid://87702800583879", Accent = Color3.fromRGB(100, 220, 255), Zone = 8,
        Desc = "Rare material from Clockwork Sky City (Expedition zone 8). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบหายากจากโซนสำรวจ 8 นครฟ้าจักรกล ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M117 = table.freeze({
        Id = "M117", Name = "Stardust", TH = "ละอองดาว", Rarity = "Rare",
        Emoji = "", Icon = "rbxassetid://131809622412259", Accent = Color3.fromRGB(255, 220, 110), Zone = 9,
        Desc = "Rare material from Astro Cosmic Ruins (Expedition zone 9). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบหายากจากโซนสำรวจ 9 วิหารห้วงอวกาศ ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M118 = table.freeze({
        Id = "M118", Name = "Nebula Essence", TH = "แก่นเนบิวลา", Rarity = "Legendary",
        Emoji = "", Icon = "rbxassetid://85542384225441", Accent = Color3.fromRGB(180, 110, 240), Zone = 9,
        Desc = "Rare material from Astro Cosmic Ruins (Expedition zone 9). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบหายากจากโซนสำรวจ 9 วิหารห้วงอวกาศ ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M119 = table.freeze({
        Id = "M119", Name = "Celestial Feather", TH = "ขนนกสวรรค์", Rarity = "Rare",
        Emoji = "", Icon = "rbxassetid://83895344922712", Accent = Color3.fromRGB(240, 226, 200), Zone = 10,
        Desc = "Rare material from Celestial Star Palace (Expedition zone 10). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบหายากจากโซนสำรวจ 10 พระราชวังดาราสวรรค์ ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    M120 = table.freeze({
        Id = "M120", Name = "Heart of Stars", TH = "หัวใจดารา", Rarity = "Legendary",
        Emoji = "", Icon = "rbxassetid://86389988389401", Accent = Color3.fromRGB(255, 170, 80), Zone = 10,
        Desc = "Rare material from Celestial Star Palace (Expedition zone 10). Craft potions at the crafting table.",
        DescTH = "วัตถุดิบหายากจากโซนสำรวจ 10 พระราชวังดาราสวรรค์ ใช้คราฟยาที่โต๊ะคราฟ",
        MaxStack = 9999,
    }),
    -- [Forage 2026-12-19] วัตถุดิบหาของป่า/ทำอาหาร ING_* 16 ชนิด (Forage=true, ForageZone 0=ร้านฟาร์ม 1-4=โซนหาของป่า)
    -- Icon = รูปที่ owner ส่งให้ (อัปโหลดแล้วใส่ id; ห้ามเจนเอง, ห้าม emoji)
    ING_WILD_BERRY = table.freeze({
        Id = "ING_WILD_BERRY", Name = "Red Wild Berry", TH = "เบอร์รีแดง", Rarity = "Common",
        Emoji = "", Icon = "rbxassetid://110284798406327", Accent = Color3.fromRGB(220, 52, 72), Forage = true, ForageZone = 1,
        Desc = "Juicy berries from the Farm Meadow. Cook at the kitchen pot or sell at the Forage Buyer.",
        DescTH = "เบอร์รีฉ่ำจากทุ่งหญ้ารอบฟาร์ม ใช้ทำอาหารที่หม้อต้ม หรือขายที่ร้านรับซื้อของป่า",
        MaxStack = 9999,
    }),
    ING_WILD_CARROT = table.freeze({
        Id = "ING_WILD_CARROT", Name = "Wild Carrot", TH = "แครอทป่า", Rarity = "Common",
        Emoji = "", Icon = "rbxassetid://93307179961690", Accent = Color3.fromRGB(246, 132, 40), Forage = true, ForageZone = 1,
        Desc = "Crunchy wild carrots from the Farm Meadow. Cook at the kitchen pot or sell at the Forage Buyer.",
        DescTH = "แครอทป่ากรอบ ๆ จากทุ่งหญ้ารอบฟาร์ม ใช้ทำอาหารที่หม้อต้ม หรือขายที่ร้านรับซื้อของป่า",
        MaxStack = 9999,
    }),
    ING_HONEY = table.freeze({
        Id = "ING_HONEY", Name = "Wild Honey", TH = "น้ำผึ้งป่า", Rarity = "Common",
        Emoji = "", Icon = "rbxassetid://73353241799829", Accent = Color3.fromRGB(246, 180, 40), Forage = true, ForageZone = 1,
        Desc = "Sweet honey from fallen hives in the Meadow. Cook at the kitchen pot or sell at the Forage Buyer.",
        DescTH = "น้ำผึ้งหวานจากรวงผึ้งตกในทุ่งหญ้า ใช้ทำอาหารที่หม้อต้ม หรือขายที่ร้านรับซื้อของป่า",
        MaxStack = 9999,
    }),
    ING_GOLDEN_BERRY = table.freeze({
        Id = "ING_GOLDEN_BERRY", Name = "Golden Berry", TH = "เบอร์รีทอง", Rarity = "Rare",
        Emoji = "", Icon = "rbxassetid://131402595301913", Accent = Color3.fromRGB(255, 206, 48), Forage = true, ForageZone = 1,
        Desc = "Rare golden berry from the Farm Meadow. Cook at the kitchen pot or sell at the Forage Buyer.",
        DescTH = "เบอร์รีทองหายากประจำทุ่งหญ้ารอบฟาร์ม ใช้ทำอาหารที่หม้อต้ม หรือขายที่ร้านรับซื้อของป่า",
        MaxStack = 9999,
    }),
    ING_WHITE_MUSHROOM = table.freeze({
        Id = "ING_WHITE_MUSHROOM", Name = "White Mushroom", TH = "เห็ดขาว", Rarity = "Common",
        Emoji = "", Icon = "rbxassetid://136437471834983", Accent = Color3.fromRGB(240, 230, 214), Forage = true, ForageZone = 2,
        Desc = "Soft mushrooms from mossy logs in the Pine Forest. Cook at the kitchen pot or sell at the Forage Buyer.",
        DescTH = "เห็ดขาวนุ่ม ๆ จากขอนไม้ผุในป่าสน ใช้ทำอาหารที่หม้อต้ม หรือขายที่ร้านรับซื้อของป่า",
        MaxStack = 9999,
    }),
    ING_ACORN = table.freeze({
        Id = "ING_ACORN", Name = "Acorn", TH = "ลูกโอ๊ก", Rarity = "Common",
        Emoji = "", Icon = "rbxassetid://95530428943945", Accent = Color3.fromRGB(176, 112, 56), Forage = true, ForageZone = 2,
        Desc = "Crunchy acorns from giant tree roots. Cook at the kitchen pot or sell at the Forage Buyer.",
        DescTH = "ลูกโอ๊กกรุบกรอบจากโคนต้นไม้ใหญ่ในป่าสน ใช้ทำอาหารที่หม้อต้ม หรือขายที่ร้านรับซื้อของป่า",
        MaxStack = 9999,
    }),
    ING_HERB = table.freeze({
        Id = "ING_HERB", Name = "Fragrant Herb", TH = "สมุนไพรหอม", Rarity = "Common",
        Emoji = "", Icon = "rbxassetid://97111680530795", Accent = Color3.fromRGB(96, 180, 92), Forage = true, ForageZone = 2,
        Desc = "Fragrant forest herbs. Cook at the kitchen pot or sell at the Forage Buyer.",
        DescTH = "สมุนไพรกลิ่นหอมจากป่าสน ใช้ทำอาหารที่หม้อต้ม หรือขายที่ร้านรับซื้อของป่า",
        MaxStack = 9999,
    }),
    ING_BLACK_TRUFFLE = table.freeze({
        Id = "ING_BLACK_TRUFFLE", Name = "Black Truffle", TH = "เห็ดทรัฟเฟิลดำ", Rarity = "Rare",
        Emoji = "", Icon = "rbxassetid://75998295591967", Accent = Color3.fromRGB(92, 74, 66), Forage = true, ForageZone = 2,
        Desc = "Rare black truffle of the Pine Forest. Cook at the kitchen pot or sell at the Forage Buyer.",
        DescTH = "เห็ดทรัฟเฟิลดำหายากประจำป่าสน ใช้ทำอาหารที่หม้อต้ม หรือขายที่ร้านรับซื้อของป่า",
        MaxStack = 9999,
    }),
    ING_LOTUS_LEAF = table.freeze({
        Id = "ING_LOTUS_LEAF", Name = "Sweet Lotus Leaf", TH = "ใบบัวหวาน", Rarity = "Common",
        Emoji = "", Icon = "rbxassetid://97233491370090", Accent = Color3.fromRGB(92, 196, 132), Forage = true, ForageZone = 3,
        Desc = "Sweet lotus leaves from Crystal Creek. Cook at the kitchen pot or sell at the Forage Buyer.",
        DescTH = "ใบบัวหวานจากริมลำธารคริสตัล ใช้ทำอาหารที่หม้อต้ม หรือขายที่ร้านรับซื้อของป่า",
        MaxStack = 9999,
    }),
    ING_COOL_MINT = table.freeze({
        Id = "ING_COOL_MINT", Name = "Cool Mint", TH = "มินต์เย็น", Rarity = "Common",
        Emoji = "", Icon = "rbxassetid://95893515341124", Accent = Color3.fromRGB(110, 220, 196), Forage = true, ForageZone = 3,
        Desc = "Icy-fresh mint from Crystal Creek. Cook at the kitchen pot or sell at the Forage Buyer.",
        DescTH = "มินต์เย็นสดชื่นจากลำธารคริสตัล ใช้ทำอาหารที่หม้อต้ม หรือขายที่ร้านรับซื้อของป่า",
        MaxStack = 9999,
    }),
    ING_CRYSTAL_DEW = table.freeze({
        Id = "ING_CRYSTAL_DEW", Name = "Crystal Dew", TH = "น้ำค้างคริสตัล", Rarity = "Rare",
        Emoji = "", Icon = "rbxassetid://132146299122514", Accent = Color3.fromRGB(140, 210, 255), Forage = true, ForageZone = 3,
        Desc = "Rare crystal dew drop from the cave. Cook at the kitchen pot or sell at the Forage Buyer.",
        DescTH = "น้ำค้างคริสตัลหายากจากถ้ำคริสตัล ใช้ทำอาหารที่หม้อต้ม หรือขายที่ร้านรับซื้อของป่า",
        MaxStack = 9999,
    }),
    ING_SUN_CHILI = table.freeze({
        Id = "ING_SUN_CHILI", Name = "Sun Chili", TH = "พริกสุริยะ", Rarity = "Common",
        Emoji = "", Icon = "rbxassetid://119956012857876", Accent = Color3.fromRGB(236, 64, 40), Forage = true, ForageZone = 4,
        Desc = "Blazing chili from the Ember Hills. Cook at the kitchen pot or sell at the Forage Buyer.",
        DescTH = "พริกสุริยะเผ็ดร้อนจากเนินเขาเพลิง ใช้ทำอาหารที่หม้อต้ม หรือขายที่ร้านรับซื้อของป่า",
        MaxStack = 9999,
    }),
    ING_CLOUD_PEACH = table.freeze({
        Id = "ING_CLOUD_PEACH", Name = "Cloud Peach", TH = "ลูกพีชเมฆา", Rarity = "Common",
        Emoji = "", Icon = "rbxassetid://78947734456473", Accent = Color3.fromRGB(255, 170, 170), Forage = true, ForageZone = 4,
        Desc = "Fluffy peach from Cloud Peak. Cook at the kitchen pot or sell at the Forage Buyer.",
        DescTH = "ลูกพีชนุ่มฟูจากยอดเมฆ ใช้ทำอาหารที่หม้อต้ม หรือขายที่ร้านรับซื้อของป่า",
        MaxStack = 9999,
    }),
    ING_PHOENIX_FRUIT = table.freeze({
        Id = "ING_PHOENIX_FRUIT", Name = "Phoenix Fruit", TH = "ผลไม้ฟีนิกซ์", Rarity = "Rare",
        Emoji = "", Icon = "rbxassetid://132526684090050", Accent = Color3.fromRGB(255, 120, 40), Forage = true, ForageZone = 4,
        Desc = "Legendary fiery fruit of the Ember Hills. Cook at the kitchen pot or sell at the Forage Buyer.",
        DescTH = "ผลไม้ฟีนิกซ์หายากประจำเนินเขาเพลิง ใช้ทำอาหารที่หม้อต้ม หรือขายที่ร้านรับซื้อของป่า",
        MaxStack = 9999,
    }),
    ING_FLOUR = table.freeze({
        Id = "ING_FLOUR", Name = "Wheat Flour", TH = "แป้งสาลี", Rarity = "Common",
        Emoji = "", Icon = "rbxassetid://101231147867068", Accent = Color3.fromRGB(236, 214, 170), Forage = true, ForageZone = 0,
        Desc = "Baking flour bought at the farm shop. Cook at the kitchen pot or sell at the Forage Buyer.",
        DescTH = "แป้งสาลีสำหรับทำอาหาร ซื้อจากร้านฟาร์ม ใช้ทำอาหารที่หม้อต้ม หรือขายที่ร้านรับซื้อของป่า",
        MaxStack = 9999,
    }),
    ING_MILK = table.freeze({
        Id = "ING_MILK", Name = "Fresh Milk", TH = "นมสด", Rarity = "Common",
        Emoji = "", Icon = "rbxassetid://117875871443988", Accent = Color3.fromRGB(236, 244, 255), Forage = true, ForageZone = 0,
        Desc = "Fresh milk bought at the farm shop. Cook at the kitchen pot or sell at the Forage Buyer.",
        DescTH = "นมสดสำหรับทำอาหาร ซื้อจากร้านฟาร์ม ใช้ทำอาหารที่หม้อต้ม หรือขายที่ร้านรับซื้อของป่า",
        MaxStack = 9999,
    }),
}

-- [Cooking 2026-12-19] อาหารที่ทำจากครัว F001-F030 (Cooked) + อาหารเสีย FAILED_DISH_T1..T4 (FailedDish, ขายทิ้งได้อย่างเดียว)
-- เก็บใน Economy.Materials เหมือนวัตถุดิบ => โผล่ในกระเป๋าแท็บ "วัตถุดิบ" และถูกบันทึกผ่าน PigDataStore อัตโนมัติ
do
    local okRecipe, RecipeConfig = pcall(require, script.Parent:WaitForChild("RecipeConfig"))
    if okRecipe and type(RecipeConfig) == "table" then
        local any = Materials :: any
        for _, id in ipairs(RecipeConfig.Order) do
            local r = RecipeConfig.Recipes[id]
            local tier = RecipeConfig.TierInfo[r.Tier]
            any[id] = table.freeze({
                Id = id, Name = r.Name, TH = r.TH, Rarity = tier.Rarity,
                Emoji = "", Icon = r.Icon, Accent = tier.Accent, Cooked = true, Tier = r.Tier,
                Desc = ("Home-cooked dish (%s). Feed it to your pigs."):format(tier.EN),
                DescTH = ("อาหารทำเองจากครัวในฟาร์ม (ระดับ%s) ใช้ป้อนหมู"):format(tier.TH),
                MaxStack = 9999,
            })
        end
        for _, id in ipairs(RecipeConfig.FailedOrder) do
            local f = RecipeConfig.FailedDishes[id]
            any[id] = table.freeze({
                Id = id, Name = f.Name, TH = f.TH, Rarity = "Failed",
                Emoji = "", Icon = f.Icon, Accent = Color3.fromRGB(120, 96, 84), FailedDish = true, Tier = f.Tier,
                Desc = ("A failed dish. Can only be sold at your kitchen (%d coins)."):format(f.SellPrice),
                DescTH = ("อาหารที่ทำพลาด ขายทิ้งได้อย่างเดียวที่ครัว (%d เหรียญ)"):format(f.SellPrice),
                MaxStack = 9999,
            })
        end
    end
end

return table.freeze(Materials)
