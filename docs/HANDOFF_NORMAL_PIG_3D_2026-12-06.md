# Hand-off: Cute 3D Normal Pig — Blender 5.3 Asset, Rig, Animations & PBR Pipeline (2026-12-06)

## Status
- **Roblox Place / Studio**: Not yet uploaded to Roblox Studio / Open Cloud (local Blender 5.3 `.blend`, 2K baked PBR textures, `.glb`/`.fbx` exports, and Cycles renders complete and verified).
- **Repository**: Added reproducible Blender 5.3 scripts, 2K PBR textures, and renders under `assets/pigs/NormalPig/` (heavy `.blend`, `.glb`, `.fbx` binaries are generated locally and respected by `.gitignore`).

## Summary of Changes
Built the complete game-ready stylized 3D **Normal Pig** character asset in Blender 5.3 matching the 6-view reference pack (`assets/pigs/references/NormalPig/`) using `tools/blender-skills` (`blender-core`, `blender-retopology-uv`, `blender-pbr-materials`, `blender-character-rigging`, `blender-animation`, `blender-texture-baking`, `blender-asset-qa`, `blender-export-pipelines`, `blender-rendering`).

### Asset Inventory (`assets/pigs/NormalPig/`)
- **Scripts (tracked)**:
  - `assets/pigs/NormalPig/scripts/build_normal_pig.py` — Procedural/bmesh stylized 3D pig mesh (`NormalPig_Mesh`), SLIM UVs, bake-ready lookdev material (`M_NormalPig_Lookdev`), and hidden aligned `References` collection.
  - `assets/pigs/NormalPig/scripts/rig_and_animate_normal_pig.py` — 24-bone quadruped game armature (`NormalPig_Armature`), clean normalized skin weights, and 3 looping 30 fps actions (`Idle`, `Walk`, `HappyHop`) via Blender 5.3 Action/slot/channelbag API + NLA tracks.
  - `assets/pigs/NormalPig/scripts/qa_bake_export_render.py` — 2K OPTIX GPU PBR bake, `M_NormalPig_Baked` wiring, `qa_check.py` validation, `.glb`/`.fbx` export + fresh-scene re-import verification, and Cycles studio renders.
- **Baked 2K PBR Textures (tracked)**:
  - `assets/pigs/NormalPig/textures/T_NormalPig_Color.png` (`2048×2048`, sRGB, `145.2 KB`)
  - `assets/pigs/NormalPig/textures/T_NormalPig_Roughness.png` (`2048×2048`, Non-Color, `926.8 KB`)
  - `assets/pigs/NormalPig/textures/T_NormalPig_Normal.png` (`2048×2048`, Non-Color, `167.9 KB`)
  - `assets/pigs/NormalPig/textures/T_NormalPig_AO.png` (`2048×2048`, Non-Color, `1,602.0 KB`)
- **Renders (tracked)**:
  - `assets/pigs/NormalPig/renders/NormalPig_Hero_34.png` (`1280×1280` Cycles OPTIX)
  - `assets/pigs/NormalPig/renders/NormalPig_Ortho_4View_Render.png` (`1600×1600` 2×2 Front/Side/Top/Bottom Cycles OPTIX)
  - `assets/pigs/NormalPig/renders/NormalPig_Rig_Poses.png` (`Idle` / `Walk` / `HappyHop` pose proof)
  - `assets/pigs/NormalPig/renders/NormalPig_QA_ContactSheet.png` (3×2 Workbench review via `review_shots.py`)
- **Local Binaries (gitignored)**:
  - `assets/pigs/NormalPig/NormalPig.blend` (final rigged, animated, baked PBR scene)
  - `assets/pigs/NormalPig/NormalPig_Mesh.blend` (clean pre-rig mesh scene)
  - `assets/pigs/NormalPig/exports/NormalPig.glb` (`3,060.9 KB` — embedded 2K PBR + 24 bones + 3 actions)
  - `assets/pigs/NormalPig/exports/NormalPig.fbx` (`2,263.0 KB` — 24 bones + 3 actions)

## QA & Verification Results
- **`qa_check.py` (`game` & `roblox` profiles)**: **`pass: true`, 0 errors, 0 warnings**
  - Geometry: `5,628` verts, `5,606` quads (`11,212` tris), `0` n-gons, `0` non-manifold/flipped/z-fighting/floating/duplicate/enclosed issues.
  - Bounds & Scale: `0.7535 × 1.3064 × 1.0000 m`, applied scale `(1, 1, 1)`, facing `-Y`, hoof soles at exact `Z = 0.0`.
  - UVs: Single `UVMap`, `0.0%` OOB, `0` zero-area faces, `0.11%` coarse overlap, `55.3%` coverage.
- **Rig & Animation QA**:
  - `rig_check.py`: `pass: true`, `0` errors (`24` bones: `Root` + `23` deform; `0` unweighted verts; `0` verts `>4` influences; `0` unnormalized; eyes weighted 100% rigid to `Head`).
  - `loop_check.py`: All 3 clips loop cleanly (`loops: true`, `0` pops, `0` hitches) — `Idle` (`1–60`, 2.00s), `Walk` (`1–32`, 1.07s), `HappyHop` (`1–40`, 1.33s).
- **Export Re-Import Verification**:
  - Both `NormalPig.glb` and `NormalPig.fbx` re-imported into clean Blender 5.3 scenes confirming `11,212` tris, `24` bones at `(1, 1, 1)` scale, `M_NormalPig_Baked`, and all 3 animations (`Idle`, `Walk`, `HappyHop`).

## Pending Next Steps
- Optional: Import `assets/pigs/NormalPig/exports/NormalPig.glb` or `NormalPig.fbx` into Roblox Studio (or upload via Open Cloud) to assign a Roblox Asset ID and hook into the base pig template.
- Optional: Add extra actions (e.g., `Eat`, `Sleep`, `ShowerShake`) or breed color variants reusing `NormalPig.blend` and `UVMap`.
