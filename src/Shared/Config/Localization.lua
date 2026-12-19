--!strict
--[[
    ============================================================
    HAPPY PIG FARM — MASTER LOCALIZATION (TH / EN)
    ============================================================
    แก้ไขคำแปลทั้งหมดในเกมได้ที่ไฟล์นี้ไฟล์เดียว!
    Edit all in-game Thai & English translations in this file.
]]

local Localization = {}

Localization.DefaultLanguage = "th"

Localization.Strings = {
    -- === LOADING SCREEN ===
    GameTitle = { th = "แฮปปี้พิกฟาร์ม", en = "HAPPY PIG FARM" },
    GameSubtitle = { th = "หุบเขาฟาร์มหมูแสนสุข & นินจาหมู", en = "Cozy Pig Valley & Ninja Hog Adventure" },
    LoadingPreparing = { th = "กำลังจัดเตรียมฟาร์มและหมู่บ้าน...", en = "Preparing your farm and village..." },
    LoadingPigs = { th = "กำลังปลุกน้องหมูในคอก...", en = "Waking up the pigs in the barn..." },
    LoadingPlaza = { th = "กำลังเปิดลานกิจกรรมและร้านค้า...", en = "Opening Community Plaza & shops..." },
    LoadingReady = { th = "พร้อมเข้าสู่ฟาร์มแล้ว!", en = "Ready to enter the valley!" },
    ChooseLanguage = { th = "เลือกภาษา / Choose Language", en = "Choose Language / เลือกภาษา" },
    EnterGame = { th = "เข้าสู่เกมเลย!", en = "Enter Farm!" },
    Tip1 = { th = "เคล็ดลับ: หมูที่หิวหรือสกปรกอาจป่วย (หน้าเขียว) ใช้ยารักษาได้ทันที!", en = "Tip: Hungry or dirty pigs can get sick (green face) — cure them with Medicine!" },
    Tip2 = { th = "เคล็ดลับ: ผสมพันธุ์หมูตัวผู้และตัวเมียเพื่อลุ้นปลดล็อกสายพันธุ์แรร์ & หมูนินจา!", en = "Tip: Breed male & female pigs for a chance to unlock rare breeds & Ninja Hog!" },
    Tip3 = { th = "เคล็ดลับ: เยี่ยมฟาร์มเพื่อนเพื่อช่วยเลี้ยงหมู หรือรวมทีมปาร์ตี้ล่า World Boss รับโบนัสสุดคุ้ม!", en = "Tip: Visit friends' farms to help care for pigs, or join a Party & World Boss raid!" },
    Tip4 = { th = "เคล็ดลับ: จัดทีมหมู 3 ตัวลุยดันเจี้ยนสู้แม่มดเพื่อรับโพชันและไอเทมหายาก!", en = "Tip: Form a 3-pig team in Adventure Dungeon to defeat the Witch for rare loot!" },

    -- === TOP BAR HUD ===
    Coins = { th = "เหรียญ", en = "Coins" },
    FarmLv = { th = "ฟาร์ม Lv.%d", en = "Farm Lv.%d" },
    PigsCount = { th = "หมู %d/%d", en = "Pigs %d/%d" },
    NavMyFarm = { th = "ฟาร์มฉัน", en = "My Farm" },
    NavPlaza = { th = "ลานกลาง", en = "Plaza" },
    NavUpgrade = { th = "ขยายฟาร์ม", en = "Upgrade" },
    NavPigdex = { th = "สมุดหมู", en = "Pigdex" },
    NavSocial = { th = "เพื่อน", en = "Friends" },
    NavAdventure = { th = "ผจญภัย", en = "Adventure" },
    NavShop = { th = "ร้านค้า", en = "Shop" },
    NavExpedition = { th = "สำรวจ", en = "Expedition" },
    NavGacha = { th = "กาชา/เทศกาล", en = "Festival" },
    NavShop = { th = "ร้านค้า", en = "Shop" },
    LangToggle = { th = "TH", en = "EN" },

    -- === FARM EXPANSION & FACTORY (2.1) ===
    UpgradeTitle = { th = "ขยายฟาร์มและโรงเรือน", en = "Farm & Barn Expansion" },
    TabFarmUpgrade = { th = "ขยายฟาร์ม", en = "Farm Expansion" },
    TabFactory = { th = "โรงงานแปรรูป", en = "Processing Factory" },
    RoadmapTitle = { th = "เส้นทางการขยายฟาร์ม (Lv.1 – Lv.5)", en = "Farm Expansion Tiers (Lv.1 – Lv.5)" },
    LastPig = { th = "ต้องมีหมูเหลืออย่างน้อย 1 ตัวในฟาร์ม!", en = "You must keep at least 1 pig on your farm!" },
    NotAdult = { th = "ต้องเป็นหมูโตเต็มวัย (Adult) เท่านั้น!", en = "Only Adult pigs can be processed!" },
    CurrentLevel = { th = "ระดับปัจจุบัน: Lv.%d", en = "Current Level: Lv.%d" },
    NextLevel = { th = "ระดับถัดไป: Lv.%d", en = "Next Level: Lv.%d" },
    MaxLevelReached = { th = "ฟาร์มของคุณอัปเกรดสูงสุดแล้ว!", en = "Your farm is at Maximum Level!" },
    CapacityLabel = { th = "ความจุคอกหมู: %d ตัว", en = "Pig Capacity: %d pigs" },
    BonusIncomeLabel = { th = "โบนัสราคาขายโรงงาน: +%d%%", en = "Factory Sale Bonus: +%d%%" },
    UpgradeButton = { th = "อัปเกรด (%d เหรียญ)", en = "Upgrade (%d Coins)" },
    UpgradeSuccess = { th = "ขยายฟาร์มสำเร็จ! ความจุเพิ่มเป็น %d ตัว", en = "Farm upgraded! Capacity is now %d pigs." },
    FactoryTitle = { th = "โรงงานแปรรูปฟาร์ม", en = "Farm Processing Factory" },
    FactorySubtitle = { th = "ส่งหมูโตเต็มวัยเข้าแปรรูปเพื่อรับเหรียญโบนัส +25%", en = "Process adult pigs for +25% bonus Coins!" },
    FactoryNoAdults = { th = "ยังไม่มีหมูโตเต็มวัย (Adult) พร้อมส่งโรงงาน", en = "No Adult pigs ready for processing." },
    FactoryProcessBtn = { th = "แปรรูป (+%d)", en = "Process (+%d)" },
    FactoryProcessed = { th = "แปรรูป %s สำเร็จ! รับ +%d เหรียญ", en = "Processed %s! Earned +%d Coins." },
    FactoryPrompt = { th = "เปิดโรงงานแปรรูป", en = "Open Processing Factory" },
    FactoryUpgradeSuccess = { th = "อัปเกรดโรงงานสำเร็จ! โบนัสราคาขายเพิ่มเป็น +%d%%", en = "Factory upgraded! Sale bonus is now +%d%%." },
    FactoryMaxLevelReached = { th = "โรงงานของคุณอัปเกรดสูงสุดแล้ว!", en = "Your factory is at Maximum Level!" },
    SickStatus = { th = "ป่วย (ติดเชื้อ!)", en = "Sick (Infected!)" },
    PoisonedStatus = { th = "โดนวางยาพิษ! (ราคาขาย -40%)", en = "Poisoned! (-40% Sale)" },
    CureSuccess = { th = "รักษาหมูหายดีแล้ว!", en = "Pig cured!" },
    GrowthPotionUsed = { th = "ใช้โพชันเร่งโตสำเร็จ! หมูโตไวขึ้นมาก!", en = "Growth Potion used! Pig grew rapidly!" },
    GrowthPotionInstantUsed = { th = "ใช้โพชั่นเร่งโต ระดับ 4 สำเร็จ! น้องหมูโตเต็มวัย (Adult) ทันที!", en = "Growth Potion Lv.4 used! Pig instantly reached Adult!" },
    LaborPotionUsed = { th = "ใช้น้ำยาเร่งคลอดสำเร็จ! เวลาตั้งท้องลดลงแล้ว!", en = "Labor Potion used! Pregnancy time reduced!" },
    LaborPotionBirthUsed = { th = "ใช้น้ำยาเร่งคลอดสำเร็จ! แม่หมูพร้อมคลอดแล้ว กดที่หมูเพื่อคลอด!", en = "Labor Potion used! She's ready to give birth - tap the pig!" }, -- [PlayerBirth 2026-12-19]
    -- [PlayerBirth 2026-12-19] ผู้เล่นกดคลอดเอง
    BirthAction = { th = "คลอดลูกหมู", en = "Give Birth" },
    BirthReadyHint = { th = "พร้อมคลอด! กดที่หมู", en = "Ready to give birth! Tap the pig" },
    BirthNotReady = { th = "แม่หมูยังไม่ครบกำหนดคลอด", en = "She isn't ready to give birth yet." },
    BirthFarmFull = { th = "ฟาร์มเต็ม! ย้ายหมูเข้าโกดังก่อน แล้วกดคลอดอีกครั้ง", en = "Farm is full! Move a pig to storage, then try again." },
    NotPregnant = { th = "หมูตัวนี้ไม่ได้กำลังตั้งท้อง (ใช้กับแม่หมูที่ตั้งท้องเท่านั้น)", en = "This pig is not currently pregnant." },
    RecoveryPotionUsed = { th = "ใช้น้ำยาบำรุงสำเร็จ! เวลาพักฟื้นหลังผสมลดลงแล้ว!", en = "Recovery Potion used! Breeding cooldown reduced!" },
    RecoveryInstantUsed = { th = "ใช้น้ำยาบำรุง Lv.4 สำเร็จ! พร้อมผสมพันธุ์ใหม่ทันที!", en = "Recovery Potion Lv.4 used! Ready to breed immediately!" },
    RecoveryAlreadyUsed = { th = "หมูตัวนี้ใช้น้ำยาบำรุง Lv.1–3 ไปแล้ว (ใช้ได้ 1 ครั้งต่อตัวเท่านั้น!)", en = "This pig already used a Recovery Potion Lv.1–3 (1 use per pig)!" },
    NoBreedCooldown = { th = "หมูตัวนี้ไม่ได้ติดเวลาพักฟื้นหลังผสมพันธุ์", en = "This pig is not on breeding cooldown." },
    LaborPotion = { th = "เร่งคลอด", en = "Speed Birth" },
    RecoveryPotion = { th = "ยาบำรุง", en = "Recovery" },
    TutorialLocked = { th = "ไอเทม/หมูนี้ถูกล็อกไว้สำหรับภารกิจฝึกสอน Farmer Ben", en = "Locked during Farmer Ben's Beginner Tutorial." },
    NoGeneVial = { th = "ไม่มีขวดยีนชนิดนี้ในกระเป๋า!", en = "You don't own that Gene Vial!" },
    InvalidGene = { th = "ขวดยีนไม่ถูกต้อง", en = "Invalid Gene Vial." },

    -- === LEADERBOARD & TELEMETRY (P5) ===
    NavLeaderboard = { th = "อันดับ", en = "Ranks" },
    LeaderboardTitle = { th = "ตารางอันดับทุกสายผู้เล่น (Leaderboard)", en = "Multi-Playstyle Leaderboards" },
    LeaderboardRefresh = { th = "รีเฟรช", en = "Refresh" },
    LeaderboardNoData = { th = "ยังไม่มีข้อมูลอันดับในหมวดนี้ (ลองเล่นเพื่อขึ้นอันดับ 1 เลย!)", en = "No leaderboard entries yet — be the first #1!" },
    LeaderboardYourRank = { th = "อันดับของคุณ: %s  •  คะแนน %s", en = "Your Rank: %s  •  Score %s" },
    LeaderboardUnranked = { th = "ยังไม่ติดอันดับ", en = "Unranked" },
    AdminBalanceReport = { th = "ดูสมดุลจากข้อมูลเล่นจริง", en = "Live Balance Telemetry" },
    PigdexTitle = { th = "สมุดหมู (Pig Album & สูตรลับ)", en = "Pig Album & Secret Recipes" },
    PigdexProgress = { th = "ค้นพบสายพันธุ์แล้ว %d / %d สายพันธุ์", en = "Discovered %d / %d Breeds" },
    PigdexTabAlbum = { th = "สมุดสะสม (%d)", en = "Pig Album (%d)" },
    PigdexTabRecipes = { th = "สูตรผสมลับ (%d)", en = "Secret Recipes (%d)" },
    PigdexMilestoneClaim = { th = "รับรางวัล", en = "Claim" },
    PigdexMilestoneDone = { th = "✓ รับแล้ว", en = "✓ Claimed" },
    PigdexMilestoneClaimed = { th = "รับรางวัลสมุดหมูแล้ว! +%d เหรียญ", en = "Album milestone claimed! +%d Coins" },
    LockedBreed = { th = "??? (ยังไม่ค้นพบ)", en = "??? (Undiscovered)" },
    BreedRarityCommon = { th = "ทั่วไป ★", en = "Common ★" },
    BreedRarityUncommon = { th = "ไม่ธรรมดา ★★", en = "Uncommon ★★" },
    BreedRarityRare = { th = "หายาก ★★★", en = "Rare ★★★" },
    BreedRarityEpic = { th = "เอปิก ★★★★", en = "Epic ★★★★" },
    BreedRarityLegendary = { th = "ตำนาน ★★★★★", en = "Legendary ★★★★★" },
    BreedRaritySpecial = { th = "พิเศษ ★★★★★", en = "Special ★★★★★" }, -- [SP001 2026-12-09] เดิมมี (นินจา)/(Ninja)
    NinjaHogTag = { th = "สกิลพิเศษ: ดาวกระจายนินจา (คริ +40% ในดันเจี้ยน)", en = "Special Skill: Ninja Shuriken (+40% Crit in Dungeon)" },

    -- === SOCIAL, HELP & PRANK (2.3) ===
    SocialTitle = { th = "เพื่อน • เยี่ยมฟาร์ม & ปาร์ตี้ล่าบอส", en = "Friends, Party & World Boss" },
    TabPlayers = { th = "ผู้เล่นในเซิร์ฟ", en = "Players" },
    TabRevenge = { th = "ประวัติการช่วยเหลือ", en = "Helpful Visits Log" },
    HelpCheerBtn = { th = "ให้กำลังใจ (+35)", en = "Cheer Pig (+35)" },
    SocialHelpCheerOk = { th = "ลูบหัวให้กำลังใจหมูฟาร์ม %s แล้ว! รับ +%d เหรียญ", en = "Cheered %s's pig! Earned +%d Coins." },
    PeacefulDisabled = { th = "โหมดสงบเปิดอยู่ — ปิดระบบแกล้งและขโมยชั่วคราว", en = "Peaceful Mode active — stealing & pranks are disabled." },
    VisitFarm = { th = "เยี่ยมฟาร์ม", en = "Visit" },
    YourOwnFarm = { th = "ฟาร์มของคุณ", en = "Your Farm" },
    VisitingBanner = { th = "กำลังเยี่ยมฟาร์มของ %s (ฟาร์ม %d)", en = "Visiting %s's Farm (Farm %d)" },
    HelpFeedBtn = { th = "ช่วยให้อาหาร (+40)", en = "Help Feed (+40)" },
    HelpCureBtn = { th = "ช่วยรักษาหมู (+60)", en = "Help Cure (+60)" },
    PrankPoisonBtn = { th = "วางยาพิษหมู", en = "Poison Pig" },
    PrankStealBtn = { th = "แอบขโมยเหรียญ", en = "Steal Coins" },
    BackHomeBtn = { th = "กลับฟาร์มฉัน", en = "My Farm" },
    RevengeBtn = { th = "แก้แค้น!", en = "Revenge!" },
    NoOtherPlayers = { th = "ยังไม่มีผู้เล่นอื่นในเซิร์ฟเวอร์นี้ (ชวนเพื่อนมาเล่นได้เลย!)", en = "No other players in this server yet. Invite friends!" },
    NoLogsYet = { th = "ยังไม่มีประวัติการช่วยเหลือเพื่อนในตอนนี้", en = "No helpful visit history yet." },
    SocialHelpFeedOk = { th = "ช่วยให้อาหารฟาร์ม %s แล้ว! รับ +%d เหรียญ", en = "Helped feed %s's farm! Earned +%d Coins." },
    SocialHelpCureOk = { th = "ช่วยรักษาหมูให้ %s แล้ว! รับ +%d เหรียญ", en = "Cured %s's sick pig! Earned +%d Coins." },
    SocialNoSickPig = { th = "ฟาร์มนี้ไม่มีหมูป่วยให้รักษา", en = "No sick pigs to cure on this farm." },
    SocialPoisonOk = { th = "แอบวางยาพิษหมูของ %s สำเร็จ! ฮ่าๆ", en = "Poisoned %s's pig! Hehehe" },
    SocialNeedPoison = { th = "ต้องซื้อ 'ยาพิษแกล้งเพื่อน' ที่ร้านลิลี่ก่อน!", en = "Buy 'Prank Poison Vial' at Lily's Shop first!" },
    SocialStealOk = { th = "ขโมยเหรียญจากฟาร์ม %s ได้ +%d เหรียญ!", en = "Stole +%d Coins from %s's farm!" },
    SocialCooldown = { th = "รอคูลดาวน์อีก %d วินาที", en = "Cooldown: wait %d seconds." },
    SocialAlertPoisoned = { th = "%s แอบมาวางยาพิษหมู! (น้ำหนักลด & ขายถูกลง -40% จนกว่าจะรักษา)", en = "%s poisoned your pig! (Weight dropped & -40% sale value until cured)" },
    SocialAlertStolen = { th = "%s แอบมาขโมยเหรียญ %d เหรียญจากฟาร์มคุณ!", en = "%s stole %d Coins from your farm!" },
    SocialAlertHelped = { th = "%s เข้ามาช่วยดูแลฟาร์มให้คุณ!", en = "%s helped take care of your farm!" },

    -- === FESTIVAL GACHA & SHOP (2.3) ===
    GachaTitle = { th = "เทศกาลกล่องสุ่มหมูพิเศษ", en = "Festival Mystery Pig Gacha" },
    GachaSubtitle = { th = "ลุ้นรับหมูชมพู (Common) และ 'หมูนินจา (Epic)' สุดเท่!", en = "Roll for Common Pink Pig & Epic Ninja Hog!" },
    GachaRates = { th = "โอกาสออก: Common (หมูชมพู) 80% • Epic (หมูนินจา) 20%", en = "Rates: Common (Pink Pig) 80% • Epic (Ninja Hog) 20%" },
    GachaRoll1 = { th = "สุ่ม 1 ครั้ง (350 เหรียญ)", en = "Roll 1x (350 Coins)" },
    GachaUseBox = { th = "เปิดกล่องที่มี (%d)", en = "Open Box (%d)" },
    GachaWon = { th = "ยินดีด้วย! คุณได้รับ: %s (%s)!", en = "Congrats! You got: %s (%s)!" },
    GachaPrompt = { th = "เปิดเทศกาลกล่องสุ่มหมู", en = "Open Festival Pig Gacha" },

    -- === ADVENTURE / DUNGEON (2.4) ===
    AdventureTitle = { th = "โหมดผจญภัยดันเจี้ยน (Adventure)", en = "Adventure Dungeon Battle" },
    AdventureSubtitle = { th = "จัดทีมหมูสูงสุด 3 ตัว ออกสู้มอนสเตอร์และแม่มดเพื่อล่าไอเทมหายาก!", en = "Form a team of up to 3 pigs to battle monsters & witches for rare loot!" },
    AdventurePrompt = { th = "เข้าสู่ดันเจี้ยนผจญภัย", en = "Enter Adventure Dungeon" },
    SelectTeam = { th = "เลือกทีมหมู (%d / 3)", en = "Select Pig Team (%d / 3)" },
    SelectStage = { th = "เลือกด่านผจญภัย", en = "Select Dungeon Stage" },
    StartBattle = { th = "เริ่มต่อสู้!", en = "Start Battle!" },
    TeamPower = { th = "พลังทีมรวม: %d", en = "Team Power: %d" },
    EnemyPower = { th = "พลังศัตรู: %d", en = "Enemy Power: %d" },
    BattleVictory = { th = "ชนะแล้ว! รับ +%d เหรียญ%s", en = "Victory! Earned +%d Coins%s" },
    BattleDefeat = { th = "พ่ายแพ้! ลองเลี้ยงหมูให้โตหรือหาหมูแรร์เพิ่มพลังทีมนะ", en = "Defeat! Grow your pigs or bring rarer breeds to boost power." },
    BattleNeedTeam = { th = "กรุณาเลือกหมูอย่างน้อย 1 ตัวก่อนเริ่มต่อสู้", en = "Select at least 1 pig before starting battle." },
    BattleCooldown = { th = "ทีมหมูกำลังพักเหนื่อย รออีก %d วินาที", en = "Your pig team is resting. Wait %d seconds." },
   -- [EconomyBalance 2026-12-13]
    AdventureDailyLimit = { th = "วันนี้ผจญภัยครบ %d รอบแล้ว กลับมาใหม่พรุ่งนี้นะ!", en = "You've used all %d adventure runs today. Come back tomorrow!" },
    InStorage = { th = "หมูตัวนี้อยู่ในโกดัง นำออกมาก่อนจึงจะใช้ได้", en = "This pig is in storage. Withdraw it first." },
    SocialDailyCapReached = { th = "ช่วยเพื่อนสำเร็จ! แต่วันนี้รับเหรียญจากการช่วยเพื่อนครบ %d แล้ว (ไม่ได้เหรียญเพิ่ม)", en = "Helped! You've reached today's %d-coin limit for helping friends (no coins this time)." },
    Stage1Name = { th = "1. ป่ากระซิบ (สไลม์ & ก๊อบลิน)", en = "1. Whispering Woods (Slime & Goblin)" },
    Stage2Name = { th = "2. สวนผลไม้ต้องสาป (หุ่นไล่กา & ค้างคาว)", en = "2. Haunted Orchard (Scarecrow & Bats)" },
    Stage3Name = { th = "3. หนองน้ำพิษ (ยักษ์โคลน & คางคกพิษ)", en = "3. Cursed Swamp (Swamp Ogre & Venom Toad)" },
    Stage4Name = { th = "4. หอคอยแม่มด (บอสแม่มดดำ)", en = "4. Witch's Tower (Grand Dark Witch)" },

    -- === COMMON / ERRORS ===
    Close = { th = "ปิด", en = "Close" },
    Insufficient = { th = "เหรียญไม่พอ!", en = "Not enough coins!" },
    FarmFull = { th = "คอกหมูเต็มแล้ว! ลองขยายฟาร์มดูนะ", en = "Farm is full! Try upgrading your farm." },
    StorageFull = { th = "คลังเก็บหมูเต็มแล้ว! กดขยายคลังเพิ่มได้", en = "Pig Storage is full! Expand your storage." },
    -- [GiftSystem 2026-12-13]
    ItemStackFull = { th = "ไอเทมชนิดนี้ในกระเป๋าเต็มแล้ว ใช้ก่อนแล้วค่อยเปิดกล่อง", en = "Your bag is full of this item. Use some, then open the gift." },
    MailOpenGift = { th = "🎁 เปิดกล่อง", en = "🎁 Open Gift" },
    GiftSelf = { th = "ส่งของขวัญให้ตัวเองไม่ได้", en = "You can't gift yourself." },
    GiftAlreadyOwned = { th = "ผู้เล่นคนนี้มี Pass นี้อยู่แล้ว", en = "This player already owns this pass." },
    NotFound = { th = "ไม่พบผู้เล่นชื่อนี้", en = "Player not found." },
    LimitedNotAllowed = { th = "หมูระดับ Limited ไม่สามารถนำไปแปรรูปได้!", en = "Limited pigs cannot be processed!" },
    Unavailable = { th = "ยังไม่พร้อมใช้งานในขณะนี้", en = "Currently unavailable." },
    LastPig = { th = "ต้องมีหมูเหลืออย่างน้อย 1 ตัวในฟาร์ม!", en = "You must keep at least 1 pig on your farm!" },
    NotAdult = { th = "ต้องเป็นหมูโตเต็มวัย (Adult) เท่านั้น!", en = "Only Adult pigs can be processed!" },
    Wait = { th = "กรุณารอสักครู่", en = "Please wait a moment." },
    UsePotion = { th = "ใช้โพชันเร่งโต", en = "Use Growth Potion" },
    UseMedicine = { th = "ใช้ยารักษา", en = "Use Medicine" },

    -- === REWARDS, CODES & ADMIN ===
    NavRewards = { th = "กรอกโค้ด", en = "Codes" },
    RewardsTitle = { th = "โค้ดแจกของฟรี", en = "Redeem Free Codes" },
    CodePlaceholder = { th = "พิมพ์โค้ดที่นี่ (เช่น WELCOME, NINJAHOG)", en = "Enter code here (e.g. WELCOME, NINJAHOG)" },
    RedeemBtn = { th = "แลกรับของ!", en = "Redeem!" },
    CodeSuccess = { th = "แลกโค้ดสำเร็จ! %s", en = "Code redeemed! %s" },
    CodeInvalid = { th = "ไม่พบโค้ดนี้ ลองตรวจสอบตัวสะกดอีกครั้ง", en = "Invalid code. Please check spelling." },
    CodeAlreadyUsed = { th = "คุณเคยใช้โค้ดนี้ไปแล้ว!", en = "You already redeemed this code!" },
    -- [AdminRedeemCodes 2026-12-18] admin-managed codes
    CodeExpired = { th = "โค้ดนี้หมดอายุแล้ว", en = "This code has expired." },
    CodeNotStarted = { th = "โค้ดนี้ยังไม่เปิดให้ใช้ ลองใหม่ภายหลังนะ", en = "This code is not active yet. Try again later!" },
    CodeUsedUp = { th = "โค้ดนี้ถูกใช้ครบจำนวนแล้ว", en = "This code has reached its maximum uses." },
    CodeDisabled = { th = "โค้ดนี้ถูกปิดใช้งานแล้ว", en = "This code has been disabled." },
    CodeRewardFailed = { th = "รับของไม่สำเร็จ (กระเป๋าอาจเต็ม) ลองใหม่อีกครั้ง", en = "Could not give the rewards (bag may be full). Please try again." },
    Wait = { th = "กรุณารอสักครู่...", en = "Please wait..." },
    CodeHint = { th = "พิมพ์โค้ดแล้วกด 'แลกรับของ!' เพื่อรับเหรียญและไอเทมเข้ากระเป๋าทันที", en = "Enter a promo code and click Redeem! to get free coins & items." },
    NavMail = { th = "จดหมาย", en = "Mail" },
    MailTitle = { th = "กล่องจดหมาย", en = "Mailbox" },
    MailEmpty = { th = "ยังไม่มีจดหมายใหม่ในกล่อง — เมื่อแอดมินแจกของหรือมีคนส่ง Pass ให้ จะแจ้งเตือนที่นี่!", en = "Your mailbox is empty! Admin gifts and gifted Passes will appear here." },
    MailClaim = { th = "รับของ", en = "Claim" },
    MailClaimed = { th = "✓ รับแล้ว", en = "✓ Claimed" },
    MailMarkRead = { th = "✓ รับทราบ", en = "✓ Read" },
    MailReadDone = { th = "✓ อ่านแล้ว", en = "✓ Read" },
    MailClaimAll = { th = "รับทั้งหมด", en = "Claim All" },
    MailClearRead = { th = "ล้างที่อ่านแล้ว", en = "Clear Read" },
    MailClaimedToast = { th = "รับของจากจดหมายเรียบร้อยแล้ว!", en = "Claimed reward from Mail!" },
    MailNewToast = { th = "มีจดหมายใหม่: %s", en = "New Mail: %s" },
    AdminTitle = { th = "แผงควบคุมแอดมิน (Admin Panel)", en = "Admin Control Panel (F2)" },
    AdminBtn = { th = "Admin", en = "Admin" },
    AdminTarget = { th = "ผู้เล่นเป้าหมาย:", en = "Target Player:" },
    AdminGrowAll = { th = "เร่งหมูทุกตัวโตเป็น Adult", en = "Grow All Pigs to Adult" },
    AdminFullCare = { th = "เติมพลัง & รักษาหมูทุกตัว", en = "Full Care & Cure All Pigs" },
    AdminInstantBirth = { th = "เร่งคลอดลูกหมูทันที (พร้อมรีเซ็ตคูลดาวน์ผสม)", en = "Instant Birth All (+ Reset Breed Cooldown)" },

    -- === CO-OP BREEDING BOOTH [CoopBooth 2026-12-15] ===
    BoothLocked = { th = "หมูตัวนี้ตั้งอยู่ที่ซุ้มยืมพ่อแม่พันธุ์ ปิดซุ้มก่อน", en = "This pig is in your Co-op Breeding Booth. Close the booth first." },

    -- === PIG LOCK [PigLock 2026-12-15] ===
    PigLocked = { th = "หมูตัวนี้ถูกล็อก ปลดล็อกก่อนขาย/แปรรูป", en = "This pig is locked. Unlock it before selling/processing." },
    PigLockedShort = { th = "ล็อกอยู่", en = "Locked" },
    PigLockOn = { th = "ล็อกหมูแล้ว ขาย/แปรรูปไม่ได้จนกว่าจะปลดล็อก", en = "Pig locked. It can't be sold or processed until unlocked." },
    PigLockOff = { th = "ปลดล็อกหมูแล้ว", en = "Pig unlocked." },

    -- === BIRTH REVEAL CARD [BirthReveal 2026-12-19] (banner = rarity name) ===
    BirthRevealRarityCommon = { th = "ธรรมดา", en = "COMMON" },
    BirthRevealRarityUncommon = { th = "ไม่ธรรมดา", en = "UNCOMMON" },
    BirthRevealRarityRare = { th = "หายาก", en = "RARE" },
    BirthRevealRarityEpic = { th = "เอปิก", en = "EPIC" },
    BirthRevealRarityLegendary = { th = "ตำนาน", en = "LEGENDARY" },
    BirthRevealRaritySpecial = { th = "พิเศษ", en = "SPECIAL" },
    BirthRevealRaritySecret = { th = "ลับสุดยอด", en = "SECRET" },
    BirthRevealOk = { th = "รับ", en = "OK" },

    -- === SECRET ASTRAL THUNDER PIG PASSIVE [SC001 2026-12-16] ===
    GoldenStruckToast = { th = "⚡ สายฟ้าทองผ่าลงบน %s! มูลค่าเพิ่มขึ้น +55%%", en = "⚡ Golden lightning struck %s! Sale value +55%%!" },
    GoldenStruckBadge = { th = "⚡ ต้องอัสนีทอง (+55%)", en = "⚡ Golden-Struck (+55%)" },
    SC001PassiveTag = { th = "สกิลติดตัว (วัยโตเต็มวัย): อัสนีประทานพร — ทุก 10 นาที • โอกาส 10% ติด +55% มูลค่า • และมีโอกาส 5% ติด Chain Strike ชิ่งสูงสุด 3 ตัว (+15% น้ำหนัก kg ซ้ำได้!)", en = "Passive (Adult): Divine Thunderstrike — Every 10m • 10% chance +55% value • 5% Chain Strike up to 3 pigs (+15% kg repeatable!)" },

    -- === SECRET NINE-TAIL FOX PIG PASSIVE [SC002 2026-12-16] ===
    FoxFireToast = { th = "🔥 [SECRET] สกิล Fox-Fire ทำงาน! ลูกไฟจิ้งจอกพุ่งล็อกเป้าหมายหมู %d ตัว!", en = "🔥 [SECRET] Fox-Fire triggered! Fox-Fire orbs locked onto %d pigs!" },
    FoxFireBadge = { th = "🔥 Fox-Fire (+%d%%)", en = "🔥 Fox-Fire (+%d%%)" },
    SC002PassiveTag = { th = "สกิลติดตัว (วัยโตเต็มวัย): Fox-Fire — ทุก 10 นาที • โอกาส 10% ยิงลูกไฟ 1 ดวง และต่อขั้นสอง 5% ยิง 3 ดวง (+35%–55% มูลค่า • วิ่ง +50% • ลดเวลาโต/ท้อง 20%)", en = "Passive (Adult): Fox-Fire — Every 10m • 10% chance 1 orb, +5% step 2 for 3 orbs (+35%–55% value • +50% speed • -20% grow/preg)" },
}

function Localization.GetLanguage(player: Player?): string
    if player then
        local lang = player:GetAttribute("PigUILanguage")
        if lang == "en" or lang == "th" then
            return lang
        end
    end
    return Localization.DefaultLanguage
end

function Localization.SetLanguage(player: Player, lang: string)
    if lang ~= "th" and lang ~= "en" then
        lang = Localization.DefaultLanguage
    end
    player:SetAttribute("PigUILanguage", lang)
end

function Localization.Get(key: string, lang: string?): string
    local entry = Localization.Strings[key]
    if not entry then
        return key
    end
    local resolved = if lang == "en" then "en" else "th"
    return entry[resolved] or entry.th or entry.en or key
end

function Localization.Format(key: string, lang: string?, ...: any): string
    local template = Localization.Get(key, lang)
    local ok, formatted = pcall(string.format, template, ...)
    return if ok then formatted else template
end

return Localization
