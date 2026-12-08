# Hand-off: Pig BreedingLogic ModuleScript (2026-12-08)

## 1. Studio & Repository Paths
- **Roblox Studio**: `game.ReplicatedStorage.Shared.Modules.BreedingLogic` (`ModuleScript`)
- **Saved Studio Version**: TeamCreate **Version 454** (`Saved to Roblox`)
- **Git Mirror**: [`src/Shared/Modules/BreedingLogic.lua`](../src/Shared/Modules/BreedingLogic.lua)

## 2. Implemented Features & Verification
- **Base Weights (No `Limited`)**: `Common=65`, `Uncommon=24`, `Rare=8`, `Epic=2.3`, `Legend=0.5`, `Special=0.15`, `Secret=0.05`.
- **Gene Scores**: `Common=0`, `Uncommon=10`, `Rare=25`, `Epic=50`, `Legend=90`, `Special=150`, `Secret=250`.
- **Potions Config (`0..3`)**: `None (+0%)`, `Gene Potion Lv.1 (+30% Rare Luck)`, `Gene Potion Lv.2 (+70% Rare Luck)`, `Gene Potion Lv.3 (+140% Rare Luck)`.
- **Public API**:
  - `BreedingLogic.RollPigRarity(parent1Rarity, parent2Rarity, potionLevel, hasLuckyPass)`
  - `BreedingLogic.GetChances(parent1Rarity, parent2Rarity, potionLevel, hasLuckyPass)` (2 decimal places)
  - `BreedingLogic.GetPotionInfo(potionLevel)`
- **Studio Luau Unit Test**:
  - `Base(C+C,Lv0,No)`: `C=65.00 U=24.00 R=8.00 E=2.30 L=0.50 Sp=0.15 Se=0.05 Lim=nil`
  - `Mid(E+L,Lv2,VIP)`: `C=46.38 U=17.12 R=26.54 E=7.63 L=1.66 Sp=0.50 Se=0.17`
  - `MaxCap(Se+Se,Lv3,VIP)`: `C=32.66 U=12.06 R=40.20 E=11.56 L=2.51 Sp=0.75 Se=0.25`
  - `Validation fallback` (`Limited`, `BadRarity`, `potionLevel=99/-1`): `potion=None roll=Common`
  - `1000 rolls(R+E,Lv1)`: `C=589 U=211 R=151 E=36 L=8 Sp=4 Se=1` (`0` Limited)
