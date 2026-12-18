# Handoff: Hide Expedition TravelStrip & TravelPill Behind Open Modals (2026-12-19)

## Status
- **Roblox Place**: `Raise a Piggy! [BETA]` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **Studio Save**: Saved to Roblox TeamCreate
- **Branch**: `DrNeet-DEV`

## Problem
On mobile (phone landscape), the Expedition `TravelPill` / `TravelStrip` anchored at bottom-center overlapped the bottom action buttons of `FarmCareStation.Trough` ("รางอาหารและน้ำ") and other open modals.

## Changes
- **`src/Client/UI/HudLayoutGuard.client.lua`** (synced to `StarterPlayerScripts.UI.HudLayoutGuard`)
  - Added `{ "ExpeditionUI", "TravelStrip" }` and `{ "ExpeditionUI", "TravelPill" }` to `CHROME` so `HudLayoutGuard` automatically hides them whenever any modal panel (`PANELS` / `PANEL_GUIS`, including `FarmCareStation.Trough`) is open and restores them when closed.
- **`src/Client/UI/ExpeditionUI.client.lua`** (synced to `StarterPlayerScripts.UI.ExpeditionUI`)
  - Added `anyOtherModalOpen()` check inside `renderStrip()` so periodic expedition ticks do not re-show `TravelStrip` or `TravelPill` while another modal is open.
