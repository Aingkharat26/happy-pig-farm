# Hand-off: Piggy Collection Modal Layering Fix (2026-12-14)

## Roblox Studio Status
- **Place:** `[BETA TEST] Raise a Piggy!` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **TeamCreate Saved Version:** **608**
- **Status:** Verified in Playtest (0 Lua errors), saved to TeamCreate.

## Root Cause
- `PiggyCollectionBackdrop` and `PiggyCollectionFrame` were parented inside `HappyPigGameHUD` (`DisplayOrder = 22`).
- Floating HUD overlays in higher `DisplayOrder` ScreenGuis drew on top of the Piggy Collection modal whenever they overlapped on screen:
  - `RewardsAndAdminUI` (`CodesAndMailRow` — จดหมาย): `DisplayOrder = 26`
  - `NewSystemsUI` (`LoginOrdersRow` — ล็อกอิน): `DisplayOrder = 27`
  - `ChristmasEventUI` (`TimerCard` — แบนเนอร์นับถอยหลังซานต้า): `DisplayOrder = 50`

## Changes Made
- **Studio Script:** `StarterPlayer.StarterPlayerScripts.UI.GameHUD`
  - Created a dedicated `ScreenGui` named `PiggyCollectionUI` with `DisplayOrder = 55`, `ResetOnSpawn = false`, `ZIndexBehavior = Enum.ZIndexBehavior.Sibling` (sits above all HUD icons `22`/`26`/`27`/`50`, while remaining below `AdminConsoleUI` `60`, `GiftShopUI` `60`, `AdminAnnouncementUI` `70`, and `LoadingScreen` `100`).
  - Reparented `PiggyCollectionBackdrop` and `PiggyCollectionFrame` from `HappyPigGameHUD` (`screen`) to `PiggyCollectionUI` (`pigColScreen`).
  - Connected `pigColScreen.DescendantAdded:Connect(applyLangFont)` and included `pigColScreen:GetDescendants()` in the `PigUILanguage` refresh loop so TH/EN font switching remains intact.

## QA / Playtest Verification
- Verified `PlayerGui.PiggyCollectionUI.DisplayOrder == 55` in Client Playtest.
- Opened `สมุดหมู` (`Piggy Collection`) via HUD click, visually confirmed clean rendering above HUD layers with zero overlap and 0 Lua errors in Studio console.
