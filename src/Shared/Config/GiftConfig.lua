--!strict
-- [GiftSystem 2026-12-13] Robux gifting: buy a Game Pass perk or a Robux item FOR another player.
-- Each gift is its own Developer Product ("Gift: ...") so ProcessReceipt can tell a gift from a self-purchase.
-- Created via Open Cloud on 2026-12-13 (universe 10780225925). Products cannot be deleted, only set off-sale.
-- Storage Lv.2-6 are per-player sequential upgrades -> intentionally NOT giftable.

export type GiftSpec = {
	Key: string,
	Kind: "Pass" | "Item",
	ProductId: number, -- the "Gift: ..." developer product
	Price: number, -- R$ (display fallback; the real price comes from GetProductInfo)
	NameTH: string,
	NameEN: string,
	Icon: string,
	PassKey: string?, -- Kind Pass: key in Economy.GiftedPasses / attribute Pass_<key>
	GamePassId: number?, -- Kind Pass: real Roblox game pass (used for the already-owns check)
	ItemId: string?, -- Kind Item: ItemRegistry id that is granted
	Quantity: number?,
	SourceItemId: string?, -- Kind Item: the shop card this gift belongs to
	Order: number,
}

local GiftConfig = {}

GiftConfig.Gifts = {
	VIPPass = {
		Key = "VIPPass", Kind = "Pass", ProductId = 3745028340, Price = 299,
		NameTH = "VIP Pass (หมูโตไว 1.5 เท่า)", NameEN = "VIP Pass (1.5x pig growth)",
		Icon = "rbxassetid://119966086694245",
		PassKey = "VIPFarmPass", GamePassId = 2110463343, Order = 1,
	},
	PotionLv4 = {
		Key = "PotionLv4", Kind = "Item", ProductId = 3745028476, Price = 99,
		NameTH = "โพชั่นเร่งโต Lv.4 ×1", NameEN = "Growth Potion Lv.4 ×1",
		Icon = "rbxassetid://85051331527795",
		ItemId = "I009", Quantity = 1, SourceItemId = "I009", Order = 2,
	},
	Potion3Pack = {
		Key = "Potion3Pack", Kind = "Item", ProductId = 3745028484, Price = 179, -- [2026-12-14] matches shop label
		NameTH = "โพชั่นเร่งโต Lv.4 (แพ็ค 3 ขวด)", NameEN = "Growth Potion Lv.4 (3-Pack)",
		Icon = "rbxassetid://81351868588986",
		ItemId = "I009", Quantity = 3, SourceItemId = "I014", Order = 3,
	},
	Potion5Pack = {
		Key = "Potion5Pack", Kind = "Item", ProductId = 3745028490, Price = 285, -- [2026-12-14] matches shop label
		NameTH = "โพชั่นเร่งโต Lv.4 (แพ็ค 5 ขวด)", NameEN = "Growth Potion Lv.4 (5-Pack)",
		Icon = "rbxassetid://132935852543104",
		ItemId = "I009", Quantity = 5, SourceItemId = "I015", Order = 4,
	},
	PrankPoison = {
		Key = "PrankPoison", Kind = "Item", ProductId = 3745028496, Price = 5,
		NameTH = "ยาพิษแกล้งเพื่อน ×1", NameEN = "Prank Poison Vial ×1",
		Icon = "rbxassetid://89742654331211",
		ItemId = "I003", Quantity = 1, SourceItemId = "I003", Order = 5,
	},
} :: { [string]: GiftSpec }

-- coins given instead when a gifted pass is opened by someone who already has that pass (100 coins per R$, same rate as Storage Lv.2)
GiftConfig.PassAlreadyOwnedCoinsPerRobux = 100
GiftConfig.PendingSeconds = 15 * 60 -- a GiftRequest stays valid this long for the purchase prompt
GiftConfig.RequestCooldown = 2 -- seconds between GiftRequest "Request" calls
GiftConfig.LookupCooldown = 1 -- seconds between username lookups
GiftConfig.InboxStoreName = "GiftInbox_v1" -- offline / other-server recipients (keyed u_<UserId>)
GiftConfig.InboxStoreNameStudio = "GiftInbox_Studio_v1" -- Studio never writes the live inbox
GiftConfig.InboxMaxEntries = 100
GiftConfig.InboxKeepDays = 30 -- delivered inbox entries are pruned after this
GiftConfig.MessagingTopic = "GiftInbox_RaiseAPiggy"

GiftConfig.ByProductId = {} :: { [number]: GiftSpec }
GiftConfig.BySourceItemId = {} :: { [string]: GiftSpec }
GiftConfig.Ordered = {} :: { GiftSpec }
for _, g in pairs(GiftConfig.Gifts) do
	if g.ProductId > 0 then
		GiftConfig.ByProductId[g.ProductId] = g
	end
	if g.SourceItemId then
		GiftConfig.BySourceItemId[g.SourceItemId] = g
	end
	table.insert(GiftConfig.Ordered, g)
end
table.sort(GiftConfig.Ordered, function(a, b) return a.Order < b.Order end)

return GiftConfig
