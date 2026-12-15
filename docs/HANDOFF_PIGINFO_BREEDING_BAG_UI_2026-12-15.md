# Hand-off: PigInformation Default Status Tab, Breeding Care Display & PC 1920x1080 Bag/Modal Sizing (2026-12-15)

## Roblox Studio Status
- **Place**: `[BETA TEST] Raise a Piggy!` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **TeamCreate**: Saved to Roblox **v706**

## Summary of Changes

### 1. `StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController` *(Studio-only)*
- **Default Tab -> `Status` (`สถานะหมู`)**:
  - Updated initial `tab` state and `open()` default fallback from `"General"` to `"Status"`, and reset `detail.Content.Position = UDim2.fromOffset(14, 58)` on open so active tab highlight and status bars render cleanly every time.
- **Breeding Modal (`ผสมพันธุ์`) — 5-Stat Care Display & Readability**:
  - Expanded `BreedDialog` (`Size = UDim2.new(1, -16, 1, -12)`, `breedLimit.MaxSize = Vector2.new(880, 650)`), increased `breeding.State` banner height (`40 -> 62`) with `TextWrapped = true`, `LineHeight = 1.15`, `GothamBlack`, `UIPadding`, and `fitText(13, 16)`.
  - Expanded partner rows (`68 -> 108px`), replaced `♂`/`♀` text symbols with Cozy Valley sticker icons (`CoopBoothConfig.Icons.Male`/`Female`), removed `TextScaled` distortion on `titleLbl` (`GothamBlack 18`) and `subLbl` (`GothamBold 14`), and added a **5-chip Care & Health strip** showing **อาหาร (Food)**, **น้ำ (Water)**, **สะอาด (Clean)**, **ความสุข (Happy)**, and **สุขภาพ (Health)** per pig with pass/fail colors (`PigBreedingConfig.Minimum`: `60/60/60/50/80`).
  - When the primary pig itself fails `BreedCare` or `BreedHealth`, `breeding.State.Text` lists the exact missing stats (`หมูตัวนี้ยังไม่พร้อมผสม: ...`).
  - Replaced `✓` prefix in rename/breed-selected/reroll labels and raised `resize()` PC `maxScale` to `1.24` on `>= 1360x800` viewports.

### 2. `ServerScriptService.Services.PigService` *(Studio-only)*
- Updated `BreedList` response (`rows` and `Primary`) to include `Hunger`, `Thirst`, `Cleanliness`, and `Happiness` alongside `Health`, plus `Minimum = BreedConfig.Minimum`.

### 3. `ReplicatedStorage.Shared.Config.PigInformationText` *(Studio-only)*
- Updated TH `BreedCare` text to `"ดูแลอาหาร น้ำ ความสะอาด และความสุขก่อน"` to match `PigBreedingService` and EN localization.

### 4. `StarterPlayer.StarterPlayerScripts.UI.GameHUD` *(Studio live copy; `src/Client/UI/GameHUD.client.lua` left untouched because repo copy is older 7,215L vs Studio 9,050L+)*
- **Shared Modal PC 1920x1080 Sizing**: Expanded `modalMax.MaxSize` and `fitModalToScreen` cap from `860x610` to `1160x780` (with `0.92 x 0.86` desktop sizing, preserving mobile `k < 1` scaling, zero added top-level locals to respect Luau's register limit), bumped `modalTitle` (`fitText(20, 30)`), and increased `bodyPad.PaddingRight` to `16px`.
- **Backpack (`กระเป๋าของฉัน` / `openInventory`)**:
  - Responsive 6-column PC grid (`cellH = 134`, `PaddingRight = 16`), dynamic `ItemGrid` height filling available modal space, larger `InspectorCard` (`154px` on wide PC, `104x104` icon, `204x56` action button, `UIPadding` on price pill), preserved `[BagBreedUI 2026-12-15]` `UseTile` button + `bagKeepScroll`, and raised Thai `fitText` min floor (`>= 13` for `minSz >= 11`).
- **Other `GameHUD` Polish & Zero Emoji**:
  - Bumped `Upgrade/Factory` (`SkinStatus`, `BT`, `AT`, `cntChip`, factory row rarity/weight) and `MyPigs` (`Meta` & `Stats`) font floors (`10 -> 12`).
  - Replaced `"🎄"` in Gate Skins with `ICONS.MyFarm` and `"🎁"` in `addGiftBoxBtn` with `ImageLabel` (`rbxassetid://119657031928659`); expanded `RobuxShopWoodFrame` max constraint from `900x662` to `1120x824`.

## QA & Visual Verification (Studio Play Mode)
- **Console Output**: Zero runtime or compile errors in `GameHUD`, `PigInspectController`, `PigService`, or `PigInformationText`.
- **Visual Captures**:
  - `PigInformation`: Opens directly on `สถานะหมู` (`Status`) tab with crisp Cozy Valley header & bars.
  - `BreedDialog`: Displays all 5 care/health chips (`อาหาร 49/60`, `น้ำ 91%`, `สะอาด 96%`, `ความสุข 95%`, `สุขภาพ 100%`) and exact missing stats in header banner (`หมูตัวนี้ยังไม่พร้อมผสม: อาหาร 48/60`).
  - `Bag` (`กระเป๋าของฉัน`): Expanded to `1160px` width, 6 columns, clear readable Thai text, zero clipped borders.
  - `MyPigs` (`น้องหมูของฉัน`): Verified rendering cleanly with zero errors alongside updated `PiggyCollection`.

## Next Steps
- **No overlap** with the other chat's `AdminConsoleUI`, `FarmLevelUI`, `HudLayoutGuard`, `NewSystemsUI`, `PigMarketUI`, or `openPigdex`.
- Note: `CandyCaneShopUI`, `PigCareHUD`, `CoopBoothUI`, `GiftShopUI`, and `OfflineProgressToast` were left untouched to avoid colliding with concurrent UI work; review separately on 1920x1080 if still needed.
