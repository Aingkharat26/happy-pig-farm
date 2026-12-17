# Hand-off Log — Daily Login Auto-Popup on Every Join (2026-12-17)

## 1. Studio / Place Status
- **Place ID**: `117448148254928` (Happy Pig Farm)
- **Saved Version**: `777` (TeamCreate, Saved to Roblox)
- **Play Mode QA**: Passed with 0 script errors.

## 2. Summary of Changes
- **`StarterPlayer.StarterPlayerScripts.UI.NewSystemsUI`**:
  - Updated the join auto-popup block (previously gated by `if st and not st.ClaimedToday and current == nil`) to call `openLogin()` after `5s` whenever `current == nil`, so the **Daily Login** modal pops up automatically on every join regardless of whether today's reward was already claimed.

## 3. Modified Studio Instances
- `StarterPlayer.StarterPlayerScripts.UI.NewSystemsUI` (`LocalScript`)
