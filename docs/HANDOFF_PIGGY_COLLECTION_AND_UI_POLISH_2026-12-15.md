# Handoff Log — Piggy Collection Redesign (`น้องหมูของฉัน` Theme) & UI Layout Polish (2026-12-15)

## 1. Roblox Studio / Place Status
- **Place:** `[BETA TEST] Raise a Piggy!`
- **Place ID:** `117448148254928` | **Universe ID:** `10780225925`
- **Studio Save Status:** Saved to Roblox Team Create (**Version 703**) — **not published** (per policy; publish manually when ready).
- **Studio Mode:** Edit mode, Device Simulator reset to default viewport.

---

## 2. Summary of Changes

### A. `PiggyCollectionUI` (`สมุดสะสมหมู`) — Programmatic Rebuild in `GameHUD.Modal` (`น้องหมูของฉัน`) Theme
- **Studio Path:** `StarterPlayer.StarterPlayerScripts.UI.GameHUD` (Modal 2: `PiggyCollectionUI`, lines ~2690–4305)
- **Removed legacy baked PNG background (`rbxassetid://120004817657147`)** that caused fixed-coordinate overflow and cramped text; replaced with a true programmatic responsive `980×588` modal driven by `FitScale` (`UIScale`, `math.clamp(math.min(1, availW/980, availH/588), 0.42, 1.0)`).
- **Matched `GameHUD.Modal` (`น้องหมูของฉัน`) Theme:**
  - **Outer Wood Frame:** `RGB(196, 134, 84)` with vertical gradient `RGB(204, 142, 92)` → `RGB(168, 108, 62)`, `corner(24)`, dark wood stroke `RGB(116, 66, 30)` (`4.2px`).
  - **Persistent Honey-Gold Header (`Header`):** `RGB(255, 212, 84)` → `RGB(234, 152, 36)`, top white `Sheen`, floating circular rotated (`-8°`) `PigMascot` medallion (`ICONS.Pig`), bold white outlined title (`สมุดสะสมหมู (X / Y สายพันธุ์)`), and chunky coral-red circular `×` close button (`makeBtn`).
  - **Bright Airy Inner Panel (`CreamPanel`):** `RGB(255, 249, 234)`, `corner(18)`, `borderStroke(RGB(142, 86, 44), 2.2)`, `UIPadding(10, 10, 12, 12)`.
  - **Controls & Tabs:** Warm parchment `ProgressCard` (`RGB(246, 231, 202)`), persistent `SearchBox` (keeps focus while typing), glossy orange `SortBtn` (`RGB(218, 128, 22)` with dark brown `BorderStroke (RGB(48, 26, 12), 2.0)` + `TextOutline (RGB(28, 16, 10), 1.6)`), and 9 single-line rarity tabs (`ALL`, `COMMON`, `UNCOMMON`, `RARE`, `EPIC`, `LEGEND`, `SPECIAL`, `SECRET`, `LIMITED`) with glossy orange active state.
  - **Main Split Body & Footer:** 4×2 grid / `RecipesScroll` (`UIPadding` `8/8/8/14`), `DetailsPanel` with honey-gold `DetailsHeader`, 3D `GlassShowcase`, crisp `DetailCard`, 3 glossy dark-outlined action buttons (`สูตรลับหมู` / `ดูตารางหมู`, `ดูออร่า FX`, `ถูกใจ`), and `FooterBar` with pagination + `ClaimMilestoneBtn`.
- **Critical Bug Fixes in `GameHUD`:**
  - Fixed Luau 200-local-register overflow by scoping Modal 2 internals in `do ... end` while hoisting `RARITY_BADGE_IMAGES` (used by `openMyPigs` / `addPigCardTitle` at line ~6218) and `pigColFrame` (used at line ~8718) above `do`. Restored `น้องหมูของฉัน` pig cards completely.
  - Fixed `clearChildren()` and `openPigdex()` clear loops so `UIPadding`, `UICorner`, `UIStroke`, and `UIGradient` are preserved on re-render.
  - Zero emojis in `PiggyCollectionUI` (uses existing uploaded `GameIcons` / rarity icon assets).
