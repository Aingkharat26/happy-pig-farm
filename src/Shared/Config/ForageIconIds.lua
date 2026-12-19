--!strict
-- [Forage 2026-12-19] ForageIconIds
-- ไอคอนทั้งหมดในไฟล์นี้เป็นรูปของเจ้าของเกม (6 ชีตที่ส่งมา 2026-12-19) ไม่ได้วาด/เจนใหม่
-- ตัดพื้นหลังออกด้วย tools/cut_forage_owner_icons.py แล้ว pixelfix (tools/pixelfix_alpha_bleed.py) ก่อนอัปโหลด
-- Ingredients = วัตถุดิบ ING_* 16 ชนิด (ค่าเดียวกับ MaterialRegistry.Icon)
-- Foods = เมนูอาหาร F001-F030 สำหรับ chunk 2 (หม้อทำอาหาร / RecipeConfig) ยังไม่มีระบบไหนเรียกใช้
-- ไฟล์ต้นฉบับ/รายการ id: assets/ui/forage_2026-12-19/ (asset_ids.json)

return table.freeze({
	Ingredients = table.freeze({
		ING_FLOUR = "rbxassetid://101231147867068",
		ING_MILK = "rbxassetid://117875871443988",
		ING_WILD_BERRY = "rbxassetid://110284798406327",
		ING_WILD_CARROT = "rbxassetid://93307179961690",
		ING_HONEY = "rbxassetid://73353241799829",
		ING_GOLDEN_BERRY = "rbxassetid://131402595301913",
		ING_WHITE_MUSHROOM = "rbxassetid://136437471834983",
		ING_ACORN = "rbxassetid://95530428943945",
		ING_HERB = "rbxassetid://97111680530795",
		ING_BLACK_TRUFFLE = "rbxassetid://75998295591967",
		ING_LOTUS_LEAF = "rbxassetid://97233491370090",
		ING_COOL_MINT = "rbxassetid://95893515341124",
		ING_CRYSTAL_DEW = "rbxassetid://132146299122514",
		ING_SUN_CHILI = "rbxassetid://119956012857876",
		ING_CLOUD_PEACH = "rbxassetid://78947734456473",
		ING_PHOENIX_FRUIT = "rbxassetid://132526684090050",
	}),
	Foods = table.freeze({
		F001 = "rbxassetid://103919648601927",
		F002 = "rbxassetid://94697022544554",
		F003 = "rbxassetid://125917371201898",
		F004 = "rbxassetid://76476975589286",
		F005 = "rbxassetid://94266527047654",
		F006 = "rbxassetid://128565544013975",
		F007 = "rbxassetid://76587202706719",
		F008 = "rbxassetid://72488748908191",
		F009 = "rbxassetid://103971504599437",
		F010 = "rbxassetid://130030090866742",
		F011 = "rbxassetid://125737515515413",
		F012 = "rbxassetid://123438924715671",
		F013 = "rbxassetid://75516953588055",
		F014 = "rbxassetid://88372944234037",
		F015 = "rbxassetid://84910757317675",
		F016 = "rbxassetid://129305048503510",
		F017 = "rbxassetid://130899327400548",
		F018 = "rbxassetid://85056743893763",
		F019 = "rbxassetid://131988902640340",
		F020 = "rbxassetid://139221542303849",
		F021 = "rbxassetid://107482117228182",
		F022 = "rbxassetid://81832909230108",
		F023 = "rbxassetid://103309980070344",
		F024 = "rbxassetid://98844852564597",
		F025 = "rbxassetid://102753286417248",
		F026 = "rbxassetid://76012423089375",
		F027 = "rbxassetid://72204683639297",
		F028 = "rbxassetid://108009138743553",
		F029 = "rbxassetid://132901403697908",
		F030 = "rbxassetid://125752779011698",
	}),
})
