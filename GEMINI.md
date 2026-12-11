---
description: Mandatory Blender Skills, Hand-off documentation, and GitHub sync rules for Happy Pig Farm
---

# Happy Pig Farm — Mandatory Rules

## 1. Blender Skills & Fast-Start Pig Pipeline Rule

### 1A. Happy Pig Breed Creation / Updates (Fast-Start Path)
When creating or updating Happy Pig Farm pig breeds from `NormalPig.blend`:
- Start directly with **`docs/PIG_BASE_REFERENCE.md`**, the workspace skill **`.agents/skills/happy-pig-pipeline/SKILL.md`**, and the shared library **`tools/pig_pipeline/`** (`pig_common.py`, `bake_export_render.py`, `export_clips.py`).
- Do **not** waste cold-start time re-reading all `tools/blender-skills/skills/blender-*/SKILL.md` files, re-reading legacy 1,700-line breed scripts, or re-measuring `NormalPig.blend` geometry/bones/animations; only consult a specific `tools/blender-skills/skills/blender-*` skill when troubleshooting an error or introducing a new technique not covered by the kit.

### 1B. General Non-Pig Blender Tasks
For any non-pig Blender task (environments, UI 3D props, custom rigs, new shaders/pipelines):
- Start with `tools/blender-skills/skills/blender-core/SKILL.md` and route to the specialized `blender-*` skills for the task (e.g., `blender-sculpting`, `blender-retopology-uv`, `blender-pbr-materials`, `blender-character-rigging`, `blender-animation`, `blender-texture-baking`, `blender-export-pipelines`, `blender-rendering`).

### 1C. Mandatory QA & Safety Rules (ALL Blender Tasks)
- Always run the full QA gate (`qa_check.py --profile roblox` & `game`, `rig_check.py`, `loop_check.py`, binary `.glb` `COLOR_0: ABSENT` verification, and visual verification via `look` or headless renders) before calling any Blender change done (`tools/pig_pipeline/bake_export_render.py --stage all` runs all automated checks).
- Never clobber or wipe the user's open live Blender session; run batch builds headlessly via `blender -b --factory-startup --python-exit-code 1` and treat `assets/pigs/NormalPig/NormalPig.blend` as strictly read-only.

## 2. Hand-off & GitHub Sync Rule

Every time you modify, fix, or add assets, scripts, UI, or Roblox Studio configurations in this repository, you **MUST** perform these steps before finishing the task:

1. **Update / Create Hand-off Documentation**:
   - Write or update a dated hand-off log in `docs/` (e.g., `docs/HANDOFF_<TOPIC>_YYYY-MM-DD.md` or `docs/HANDOFF_LOG_YYYY-MM-DD.md`), and update `README.md` if new assets, scripts, or Roblox Asset IDs are added.
   - Include: Roblox Place/Universe/Studio status, summary of changes, exact file paths / Studio instance paths, Roblox Asset IDs, QA/test results, and pending next steps.

2. **Respect `.gitignore`**:
   - Keep `.md`, `.lua`, `.py`, `.json`, `.rbxmx`, and `.png` textures/renders/UI assets organized under `assets/`, `docs/`, and `tools/`. Do **not** force-add heavy binaries excluded by `.gitignore` (`.blend`, `.glb`, `.fbx`).

3. **Commit & Push to `origin/DrNeet-DEV` (`https://github.com/Aingkharat26/happy-pig-farm`)**:
   - Ensure you are on branch `DrNeet-DEV`, stage, commit with a clear message, and push to `origin/DrNeet-DEV`. Do **not** push directly to `main` unless explicitly requested.
   - If `git push` cannot complete non-interactively due to credential prompt, inform the user to push via **Fork**.
