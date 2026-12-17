# Hand-off Log — Co-op Booth Unlimited Host Fee for All Rarities (2026-12-17)

## 1. Studio / Place Status
- **Place ID**: `117448148254928` (Happy Pig Farm)
- **Saved Version**: `780` (TeamCreate, Saved to Roblox)
- **Play Mode QA**: Passed with 0 script errors.

## 2. Summary of Changes
- **`ReplicatedStorage.Shared.Config.CoopBoothConfig`**:
  - Added `UnlimitedHostFee = true` and removed the `HostFeeMax` cap across all rarities (`Common`..`Secret`), keeping `SystemFee` intact.
- **`ServerScriptService.Services.CoopBoothService`**:
  - Updated `OpenBooth` validation to accept any finite non-negative integer `HostFee >= 0` without checking `requested > fee.HostFeeMax`.
- **`StarterPlayer.StarterPlayerScripts.UI.CoopBoothUI`**:
  - Removed `math.clamp(..., 0, fee.HostFeeMax)` in `hostCalc()` and updated the summary text to `ค่าระบบ X • ค่าเจ้าของ: ตั้งได้ไม่จำกัด` (`Host Fee: Unlimited`).
  - Removed the upper clamp on `+` and replaced the `MAX` button with `+10K` for quick increments.

## 3. Modified Studio Instances
- `ReplicatedStorage.Shared.Config.CoopBoothConfig` (`ModuleScript`)
- `ServerScriptService.Services.CoopBoothService` (`ModuleScript`)
- `StarterPlayer.StarterPlayerScripts.UI.CoopBoothUI` (`LocalScript`)
