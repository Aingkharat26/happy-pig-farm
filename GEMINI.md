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

3. **Commit & Push to `origin/DrNeet-DEV` (`https://github.com/Aingkharat26/raise-a-piggy`)**:
   - Ensure you are on branch `DrNeet-DEV`, stage, commit with a clear message, and push to `origin/DrNeet-DEV`. Do **not** push directly to `main` unless explicitly requested.
   - If `git push` cannot complete non-interactively due to credential prompt, inform the user to push via **Fork**.

## 3. UI Layout & Cozy Valley Theme Rule

Every UI modal, panel, or HUD created or updated in this repository **MUST** follow these standards:

1. **Never Clip Borders or Overflow Containers**:
   - Always add `UIPadding` (at least `4-8px`, plus extra right padding `12-16px` when a scrollbar is present) inside every `ScrollingFrame` or card list so `UIStroke` borders never clip at container edges.
   - Size `UIGridLayout` / `UIListLayout` cells cleanly within padded bounds, and use `fitText` / `TextTruncate` so text never overflows or overlaps badges/buttons.
   - Visually verify in Roblox Studio Play mode (`screen_capture`) that no borders, cards, or text are clipped.

2. **Consistent Cozy Valley Theme (Warm Wood & Cream — Never Dark/Black)**:
   - Match the game's primary UI theme (`GameHUD` / `PigInformation`):
     - **Panel**: Warm cream (`RGB(255, 246, 224)` to `RGB(246, 230, 198)`) with warm wood outer stroke (`RGB(132, 74, 34)`).
     - **Header Bar**: Warm honey-orange gradient (`RGB(246, 174, 52)` -> `RGB(224, 128, 32)`) with white/cream title and red close button (`RGB(224, 68, 76)`).
     - **Inner Containers / Grids**: Warm parchment (`RGB(246, 230, 198)`) with tan stroke (`RGB(184, 132, 78)`).
     - **Cards & Text**: Crisp white (`RGB(255, 255, 255)`) or soft cream cards with dark wood primary text (`RGB(72, 38, 16)`) and warm brown secondary text (`RGB(132, 86, 48)`). Do **not** use dark navy or black modal backgrounds.

3. **No Emoji — Generated Icons Only (owner rule, 2026-12-15, applies to every task)**:
   - Never put emoji (🐷 🧬 💰 ⚡ ⏳ 🔔 🎉 ✅ ⭐ ♂ ♀ …) in any in-game text: GUIs, buttons, billboards, SurfaceGuis, toasts, announcements, chat/system messages.
   - Every icon must be a **newly generated image** in the Cozy Valley sticker style (cream outer border, thick dark-brown outline, flat two-tone fill, soft white highlight — see `HappyPigFarm_UI_Assets/icons`, `AdminUI_Icons`, `assets/ui/coop_booth`), uploaded to Roblox and shown with `ImageLabel`/`ImageButton` + `rbxassetid://`.
   - Save the PNGs under `assets/ui/<feature>/`, keep the generator script in `tools/`, and list every asset ID in the Hand-off entry.

## Modelling rule (owner, 2026-12-20)

กฎ: **ห้ามปั้นโมเดลจาก Roblox** (ห้ามประกอบของที่มองเห็นในเกมจาก Part / Union / WedgePart / CSG ใน Studio) — **ให้ปั้นโมเดลจากข้างนอกเท่านั้น** (Blender หรือโปรแกรม 3D ภายนอก) แล้ว export (glb/fbx) อัปโหลดเป็น MeshPart/Model เข้าเกม และเก็บสคริปต์/ไฟล์ต้นฉบับไว้ใน repo.

Rule: never build visible in-game models out of Roblox Parts/Unions/CSG in Studio. Model every visible asset outside Roblox (Blender or another external 3D tool), export it and import it as MeshParts. Roblox Parts are allowed only for invisible helpers (InvisibleWall, TeleportTarget, prompt/SurfaceGui holders, hitboxes). Keep the build script or source file in the repo.