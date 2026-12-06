---
description: Mandatory Hand-off documentation and GitHub sync rule for Happy Pig Farm
---

# Happy Pig Farm — Hand-off & GitHub Sync Rule

Every time you modify, fix, or add assets, scripts, UI, or Roblox Studio configurations in this repository, you **MUST** perform these steps before finishing the task:

1. **Update / Create Hand-off Documentation**:
   - Write or update a dated hand-off log in `docs/` (e.g., `docs/HANDOFF_<TOPIC>_YYYY-MM-DD.md` or `docs/HANDOFF_LOG_YYYY-MM-DD.md`), and update `README.md` if new assets, scripts, or Roblox Asset IDs are added.
   - Include: Roblox Place/Universe/Studio status, summary of changes, exact file paths / Studio instance paths, Roblox Asset IDs, QA/test results, and pending next steps.

2. **Respect `.gitignore`**:
   - Keep `.md`, `.lua`, `.py`, `.json`, `.rbxmx`, and `.png` textures/renders/UI assets organized under `assets/`, `docs/`, and `tools/`. Do **not** force-add heavy binaries excluded by `.gitignore` (`.blend`, `.glb`, `.fbx`).

3. **Commit & Push to `origin/DrNeet-DEV` (`https://github.com/Aingkharat26/happy-pig-farm`)**:
   - Ensure you are on branch `DrNeet-DEV`, stage, commit with a clear message, and push to `origin/DrNeet-DEV`. Do **not** push directly to `main` unless explicitly requested.
   - If `git push` cannot complete non-interactively due to credential prompt, inform the user to push via **Fork**.
