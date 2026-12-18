-- Studio path: ReplicatedStorage.Shared.Config.PigEconomyConfig
return table.freeze({
 StartingCoins=1000, MaxCoins=1000000000, FarmCapacity=5, ProtectLastPig=true,
 MaxPurchase=20, MaxStack=999, ShopDistance=14, QuoteSeconds=12, HistoryLimit=32,
 PigPrices=table.freeze({P001=200, P002=450, P003=250, P004=250, P005=300, P006=300, P007=500, P008=500, P009=550, P010=550, P011=1200, P012=1400, P013=1500, P014=1600, P015=3500, P016=3800, P017=4200, P018=4500, P019=8000, P020=9000, P021=18000, SP003=20000, P022=10000, P024=12000}),
 BaseOverrides=table.freeze({}),
 SaleBase=.5, SaleGrowth=1.3, FactoryBonusBase=1.25,
 FactoryRarityMultipliers=table.freeze({
  Common=1.00, Uncommon=1.35, Rare=1.85, Epic=2.60, Legendary=3.80, Special=4.60, Secret=5.50, Limited=5.00,
 }),
 FarmUpgrades=table.freeze({
  [1]=table.freeze({Level=1, Capacity=5,  Cost=0,       FactoryBonusPct=0}),
  [2]=table.freeze({Level=2, Capacity=7,  Cost=8000,    FactoryBonusPct=10}),
  [3]=table.freeze({Level=3, Capacity=9,  Cost=150000,  FactoryBonusPct=20}),
  [4]=table.freeze({Level=4, Capacity=12, Cost=650000,  FactoryBonusPct=30}),
  [5]=table.freeze({Level=5, Capacity=15, Cost=2500000, FactoryBonusPct=45}),
 }),
 FactoryUpgrades=table.freeze({
  [1]=table.freeze({Level=1, Cost=0,       BonusPct=0,  ProcessSeconds=20, MaxSlots=1}),
  [2]=table.freeze({Level=2, Cost=6000,    BonusPct=3,  ProcessSeconds=16, MaxSlots=2}),
  [3]=table.freeze({Level=3, Cost=120000,  BonusPct=6,  ProcessSeconds=12, MaxSlots=3}),
  [4]=table.freeze({Level=4, Cost=550000,  BonusPct=10, ProcessSeconds=8,  MaxSlots=4}),
  [5]=table.freeze({Level=5, Cost=2000000, BonusPct=15, ProcessSeconds=5,  MaxSlots=6}),
 }),
 -- [StorageUpgrade 2026-12-13] Lv4-6 coin prices raised; every level can also be bought with Robux (next level only).
 -- DevProductId = Developer Products "Storage Lv.2".."Storage Lv.6" (universe 10780225925, created 2026-12-13).
 StorageUpgrades=table.freeze({
  [1]=table.freeze({Level=1, Capacity=5,  Cost=0}),
  [2]=table.freeze({Level=2, Capacity=10, Cost=2500,   RobuxPrice=25,  DevProductId=3744976613}),
  [3]=table.freeze({Level=3, Capacity=15, Cost=10000,  RobuxPrice=49,  DevProductId=3744976741}),
  [4]=table.freeze({Level=4, Capacity=20, Cost=50000,  RobuxPrice=99,  DevProductId=3744976754}),
  [5]=table.freeze({Level=5, Capacity=25, Cost=200000, RobuxPrice=199, DevProductId=3744976762}),
  [6]=table.freeze({Level=6, Capacity=30, Cost=600000, RobuxPrice=399, DevProductId=3744976774}),
 }),
})
