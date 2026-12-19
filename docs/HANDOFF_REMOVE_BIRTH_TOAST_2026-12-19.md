# Remove PigBirthNotice Toast Banner · 2026-12-19

Saved in **Raise a Piggy! [BETA]** on 2026-12-19. Place `117448148254928`, universe `10780225925`, Team Create save updated.

## Summary of Changes

Removed the legacy top `PigBirthNotice` (`Birth`) toast banner (`"ลูกหมูเกิดแล้ว! · ..."`) that overlapped the `"ลิมิเต็ด"` HUD button when a piglet was born.

- **Modified**: `StarterPlayer.StarterPlayerScripts.Controllers.PigInspectController`
  - Removed `noticeGui` (`PigBirthNotice`), `toast` label, and the toast text/timer block inside `PigBirth.OnClientEvent`.
  - Kept the new per-rarity reveal card (`Shared.Modules.PigBirthRevealUI.Show(...)`) completely intact.
  - Note: `ReplicatedStorage.Shared.Config.PigInformationText` key `BreedBorn` was left untouched to avoid breaking any future references.

## Verification

- Confirmed `PigInspectController` has no remaining references to `PigBirthNotice` or the birth toast banner, and `PigBirthRevealUI` still triggers normally on `PigBirth`.
