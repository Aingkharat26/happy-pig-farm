# Hand-off Log — Roblox TextChatService Font Size & Window Scale Adjustment

- **Date**: 2026-12-17
- **Project**: Happy Pig Farm (`Place ID: 117448148254928`, `Universe ID: 10780225925`)
- **Studio Status**: Saved to Roblox TeamCreate (`version: 757`), Play mode verified with zero console errors.
- **Hotfix**: Replaced `Instance.new("ChatWindowMessageProperties")` with `ChatWindowConfiguration:DeriveNewMessageProperties()` inside `ChatStyler` (`TextChatService.OnIncomingMessage`).

---

## 1. Summary of Changes
- **Chat Font & Window Sizing**:
  - `TextChatService.ChatWindowConfiguration`: `TextSize`: `14` → `22`, `WidthScale`: `1` → `1.15`, `HeightScale`: `1` → `1.1`, warm dark backdrop (`RGB(24, 20, 32)`, `BackgroundTransparency = 0.25`)
  - `TextChatService.ChatInputBarConfiguration`: `TextSize`: `14` → `20`
  - `TextChatService.BubbleChatConfiguration`: `TextSize`: `16` → `20`
- **Colorful Chat & Player Tags (`StarterPlayer.StarterPlayerScripts.Controllers.ChatStyler`)**:
  - Wired into `StarterPlayer.StarterPlayerScripts.Main`.
  - Uses `TextChatService.OnIncomingMessage` with `ChatWindowMessageProperties` to render each player's Tag (`[ DEV ]` Gold gradient, `[ BETA TESTER ]` Neon gradient, or `CustomTag` with `Rainbow` / `RainbowUpper` / `Gold` / `Fire` / `Neon` / `Galaxy` / `BoldUpper` / custom hex color) + vibrant per-player name colors and crisp bright message text.
