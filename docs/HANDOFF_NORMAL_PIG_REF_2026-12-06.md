# Hand-off: Cute 3D Normal Pig — Blender Orthographic Reference Set (2026-12-06)

## Status
- **Roblox Place / Studio**: No Roblox Studio scene or script changes made (concept & Blender orthographic modeling reference asset addition only).
- **Repository**: Added stylized 3D Normal Pig orthographic modeling references under `assets/pigs/references/NormalPig/`.

## Summary of Changes
Generated a consistent 6-view stylized 3D normal farm pig reference pack specifically formatted for Blender orthographic modeling (Front, Side, Top, Bottom, Back, and 3/4 Beauty view) with clean neutral studio lighting and matching scale across quadrants.

### Added Files
- `assets/pigs/references/NormalPig/NormalPig_Orthographic_4View.png` (`1024×1024`) — Full 2×2 orthographic turnaround sheet (Front, Side, Top, Bottom)
- `assets/pigs/references/NormalPig/NormalPig_Back_and_34View.png` (`1376×768`) — Companion Back orthographic & 3/4 beauty reference sheet
- `assets/pigs/references/NormalPig/NormalPig_Front.png` (`506×506`) — Cleanly cropped Front orthographic view (`Numpad 1`)
- `assets/pigs/references/NormalPig/NormalPig_Side.png` (`506×506`) — Cleanly cropped Side orthographic view (`Numpad 3`)
- `assets/pigs/references/NormalPig/NormalPig_Top.png` (`506×506`) — Cleanly cropped Top orthographic view (`Numpad 7`, snout facing `-Y`)
- `assets/pigs/references/NormalPig/NormalPig_Bottom.png` (`506×506`) — Cleanly cropped Bottom orthographic view (`Ctrl+Numpad 7`)
- `assets/pigs/references/NormalPig/NormalPig_Back.png` (`682×768`) — Cleanly cropped Back orthographic view (`Ctrl+Numpad 1`)
- `assets/pigs/references/NormalPig/NormalPig_34View.png` (`682×768`) — Cleanly cropped 3/4 beauty reference view

## QA / Verification
- Visually inspected both full turnaround sheets and individual cropped PNGs (`NormalPig_Front.png`, `NormalPig_Side.png`) to confirm zero divider seam bleed, consistent proportions across all 6 angles, clean shadowless neutral background (`#E6EAEF`), and matching `506×506` scale across the 4 primary orthographic slices.

## Pending Next Steps
- Block out and sculpt/subdivision-model the base Normal Pig mesh in Blender using the cropped PNGs.
- UV unwrap, bake PBR maps, rig, and export `.glb` for Happy Pig Farm when ready.
