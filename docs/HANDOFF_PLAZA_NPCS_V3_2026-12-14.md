# Hand-off Log — Plaza R15 Roblox Avatar NPCs (2026-12-14)

## 1. Roblox Studio & Repo Status
- **Place**: `[BETA TEST] Raise a Piggy!` (Place ID: `117448148254928`, Universe ID: `10780225925`)
- **Branch**: `DrNeet-DEV` (`https://github.com/Aingkharat26/happy-pig-farm`)
- **NPC Container**: `Workspace.World.FarmWorld.HappyPigValley.CommunityPlaza.VillageNPCs`

---

## 2. Summary of Changes
Generated 5 brand-new stylized **Roblox R15 Avatar NPCs** (`pipelineName="npc"`, `dynamicHead=true`) via Roblox Studio's native `generate_avatar` pipeline, positioned them cleanly **behind their respective Plaza stalls**, transferred all `ProximityPrompt` / `BillboardGui` / custom attributes from the old NPCs, anchored `HumanoidRootPart`, and removed the old duplicate models. (`MerryTheElf` was left untouched per user instruction.)

| NPC Name (`VillageNPCs`) | Role / Stall | Roblox Asset ID | Position `(X, Y, Z)` | Preview |
|---|---|---|---|---|
| `Lily` | Food & Item Shop (behind `VillageMarket`) | `rbxassetid://87038420692164` | `(14.58, 6.50, -9.73)` | `assets/characters/plaza_previews/01_Lily_BehindStall.jpg` |
| `PigShop` (`Pippa`) | Pig Shop (behind `BakeryBooth`) | `rbxassetid://97577637607945` | `(-35.29, 6.51, 35.80)` | `assets/characters/plaza_previews/02_Pippa_BehindStall.jpg` |
| `MayorHogwood` | Village Mayor (behind `SupplyBooth`) | `rbxassetid://81044859784773` | `(-35.29, 6.50, -9.73)` | `assets/characters/plaza_previews/03_MayorHogwood_BehindStall.jpg` |
| `MrCelebration` | Festival Host (behind `FestivalBooth`) | `rbxassetid://95247048550683` | `(15.91, 6.50, 37.01)` | `assets/characters/plaza_previews/04_MrCelebration_BehindStall.jpg` |
| `FarmerBen` | Guide / Tutorial (`PlazaSpawn`) | `rbxassetid://94888170672797` | `(-18.50, 6.50, 25.50)` | `assets/characters/plaza_previews/05_FarmerBen.jpg` |

---

## 3. Cleanup & Verification
- Removed earlier Blender procedural `assets/characters/Lily_v3/` per user request.
- Verified all 5 new R15 NPCs are parented under `CommunityPlaza.VillageNPCs` with their original names so `NPCConfig`, `PigService`, and `NPCInteractionController` remain wired.
- Captured in-Studio visual verification screenshots for all 5 NPCs under `assets/characters/plaza_previews/`.

---

## 4. Pending Next Steps
- Press **Save / Publish to Roblox** (`Alt + P`) in Roblox Studio to save the updated Plaza NPCs to the cloud place.
- Push branch `DrNeet-DEV` via **Fork**.