- **Note on Repo Sync for `GameHUD`:** `src/Client/UI/GameHUD.client.lua` in git is an older snapshot (`~351k` chars vs Studio's `~410k` chars). Live changes were applied directly in Roblox Studio (`StarterPlayer.StarterPlayerScripts.UI.GameHUD`, saved in Version 703).

### B. `PigMarketUI` (`ร้านอาหารและยา`) — Header Overlap, Emoji Removal & Card Padding
- **Files:** `src/Client/UI/PigMarketUI.client.lua` + Studio `StarterPlayer.StarterPlayerScripts.UI.PigMarketUI`
- Added `14px` gap between `CoinPill` and `CloseButtonWrap`, dynamic `headerTitle` width clamp so title never collides with `CoinPill`, and right padding inside `CoinPill`.
- Replaced all remaining emojis (`🍎`, `🧪`, `🐷`, `♂`, `♀`) with uploaded Cozy Valley icons (`GameIcons.Wheat`, `GameIcons.Medicine`, `GameIcons.Pig`, `CoopBoothConfig.Icons.Male` / `Female`).
- Fixed `SuppliesScroll` `UIPadding` (`8/14/8/14`), `cardH` (`182`/`186`), `PriceRow`/`BuyRow` spacing, and narrow `TagPill`/`OwnedPill` clearance.

### C. Global UI Layout & Padding Audit Fixes (Synced to Repo + Studio)
- **`src/Client/UI/HudLayoutGuard.client.lua` & Studio `HudLayoutGuard`:** Added `{ "ChristmasEventUI", "WarningBanner" }` to `CHROME` so the Santa Sleigh warning banner hides whenever any modal (including `PiggyCollectionFrame`) is open.
- **`src/Client/UI/FarmLevelUI.client.lua` & Studio `FarmLevelUI`:** Added `UIPadding` (`6/10/6/14`) to `InfoPanel` `ScrollingFrame` (`bodyPad`) to prevent `UIStroke` clipping.
- **`src/Client/UI/NewSystemsUI.client.lua` & Studio `NewSystemsUI`:** Widened `StreakPill`–`CloseButton` gap to `14px`, widened `DayLabel` margins (`28px`), increased `Days1to6` padding (`6px`) and `LoginScroll` bottom padding (`12px`).
- **`src/Client/UI/AdminConsoleUI.client.lua` & Studio `AdminConsoleUI`:** Shifted `LoggedInAs` left (`1, -64, 0, 52`) to clear the `Close` medallion; added `UIPadding` (`6/8/6/12`) to Economy and Logs `ScrollingFrame`s.

---

## 3. Roblox Asset IDs Used (Existing Uploaded Cozy Valley Icons)
- Pig Mascot (`ICONS.Pig`): `rbxassetid://72375409549900`
- Glass Showcase Overlay: `rbxassetid://120413881543015`
- Milestone Chests (25/50/75/100%): `rbxassetid://91183444531371`, `rbxassetid://137491671968747`, `rbxassetid://97547041243325`, `rbxassetid://73665605737765`
- Milestone Gift Button Icon: `rbxassetid://82313713906019`
- Lock Icon: `rbxassetid://114885705637208`
- Rarity Badge Images (`RARITY_BADGE_IMAGES`): Common `103888024511281`, Uncommon `73611875261556`, Rare `129198051865868`, Epic `139922164057130`, Legend `78703723400675`, Special `85181414077741`, Secret `113855136748411`, Limited `125740558931352`

---

## 4. QA Verification Results (Roblox Studio Play Mode)
- **Console Output:** `0` Lua errors / `0` warnings across all tested modals.
- **`น้องหมูของฉัน` (`GameHUD.Modal`):** Verified via `screen_capture` — both `Matcha Sprout Pig` and `Sakura Blossom Pig` cards render completely (rarity badge, gender icon, stats, action buttons).
- **`สมุดสะสมหมู` (`PiggyCollectionUI`):** Verified via `screen_capture` + automated Client bounds check:
  - `Frame = (167, 98, 980x588)` | **`badFits = 0`** | **`overflows = 0`**
  - Verified Grid view, Recipes view (`สูตรลับหมู` / `ดูตารางหมู`), and Rarity tab switching (`ALL` / `UNCOMMON`).
  - Widened `Common` (`0.121`) and `Uncommon` (`0.141`) tab widths + set tab `fitText` max `14` so all 9 tabs stay single-line in both active and inactive states.
- **`ร้านอาหารและยา` (`PigMarketUI`):** Verified via `screen_capture` — clean `14px` gap between `CoinPill` (`1,924,632`) and `X` close button, `GameIcons` icons on tabs (zero emojis), zero clipped card strokes.

---

## 5. Pending Next Steps / Follow-Up
1. **Emoji Cleanup in Remaining Legacy UI Scripts (identified during UI audit):**
   - `NewSystemsUI.client.lua` (`🔒`, `★`, `🔥`)
   - `AdminConsoleUI.client.lua` (`⛔`, `⏳`, `⚠`, `☑☐`, `♂♀`, `★⚡`)
   - `GiftShopUI.client.lua` (`🎁` in 3 toasts)
   - `CandyCaneShopUI.client.lua` (`🎄`, `🍬`)
   - `OfflineProgressToast` (`🐷` in banner header)
   - `AdminAnnouncementUI` (`📢`, `⚠`)
2. **Optional:** Sync the full Studio `StarterPlayer.StarterPlayerScripts.UI.GameHUD` back to `src/Client/UI/GameHUD.client.lua` in git when ready.
3. **Publish** Version 703 manually in Roblox Studio when ready to go live.
