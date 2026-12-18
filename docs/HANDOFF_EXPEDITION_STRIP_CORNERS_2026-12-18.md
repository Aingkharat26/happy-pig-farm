# Handoff: Expedition TravelStrip Rounded Corner Clipping Fix (2026-12-18)

## Status
- **Roblox Place**: `Raise a Piggy! [BETA]` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **Studio Save**: Saved to Roblox TeamCreate (version `840`)
- **Branch**: `DrNeet-DEV`

## Problem
On the Expedition `TravelStrip` banner (shown across all expedition zones/maps), the 21:9 panning scene image (`Pan`) poked out with sharp 90-degree top-left and top-right corners over the 16 px rounded border (`UICorner` + `UIStroke`), because Roblox `Frame.ClipsDescendants` only clips to an axis-aligned rectangle rather than `UICorner`.

## Changes
- **File**: `src/Client/UI/ExpeditionUI.client.lua` (synced to `game.StarterPlayer.StarterPlayerScripts.UI.ExpeditionUI` in Studio)
  - Wrapped `Scene` (containing `Pan` and `Wind1..Wind6`) inside a `CanvasGroup` (`SceneClip`, `Size = UDim2.fromScale(1, 1)`) with `UICorner(16)` so the panning scene image clips cleanly to the rounded top corners of `TravelStrip` across all zones while keeping the seam above `BottomBar` straight.
  - Moved `Airship` (`PigDeck` / `PigPortrait3D` ViewportFrames), `RunSwitch`, `PartyTag`, `Collapse`, and `IncidentBtn` into a separate transparent `SceneFg` frame (`ZIndex = 2`) outside the `CanvasGroup` so 3D `ViewportFrame` portraits are unaffected.
  - Moved the 3 px `C.Wood` `UIStroke` onto a top-level `BorderOverlay` frame (`ZIndex = 20`, `UICorner(16)`) so the border renders crisply above the clipped scene.
  - Nudged `Collapse` to `UDim2.new(1, -52, 0, 12)` and `IncidentBtn` to `UDim2.new(1, -102, 0, 10)` for balanced breathing room inside the top-right corner.

## QA / Verification
- Verified in Roblox Studio Playtest (`Client` view) with `TravelStrip` visible: top-left, top-right, bottom-left, and bottom-right corners clip cleanly inside the 16 px `C.Wood` border with no square image bleed and crisp seam above `BottomBar`.
