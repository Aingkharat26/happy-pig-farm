# Handoff: Santa Sleigh WarningBanner Readability & Fade Fix (2026-12-19)

## Status
- **Roblox Place**: `Raise a Piggy! [BETA]` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **Studio Save**: Saved to Roblox TeamCreate
- **Branch**: `DrNeet-DEV`

## Problem
In `ChristmasEventClient`, `WarningBanner` had `BackgroundTransparency = 1` and `showBanner()` tweened `banner.ImageTransparency` and `bannerText.TextTransparency` to `1` without tweening `bannerStroke.Transparency`, leaving dark maroon `UIStroke` text floating over the background below `TimerCard` and unreadable when fading or before the banner image loaded.

## Changes
- **`src/Client/Events/ChristmasEventClient.client.luau`** (synced to `StarterPlayerScripts.ChristmasEventClient`)
  - Added a solid crimson fallback background (`BackgroundColor3 = Color3.fromRGB(132, 24, 34)`, `BackgroundTransparency = 0.08`) with `UICorner(14)`, gold `UIStroke` border (`Color3.fromRGB(246, 198, 92)`), and `ClipsDescendants = true` on `WarningBanner`.
  - Added `UITextSizeConstraint` (`Min = 12`, `Max = 22`) and `TextWrapped = true` on `BannerText` so text stays cleanly inside the banner frame.
  - Updated `showBanner` with a `bannerSeq` counter and tweened `banner.BackgroundTransparency`, `banner.ImageTransparency`, `bannerBorder.Transparency`, `bannerText.TextTransparency`, and `bannerStroke.Transparency` together on fade-out.
