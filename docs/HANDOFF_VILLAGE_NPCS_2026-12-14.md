# Hand-off Log — Village NPC Model Overhaul (2026-12-14)

## Roblox Studio Status
- **Place**: `[BETA TEST] Raise a Piggy!` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **Location**: `Workspace.World.FarmWorld.HappyPigValley.CommunityPlaza.VillageNPCs`

## Summary of Changes
Replaced all 5 broken/mangled AI-generated R15 Village NPC models with clean, cohesive, stylized Roblox R15 character models matching Happy Pig Valley's cozy aesthetic:

| NPC Name | Role | New Design |
| --- | --- | --- |
| `Lily` | Food & Item Shopkeeper (`ร้านขายอาหารและของใช้`) | Golden-blonde hair (`Kate Hair`), pink beret with red bow, cream blouse, terracotta shopkeeper apron with pocket |
| `PigShop` | Pippa — Pig Shopkeeper (`ร้านขายหมู`) | Chestnut hair (`LavanderHair`), pink pig-ear headband, cream shirt, meadow-green farm overalls with gold buttons |
| `MayorHogwood` | Mayor Hogwood | Silver-white hair (`Pal Hair`), black top hat with gold band, white mustache, burgundy mayor coat with cream vest, red bowtie & gold buttons |
| `FarmerBen` | Farmer Ben | Warm brown hair (`Pal Hair`), woven straw farmer hat with red band, green shirt, blue denim overalls with brass buttons & red bandana |
| `MrCelebration` | Mr. Celebration | Dark brown hair (`Pal Hair`), royal-blue & gold festive top hat, royal-blue festival jacket with gold sash & red bowtie |

## Gameplay Preservation & QA
- Preserved exact `HumanoidRootPart.CFrame`, model `Attributes` (`NPCId`, `PoseSeed`, `GreetDuration`, `ImportedRig`), `VillageDialogue` (`ProximityPrompt`), `NPCName` (`BillboardGui`), and `NPCIdleAnim` (`Script`, `rbxassetid://507766666`).
- Swapped `Head` to classic `Part` + `SpecialMesh (Enum.MeshType.Head)` with built-in `rbxasset://textures/face.png` for crisp smiling faces.
- Anchored `HumanoidRootPart` only (limbs unanchored so `NPCIdleAnim` plays smoothly).
- Disabled default `Humanoid.DisplayDistanceType` to prevent duplicate nametags.
- Visually verified all 5 NPCs in Roblox Studio Edit mode via `screen_capture`.

## Pending Next Steps
- Press **Save / Publish to Roblox** in Studio if you want to push the live Place changes to cloud servers.
