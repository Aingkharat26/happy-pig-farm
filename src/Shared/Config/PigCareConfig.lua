return table.freeze({
    Decay=table.freeze({Hunger=10,Thirst=12,Cleanliness=3.5,Happiness=1}), -- [HappinessTuning 2026-12-14] Happiness 3 -> 1 ต่อนาที (ลดช้าลง 3 เท่า)
    Threshold=table.freeze({Hunger=78,Thirst=76,Cleanliness=55,Happiness=50}),
    Critical=15, PetGain=25, PetCooldown=60, -- [HappinessTuning 2026-12-14] ลูบหัว PetGain 10 -> 25
    Tick=.25, DecayInterval=2,
    InteractionDistance=14, QueueTimeout=48, RetryDelay=2.5, StudioMultiplier=60,
    Food=table.freeze({Capacity=100,Refill=45,Units=10,Gain=25,Stat="Hunger",Action="Eating",Part="FoodCompartment"}),
    Water=table.freeze({Capacity=100,Refill=50,Units=10,Gain=30,Stat="Thirst",Action="Drinking",Part="DrinkingWaterCompartment"}),
    -- [Feeding Queue 2026-12-08] เมนูอาหาร 10 ชนิด (ใช้ร่วมกันทั้ง Server/Client)
    -- 1 ถุง = อาหาร 1 มื้อของหมู 1 ตัว | WeightGainKg = น้ำหนักพื้นฐานก่อนคูณตัวคูณความหายาก
    -- ItemId = ไอเทมใน ItemRegistry (ซื้อที่ร้านลิลี่ / เก็บในกระเป๋า) | LegacyItemIds = ไอเทมเก่าที่นับแทนกันได้
    FoodOrder=table.freeze({"RiceBran","FreshCabbage","SweetCorn","CrunchyCarrot","SweetPumpkin","RedApple","BakedSweetPotato","PremiumPellets","BlackTruffle","GoldenApple"}),
    -- [FoodHappiness 2026-12-14] Happiness = ความสุขที่หมูได้ต่อ 1 มื้อ (บวกเพิ่มตอนกินเสร็จใน FeedingManager, สูงสุด 100)
    FoodMenu=table.freeze({
        RiceBran=table.freeze({Id="RiceBran",ItemId="I016",NameTH="รำข้าว",NameEN="Rice Bran",WeightGainKg=0.5,Happiness=3,Price=10,Icon="rbxassetid://116612092545322",Color=Color3.fromRGB(214,176,112),PelletColor=Color3.fromRGB(236,204,140),Glow=false}),
        FreshCabbage=table.freeze({Id="FreshCabbage",ItemId="I017",NameTH="ผักกาดสด",NameEN="Fresh Cabbage",WeightGainKg=1.0,Happiness=5,Price=25,Icon="rbxassetid://81562672055198",Color=Color3.fromRGB(132,208,76),PelletColor=Color3.fromRGB(178,232,118),Glow=false}),
        SweetCorn=table.freeze({Id="SweetCorn",ItemId="I018",NameTH="ข้าวโพดหวาน",NameEN="Sweet Corn",WeightGainKg=2.0,Happiness=7,Price=60,Icon="rbxassetid://98195224758212",Color=Color3.fromRGB(255,206,54),PelletColor=Color3.fromRGB(255,228,96),Glow=false}),
        CrunchyCarrot=table.freeze({Id="CrunchyCarrot",ItemId="I019",NameTH="แครอทกรอบ",NameEN="Crunchy Carrot",WeightGainKg=3.5,Happiness=9,Price=120,Icon="rbxassetid://139748583687476",Color=Color3.fromRGB(246,132,40),PelletColor=Color3.fromRGB(252,168,72),Glow=false}),
        SweetPumpkin=table.freeze({Id="SweetPumpkin",ItemId="I020",NameTH="ฟักทองหวาน",NameEN="Sweet Pumpkin",WeightGainKg=5.5,Happiness=12,Price=220,Icon="rbxassetid://123364437032485",Color=Color3.fromRGB(232,118,28),PelletColor=Color3.fromRGB(248,170,60),Glow=false}),
        RedApple=table.freeze({Id="RedApple",ItemId="I021",NameTH="แอปเปิลแดง",NameEN="Red Apple",WeightGainKg=8.5,Happiness=15,Price=400,Icon="rbxassetid://129383148853807",Color=Color3.fromRGB(220,48,54),PelletColor=Color3.fromRGB(246,96,90),Glow=false}),
        BakedSweetPotato=table.freeze({Id="BakedSweetPotato",ItemId="I022",NameTH="มันเทศอบ",NameEN="Baked Sweet Potato",WeightGainKg=13.0,Happiness=18,Price=750,Icon="rbxassetid://74605278816729",Color=Color3.fromRGB(168,76,112),PelletColor=Color3.fromRGB(240,168,84),Glow=false}),
        PremiumPellets=table.freeze({Id="PremiumPellets",ItemId="I023",NameTH="อาหารเม็ดพรีเมียม",NameEN="Premium Pellets",WeightGainKg=20.0,Happiness=22,Price=1400,Icon="rbxassetid://103685868576906",Color=Color3.fromRGB(150,104,62),PelletColor=Color3.fromRGB(196,146,88),Glow=false}),
        BlackTruffle=table.freeze({Id="BlackTruffle",ItemId="I024",NameTH="เห็ดทรัฟเฟิล",NameEN="Black Truffle",WeightGainKg=32.0,Happiness=26,Price=2800,Icon="rbxassetid://108462796442675",Color=Color3.fromRGB(72,58,52),PelletColor=Color3.fromRGB(122,98,82),Glow=true}),
        GoldenApple=table.freeze({Id="GoldenApple",ItemId="I025",NameTH="แอปเปิลทองคำ",NameEN="Golden Apple",WeightGainKg=50.0,Happiness=30,Price=5500,Icon="rbxassetid://93874074628701",Color=Color3.fromRGB(255,206,48),PelletColor=Color3.fromRGB(255,236,128),Glow=true}),
    }),
    -- เกรดอาหารเก่า (FeedTiers) -> อาหารใหม่ (ไว้รองรับ client เก่าที่ยังส่ง tier id มา)
    LegacyTierToFood=table.freeze({Standard="RiceBran",Veggie="FreshCabbage",Honey="SweetCorn",Royal="BlackTruffle"}),
    -- [Feeding 2026-12-08] หน้าตาอาหารแต่ละชนิด (ท่าเท / ชิ้นอาหารที่ตก / กองอาหารในราง) — ใช้ทั้ง PigCareHUD (client) และ PigCareService (server)
    -- PourStyle: Scoop=ตักถังเท | Basket=ตะกร้าโยน | Place=ลังไม้วางเบา ๆ | Sparkle=กล่องกำมะหยี่เปิดวิบวับ | Golden=หล่นจากฟ้า + แสงทองระเบิด
    -- PieceShape: รูปทรงชิ้นอาหาร (สร้างใน ReplicatedStorage.Shared.Modules.FoodPieces) / TroughCount, TroughSize: กองอาหารในราง
    -- ตัวคูณขนาดชิ้นอาหาร (รางใหญ่ 8x3.7 stud ชิ้นเล็กจะมองไม่เห็น)
    FoodVisualScale=table.freeze({Trough=1.7,Pour=1.4}),
    FoodVisual=table.freeze({
        RiceBran=table.freeze({PourStyle="Scoop",PieceShape="Grain",PieceColor=Color3.fromRGB(214,176,112),PieceColor2=Color3.fromRGB(236,204,140),PieceSize=.32,PieceCount=30,TroughCount=16,TroughSize=.42}),
        FreshCabbage=table.freeze({PourStyle="Basket",PieceShape="Leaf",PieceColor=Color3.fromRGB(118,196,84),PieceColor2=Color3.fromRGB(186,236,146),PieceSize=1.0,PieceCount=9,TroughCount=6,TroughSize=1.1}),
        SweetCorn=table.freeze({PourStyle="Basket",PieceShape="Cob",PieceColor=Color3.fromRGB(250,210,60),PieceColor2=Color3.fromRGB(110,170,70),PieceSize=1.0,PieceCount=8,TroughCount=6,TroughSize=1.0}),
        CrunchyCarrot=table.freeze({PourStyle="Basket",PieceShape="Carrot",PieceColor=Color3.fromRGB(245,128,38),PieceColor2=Color3.fromRGB(80,170,60),PieceSize=.95,PieceCount=9,TroughCount=7,TroughSize=.95}),
        SweetPumpkin=table.freeze({PourStyle="Place",PieceShape="Pumpkin",PieceColor=Color3.fromRGB(240,138,40),PieceColor2=Color3.fromRGB(104,78,40),PieceSize=1.1,PieceCount=3,TroughCount=3,TroughSize=1.25}),
        RedApple=table.freeze({PourStyle="Place",PieceShape="Apple",PieceColor=Color3.fromRGB(212,38,44),PieceColor2=Color3.fromRGB(90,60,30),PieceSize=.8,PieceCount=5,TroughCount=6,TroughSize=.8}),
        BakedSweetPotato=table.freeze({PourStyle="Place",PieceShape="SweetPotato",PieceColor=Color3.fromRGB(150,78,72),PieceColor2=Color3.fromRGB(244,170,80),PieceSize=.95,PieceCount=5,TroughCount=5,TroughSize=1.0}),
        PremiumPellets=table.freeze({PourStyle="Scoop",PieceShape="Pellet",PieceColor=Color3.fromRGB(196,122,58),PieceColor2=Color3.fromRGB(120,200,255),PieceSize=.34,PieceCount=34,TroughCount=18,TroughSize=.44,Sparkle=true}),
        BlackTruffle=table.freeze({PourStyle="Sparkle",PieceShape="Truffle",PieceColor=Color3.fromRGB(52,40,34),PieceColor2=Color3.fromRGB(200,150,255),PieceSize=.55,PieceCount=7,TroughCount=7,TroughSize=.62,Sparkle=true}),
        GoldenApple=table.freeze({PourStyle="Golden",PieceShape="GoldenApple",PieceColor=Color3.fromRGB(255,204,58),PieceColor2=Color3.fromRGB(255,242,160),PieceSize=.85,PieceCount=5,TroughCount=5,TroughSize=.9,Sparkle=true,Glow=true}),
    }),
    FeedOrder=table.freeze({"Standard","Veggie","Honey","Royal"}),
    FeedTiers=table.freeze({
        Standard=table.freeze({
            Id="Standard", NameTH="อาหารข้าวโพดธรรมดา", NameEN="Standard Grain",
            DescTH="น้ำหนัก +0.5 kg/มื้อ • ใช้ถุงอาหารหรือ 25 เหรียญ", DescEN="+0.5 kg/meal • Uses feed bag or 25 coins",
            Icon="rbxassetid://121562550269211",
            Cost=25, UsesFeedBag=true, Refill=45, WeightBonus=0.5, WeightMultText="×1.0", GrowthBoost=10, Happiness=2,
            Color=Color3.fromRGB(240,188,62), PelletColor=Color3.fromRGB(248,206,74), Glow=false,
        }),
        Veggie=table.freeze({
            Id="Veggie", NameTH="ผักสดออร์แกนิก", NameEN="Organic Veggie Mix",
            DescTH="น้ำหนัก +1.5 kg/มื้อ (×1.5) • โตไวขึ้น!", DescEN="+1.5 kg/meal (×1.5) • Faster growth!",
            Icon="rbxassetid://137747403597869",
            Cost=60, UsesFeedBag=false, Refill=55, WeightBonus=1.5, WeightMultText="×1.5", GrowthBoost=35, Happiness=5,
            Color=Color3.fromRGB(242,148,58), PelletColor=Color3.fromRGB(132,208,76), Glow=false,
        }),
        Honey=table.freeze({
            Id="Honey", NameTH="ข้าวโพดน้ำผึ้งพรีเมียม", NameEN="Honey Corn Premium",
            DescTH="น้ำหนัก +3.0 kg/มื้อ (×2.2) • หมูอารมณ์ดี!", DescEN="+3.0 kg/meal (×2.2) • Happy boost!",
            Icon="rbxassetid://118818092819349",
            Cost=140, UsesFeedBag=false, Refill=75, WeightBonus=3.0, WeightMultText="×2.2", GrowthBoost=75, Happiness=10,
            Color=Color3.fromRGB(255,192,36), PelletColor=Color3.fromRGB(255,222,86), Glow=false,
        }),
        Royal=table.freeze({
            Id="Royal", NameTH="ทรัฟเฟิลจักรพรรดิ", NameEN="Royal Truffle Feast",
            DescTH="น้ำหนัก +6.0 kg/มื้อ (×3.5) • เต็มรางทันที!", DescEN="+6.0 kg/meal (×3.5) • Instant full!",
            Icon="rbxassetid://136849810958279",
            Cost=280, UsesFeedBag=false, Refill=100, WeightBonus=6.0, WeightMultText="×3.5", GrowthBoost=140, Happiness=18,
            Color=Color3.fromRGB(255,214,68), PelletColor=Color3.fromRGB(255,240,136), Glow=true,
        }),
    }),
})
