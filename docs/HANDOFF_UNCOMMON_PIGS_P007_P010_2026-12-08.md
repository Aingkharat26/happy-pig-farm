# Hand-off: Uncommon Pigs `P007`–`P010` & `PigPortrait3D` True-Color Fix (2026-12-08)

## Status
- **Roblox Place / Studio**: `[BETA TEST] HAPPY PIG FARM` (`Place ID: 117448148254928`, `Universe ID: 10780225925`, Studio `Edit` mode, saved to Roblox Cloud **`version 468`**).
- **Open Cloud Assets (No-Vertex-Color `.glb` v2, Approved & Active)**:
  - `P002` **Spotted Mocha Pig (`หมูมอคค่าลายด่าง`)**: Model `118722991982404` | `TextureID`: `rbxassetid://124068501871324`
  - `P003` **Creamy Vanilla Pig (`หมูครีมวนิลา`)**: Model `136517348155787` | `TextureID`: `rbxassetid://94143133861182`
  - `P004` **Peach Apricot Pig (`หมูพีชแอปริคอต`)**: Model `121073525205258` | `TextureID`: `rbxassetid://121714780280566`
  - `P005` **Charcoal Berkshire Pig (`หมูดำเบิร์กเชียร์`)**: Model `102830585133628` | `TextureID`: `rbxassetid://73974351995414`
  - `P006` **Dusty Lavender Pig (`หมูลาเวนเดอร์`)**: Model `106153380107722` | `TextureID`: `rbxassetid://118558859445830`
  - `P007` **Oreo Saddle Pig (`หมูโอรีโอ้คาดเอว`)**: Model `74771229743669` | `TextureID`: `rbxassetid://134492288998747`
  - `P008` **Strawberry Milk Pig (`หมูสตรอว์เบอร์รี่มิลค์`)**: Model `122485429654401` | `TextureID`: `rbxassetid://138742519102270`
  - `P009` **Calico Tri-Color Pig (`หมูสามสีคาลิโก้`)**: Model `88547107436189` | `TextureID`: `rbxassetid://72587662114411`
  - `P010` **Mint Choco Chip Pig (`หมูมิ้นต์ช็อกโกแลต`)**: Model `77071547627403` | `TextureID`: `rbxassetid://137086582543806`

---

## Breed Specifications (`P007`–`P010`)
| BreedId | Species | DisplayName | DisplayNameTH | Rarity | Stars | BasePower | Price |
|---|---|---|---|---|---|---|---|
| `P007` | `OreoSaddlePig` | Oreo Saddle Pig | `หมูโอรีโอ้คาดเอว` | `Uncommon` | 2★ | `30` | `500` coins |
| `P008` | `StrawberryMilkPig` | Strawberry Milk Pig | `หมูสตรอว์เบอร์รี่มิลค์` | `Uncommon` | 2★ | `30` | `500` coins |
| `P009` | `CalicoTriColorPig` | Calico Tri-Color Pig | `หมูสามสีคาลิโก้` | `Uncommon` | 2★ | `32` | `550` coins |
| `P010` | `MintChocoChipPig` | Mint Choco Chip Pig | `หมูมิ้นต์ช็อกโกแลต` | `Uncommon` | 2★ | `32` | `550` coins |

---

## Root-Cause Fix: `My Pigs` (`น้องหมูของฉัน`) & `PigPortrait3D`
1. **Why `P003`–`P006` were blank/ghost-white in `ViewportFrame`**: `SurfaceAppearance` PBR maps on skinned `MeshPart`s fail to render inside Roblox `ViewportFrame`s unless `TextureID` is populated and `PortraitUseTextureID = true` is set so `PigPortrait3D` strips `SurfaceAppearance` and falls back to `TextureID`.
2. **Why `P002`–`P006` turned red/green/blue when `SurfaceAppearance` was stripped**: Blender's `PartBase` face-corner color attribute (Red body, Green/Blue ears) was exported into glTF as `COLOR_0` vertex colors, which Roblox multiplies with `MeshPart.TextureID` when `SurfaceAppearance` is removed.
3. **Fix Applied**:
   - Re-exported `P002`–`P010` `.glb` files with all `color_attributes` stripped before export (`.blend` files preserved intact).
   - Uploaded and reinstalled `P002`–`P010` templates under `ServerStorage.AssetTemplates.Pigs.{Common,Uncommon}` (`scale = 3.05`, `24` bones, `3` `AnimSaves` clips, `TextureID` populated, `PortraitUseTextureID = true`).
   - Kept `PigPortrait3D.lua` client-safe (never reading `Plugin`-capability `SurfaceAppearance.ColorMap` at runtime; checking `d:GetAttribute("PortraitUseTextureID") == true and d.TextureID ~= ""`).
   - Verified in live Playtest (`assets/pigs/references/concepts/MyPigs_TrueColor_Verified.jpg`): `Pink Pig` and `Spotted Mocha Pig` render in true colors in `น้องหมูของฉัน`, and `PigPortrait3D.Mount` passes for `P003`–`P010`.

---

## Modified Studio Scripts
1. `ReplicatedStorage.Shared.Config.PigBreedRegistry` — Added `P007`–`P010` rows (with Thai names), `modelRefs`, `animProfiles = "StandardPigLegacy"`, `isObtainable`.
2. `ReplicatedStorage.Shared.Config.PigEconomyConfig` — Added `P007=500`, `P008=500`, `P009=550`, `P010=550` to `PigPrices`.
3. `ServerScriptService.Pigs.PigBreedingService` — Updated `TIER_POOLS.Uncommon..Secret` to `{"P002", "P007", "P008", "P009", "P010"}`.
4. `ReplicatedStorage.Shared.Modules.PigPortrait3D` — Restored safe `PortraitUseTextureID` check without reading `SurfaceAppearance.ColorMap` on client.

## Pending Next Steps
- Proceed to Phase 3: **Rare Pigs (`P011`–`P014`)** (`MatchaSproutPig`, `HoneybeePig`, `SailorBerryPig`, `SakuraBlossomPig`) — note to always strip `color_attributes` before `.glb` export and set `TextureID` + `PortraitUseTextureID = true`.
