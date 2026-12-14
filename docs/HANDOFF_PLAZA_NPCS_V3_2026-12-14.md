# Hand-off Log — Plaza Chibi NPCs v3 (1/6: Lily Complete) (2026-12-14)

## 1. Roblox Studio & Repo Status
- **Place**: `[BETA TEST] Raise a Piggy!` (Place ID: `117448148254928`, Universe ID: `10780225925`)
- **Branch**: `DrNeet-DEV` (`https://github.com/Aingkharat26/happy-pig-farm`)
- **Blender**: `5.3.0` (`C:\Program Files\Blender Foundation\Blender 5.3\blender.exe`, RTX 5060 Ti OPTIX)

---

## 2. Concept Art Sheets Generated (`assets/characters/concepts/`)
- `assets/characters/plaza_npcs_map_concept.jpg` — Plaza overview map with all 6 NPCs & pigs
- `assets/characters/concepts/01_Lily_Turnaround.jpg`
- `assets/characters/concepts/02_Pippa_Turnaround.jpg`
- `assets/characters/concepts/03_MayorHogwood_Turnaround.jpg`
- `assets/characters/concepts/04_MrCelebration_Turnaround.jpg`
- `assets/characters/concepts/05_FarmerBen_Turnaround.jpg`

---

## 3. Completed 3D Character: **Lily** (`Lily_v3` — Food & Item Shopkeeper)
- **Local Binaries (gitignored)**:
  - `assets/characters/Lily_v3/Lily.blend` (`3,177,118` B, 15 packed PBR textures)
  - `assets/characters/Lily_v3/Lily.glb` (`3,746,668` B, `COLOR_0: ABSENT`, 15 embedded textures, skinning + 3 animations)
- **Synced Repo Files (`assets/characters/Lily_v3/`)**:
  - `scripts/build_lily.py`
  - `textures/` (15 PBR PNGs)
  - `renders/Lily_Turnaround.png`, `renders/Lily_Hands5Fingers.png`, `renders/Lily_AnimPreview.png`
- **Geometry & Rig Metrics**:
  - Height: `1.214 m` (`Z = 0.0000`), Total: `35,236` tris across 10 meshes (max mesh `Lily_Hair`: `10,308` tris `< 20,000` Roblox limit).
  - Armature: `47` bones (`46` deform bones exported to `.glb`), **20 dedicated finger bones** (5 L + 5 R × 2 segments), QUATERNION rotations, 0 scale keys.
  - Animations (30 FPS Slotted Actions + muted NLA): `Idle` (60f), `Wave` (48f), `HappyBounce` (48f).
- **QA & Visual Audit (`qa-verifier`: PASS)**:
  - `qa_check.py --profile game`: `pass: true`, `0` errors (`unweighted_verts=0`, `verts_over_4_influences=0`, `zfighting=0`, `floating=0`).
  - `qa_check.py --profile roblox`: `pass: true`, `0` errors (`boundary_edges=0`, `ngons=0`).
  - `.glb` round-trip verified: 10 meshes, 46 deform bones, 20 finger bones, 3 actions, 15 images.

---

## 4. Pending Next Steps
- Awaiting user review of **Lily** (`Lily_v3`).
- Next characters queued one-by-one on approval: **Pippa** (P1), **Mayor Hogwood** (P2), **Mr. Celebration** (P2), **Farmer Ben** (P3), **Merry the Elf** (P3).
