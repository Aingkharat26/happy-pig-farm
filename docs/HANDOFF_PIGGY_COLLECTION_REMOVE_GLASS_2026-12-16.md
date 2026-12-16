# Hand-off Log — Remove Glass Overlay from Piggy Collection Showcase

- **Date**: 2026-12-16
- **Project**: Happy Pig Farm (`Place ID: 117448148254928`, `Universe ID: 10780225925`)
- **Studio Status**: Saved to Roblox TeamCreate (`version: 743`), Play mode started, zero console errors.

---

## 1. Summary of Changes
- Removed the `GlassFrontOverlay` (`ImageLabel` using `rbxassetid://120413881543015`) from `GlassShowcase` inside the Piggy Collection right-hand details panel, leaving the sky-blue gradient background frame (`GlassShowcase`) and 3D `ViewportFrame` (`PigPortrait3D.Mount`) clean without the glass box overlay.

## 2. Modified Studio Script
- `StarterPlayer.StarterPlayerScripts.UI.GameHUD` (removed `glassFront` / `GlassFrontOverlay` creation block inside `GlassShowcase` when `selFound` is true)

## 3. Verification
- Saved place to Roblox (`version: 743`).
- Started Play mode and checked Studio console output: no errors or warnings from `GameHUD`.
