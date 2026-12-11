---
name: happy-pig-pipeline
description: >-
  Fast-start Blender 5.3 and Roblox Studio workflow for creating or updating Happy Pig Farm
  pig breeds from NormalPig.blend. Use this skill whenever building a new pig breed, sculpting
  3D pig props, baking 2K PBR textures, running pig QA/renders, or exporting .glb/.fbx/clips.
---

# Happy Pig Farm — Fast-Start Pig Breed Pipeline

Skip re-reading all `tools/blender-skills/skills/blender-*/SKILL.md` manuals and legacy 1,700-line breed scripts. Start here + read [PIG_BASE_REFERENCE.md](../../../docs/PIG_BASE_REFERENCE.md) once for all exact `NormalPig.blend` coordinates, 24-bone motion envelopes, QA thresholds, Roblox Studio Phase B Cookbook, and Swarm token-saving rules.

Only consult a specialized `tools/blender-skills/skills/blender-*/SKILL.md` if troubleshooting an error or introducing a new Blender technique not covered by `tools/pig_pipeline/`.

---

## 4-Step Fast-Path Workflow

### Step 1 — Write ONLY a Short `build_<species>_pig.py` (~300–400 lines)
Place at `assets/pigs/<Species>/scripts/build_<species>_pig.py` and import `tools/pig_pipeline` (**do NOT copy** `qa_bake_export_render.py` or `export_roblox_clips.py` into each breed folder — invoke `tools/pig_pipeline/` directly in Steps 2–3):
```python
import os, sys
sys.path.insert(0, r"C:\Users\mketc\OneDrive\Documents\HappinessPig\tools")
from pig_pipeline import pig_common as pc
```
Use the shared helpers instead of rewriting boilerplate:
1. `ob, arm, col = pc.load_normal_pig_base("<Species>")` — loads read-only `NormalPig.blend`, renames mesh/armature/action slots, sets REST pose.
2. `parts = pc.classify_pig_islands(ob)` and `body_bvh = pc.build_body_only_bvh(ob, parts["body"]["verts"])`.
3. Sculpt 3D props (embed prop bases **3–5 mm** inside the body so `qa_check` reports 0 floating islands; stay within `<= 20,000` total tris; respect ear clearance `|X| <= 0.090` for `Head` props).
4. Rig props cleanly:
   - Rigid head/spine props: `pc.assign_rigid_bone_weights(prop_ob, "Head")`
   - Draped torso props: `pc.transfer_knn_weights(prop_ob, ob, parts["body"]["verts"], allowed_bones=pc.TORSO_BONES)`
   - Per-leg props: isolate with `pc.LEG_BONE_GROUPS["FL"|"FR"|"BL"|"BR"]`
5. Pack single non-overlapping 2K UV atlas: `pc.pack_props_uv_atlas(ob, prop_objects)` (base pig in `U ∈ [0.01, 0.78]`, props in `U ∈ [0.80, 0.99]`).
6. Join & normalize: `pc.join_props_and_normalize_weights(ob, prop_objects, limit=4)`.
7. Build lookdev material `M_<Species>_Lookdev` using `pc.find_node()`, `pc.srgb_to_linear()`, `pc.mix_rgba()`, `pc.mul_math()`, and `PartBase`/`PartMask`/`IslandMask`/`PropData` color attributes.
8. Verify animated clipping (`pc.check_pose_clearance(...)` across `Idle`/`Walk`/`HappyHop`), optionally render a fast lookdev check (`pc.render_fast_preview(...)`), and save `assets/pigs/<Species>/<Species>.blend`.

Run headlessly (PowerShell 5.1):
```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python-exit-code 1 `
  -P assets/pigs/<Species>/scripts/build_<species>_pig.py -- --check-poke
```

### Step 2 — Bake 2K PBR, QA, Render, Export & Verify in One Command
```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python-exit-code 1 `
  -P tools/pig_pipeline/bake_export_render.py -- `
  --blend assets/pigs/<Species>/<Species>.blend --species <Species> --stage all
```
- Pass `--no-metallic` for purely dielectric breeds (no gold/metal parts).
- Stages run automatically in order: `bake` (2K Cycles OPTIX 5-map PBR → `M_<Species>_Baked`) → `qa_final` (`qa_check` `game` & `roblox`, `rig_check` `game` + `0` Root weights, `loop_check` on all clips) → `render` (`Hero_34`, `Ortho_4View_Reference`, `QA_ContactSheet`) → reload `.blend` → `export` (in-memory `color_attributes` strip + `.glb`/`.fbx`) → `verify_export` (binary GLB JSON `COLOR_0: ABSENT` + ORM + fresh-scene GLB/FBX re-import).

### Step 3 — Export Roblox Animation Clips JSON
```powershell
& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python-exit-code 1 `
  -P tools/pig_pipeline/export_clips.py -- `
  --blend assets/pigs/<Species>/<Species>.blend --species <Species>
```
Writes `assets/pigs/<Species>/exports/<Species>_RobloxClips.json` (`01_Idle`, `02_Walk`, `06_HappyJump`).

### Step 4 — Visual QA, Roblox Studio Phase B & Git Sync
1. Visually inspect all 3 rendered PNGs (`<Species>_Hero_34.png`, `<Species>_Ortho_4View_Reference.png`, `<Species>_QA_ContactSheet.png`) using `read_file` before declaring Blender work done.
2. **Roblox Studio / Open Cloud (MCP Subagent Only)**: Never assign Studio/Open Cloud to a `/swarm` worker (swarm workers lack `Roblox_Studio` MCP access). Run Phase A + Phase B via one reused `define_subagent(EnableMCPTools=true, EnableWriteTools=true)` following the **Section 7 Phase B Cookbook** in [PIG_BASE_REFERENCE.md](../../../docs/PIG_BASE_REFERENCE.md) (`POST /assets/v1/assets` with `creator.userId = "124810140"`, `Scale = 3.05`, `MinY = 0.0000`, `mesh.TextureID = sa.ColorMap`, `PortraitUseTextureID = true`, distinct `sa.MetalnessMap`, 3 Studio scripts, `CircularStonePlaza` + `AdminPanelAction("GivePig")` Playtest, clean Edit workspace, `save_place`). Note: **`P021` is already taken** by `Special/CelestialStarPrincessPig`.
3. **Git Push Guard**: Stage only non-binary files on `DrNeet-DEV` (never `.blend`/`.glb`/`.fbx`) and always run `$env:GIT_TERMINAL_PROMPT="0"; git push origin DrNeet-DEV` so Windows GCM never hangs; if credentials are required, inform the user to push via **Fork**.

---

## Critical Gotchas
- **Never touch `NormalPig.blend` on disk** (strictly read-only) and **never clobber an open live Blender session** (always run `blender -b --factory-startup`).
- **Never save `.blend` after stripping `color_attributes`**; `bake_export_render.py` reloads the saved `.blend` before stripping in memory.
- **Locale-safe nodes**: Always look up nodes by `n.type` via `pc.find_node()`, never by localized `n.name`.
- **No floating parts**: Embed every attached 3D prop 3–5 mm into its host mesh (`qa_check` flags gaps `> 2 mm` as errors).
- **No `Root` bone weights**: Always use `pc.TORSO_BONES` (excludes `Root`) for torso kNN weights so Roblox never rejects root-weighted vertices.
