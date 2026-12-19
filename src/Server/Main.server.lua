--!strict
-- Studio path: ServerScriptService.Main (Script)
local Players = game:GetService("Players")
Players.CharacterAutoLoads = false

local FarmService = require(script.Parent.Services.FarmService)
local PlayerService = require(script.Parent.Services.PlayerService)
local InventoryService = require(script.Parent.Services.InventoryService)
local PigService = require(script.Parent.Services.PigService)
FarmService.Start()
local world = workspace.World
local plaza = world.FarmWorld.HappyPigValley.CommunityPlaza
for _, item in world:GetDescendants() do
    if item:IsA("ParticleEmitter") and item:GetAttribute("EnableOnPlay") == true then
        item.Enabled = true
    end
end
require(script.Parent.Services.EventPlazaService).Start(plaza)
require(script.Parent.Services.NPCService).Start(plaza)
InventoryService.Start()
PigService.Start()

-- Core Gameplay Systems (2.1 - 2.4)
require(script.Parent.Services.FarmUpgradeAndFactoryService).Start()
require(script.Parent.Services.SocialService).Start()
require(script.Parent.Services.FestivalGachaService).Start()
require(script.Parent.Services.AdventureService).Start()
require(script.Parent.Services.ExpeditionService).Start()
require(script.Parent.Services.DailyQuestService).Start()
require(script.Parent.Services.MailService).Start()
require(script.Parent.Services.AdminCommandService).Start()
require(script.Parent.Services.RewardsAndAdminService).Start()
require(script.Parent.Services.RobuxShopService).Start()
require(script.Parent.Services.GiftService).Start() -- [GiftSystem 2026-12-13]
require(script.Parent.Services.SleighCoinService).Start()
require(script.Parent.Services.LeaderboardService).Start()
require(script.Parent.Services.DailyLoginService).Start() -- [NewSystems 2026-12-13]
require(script.Parent.Services.NPCOrderService).Start() -- [NewSystems 2026-12-13]
require(script.Parent.Services.CandyCaneShopService).Start() -- [CandyCaneShop 2026-12-13]
require(script.Parent.Services.CoopBossService).Start()
require(script.Parent.Services.CoopBoothService).Start() -- [CoopBooth 2026-12-15] Co-op Breeding Booth
require(script.Parent.Services.FarmLevelService).Start() -- [FarmLevel 2026-12-15] Farm Level / EXP
require(script.Parent.Services.ForagingService).Start() -- [Forage 2026-12-19] หาของป่า + วาร์ปโซน + ร้านรับซื้อ
require(script.Parent.Services.CookingService).Start() -- [Cooking 2026-12-19] ครัวในสวน + มินิเกมทำอาหาร + ป้อนอาหารหมู (Bond)

PlayerService.Start()
