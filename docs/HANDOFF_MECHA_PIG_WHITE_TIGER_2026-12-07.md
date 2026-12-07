# Hand-off — Transforming Robotic Pig ↔ Robotic White Tiger (Blender 5.3 Native)

- **Date**: 2026-12-07
- **Tooling**: Blender `5.3.0` Native ONLY (`bpy`, `bmesh`, Armatures, Constraints, Drivers, Modifiers, Shader Nodes, Geometry Nodes, Slotted Actions — zero external tools or paid add-ons)
- **Roblox Studio Status**: Blender-only deliverable (not imported to Roblox Studio; Place `[BETA TEST] HAPPY PIG FARM` unchanged at `Version 429`)
- **Primary Editable Deliverable (Local)**: `D:\ModelPigHappyPigFarm\Mecha_Pig_White_Tiger_Transformer\Mecha_Pig_White_Tiger_Transformer.blend` (`1,047,576` bytes, compressed, Frame 1 / `Full_Transformation_Loop` active)
- **Mirrored Repo Assets (Non-Binary)**:
  - Scripts: `assets/pigs/MechaPigWhiteTiger/scripts/` (`step01_scene_materials.py` .. `step05_animations.py`)
  - Showcase Renders (`1280×720` EEVEE AgX): `assets/pigs/MechaPigWhiteTiger/renders/` (`01_Pig_Form.png`, `02_Mid_Transform_VFX.png`, `03_Tiger_Form.png`, `04_Tiger_Roar_VFX.png`)

---

## 1. Scene Architecture & Verified Metrics

| Metric | Verified Value |
|---|---|
| Blender Version / Render Engine | Blender `5.3.0` / `BLENDER_EEVEE` (`AgX - Medium High Contrast`, GPU Cycles ready) |
| Frame Rate | `30 FPS` |
| Total Scene Objects | `114` (`96` hard-surface robot meshes + `1` armature + `1` control handle + `10` VFX objects + `5` lighting/floor + `1` camera) |
| Evaluated Robot Triangles | `94,124` tris across `96` rigid hard-surface meshes |
| Pig Form Bounds (`TransformAmount = 0.0`, f=1) | `0.740 × 1.428 × 0.896 m` (`minZ = 0.0012 m`, flush on ground plane) |
| Tiger Form Bounds (`TransformAmount = 1.0`, f=211) | `0.866 × 2.624 × 1.155 m` (`minZ = 0.0014 m`, flush on ground plane) |
| Armature (`ARM_MechaPigTiger`) | `159` bones across 3 Bone Collections (`Controls`, `Mechanisms`, `IK_Solvers`) |
| Drivers | `571` total drivers — **`0` invalid** |
| Materials | `16` procedural PBR & emissive VFX materials (including `TransformAmount`-driven `M_Armor_TigerStriped`) |
| Timeline Markers | `13` phase markers across `Full_Transformation_Loop` (`f 1..481`) |

### Outliner Collections (10)
1. `01_Mechanical_Armor` — Curved white-and-black dorsal clamshells, flanks, teardrop shoulder/hip armor plates with silver rotary hubs, and retractable physical black tiger stripe ribs.
2. `02_Internal_Mechanisms` — 5-segment extendable vertebral spine (`Spine_01`–`Spine_05`), recessed cyan energy rails, glowing chest `Mech_Energy_Core`, `DAMPED_TRACK` dual spine hydraulic pistons, counter-rotating core & shoulder/hip spur gears, and rotary joint drums.
3. `03_Head_Components` — Sculpted cranium with black panda-pig eye visor mask, hinged forehead crown, flat-fronted split metallic pig snout (`Snout_Left`, `Snout_Right`), emerging tiger muzzle & faceted nose, articulated jaw (`Jaw_CTRL`), retractable upper/lower chrome fangs on concealed titanium actuator rails, expanding cheeks, glowing icy-blue almond eyes, fierce rotating brows, and folding cupped ears (`Ear_Left`, `Ear_Right`).
4. `04_Leg_Components` — All 4 telescopic legs (`Front_Leg_Left/Right`, `Rear_Leg_Left/Right`), sliding chrome piston rods + muscular tiger-striped gauntlets, circular rotary elbow/knee/ankle hubs, split black metallic pig hooves unfolding upward into ankle guards, expanding 4-toe tiger paws, and retractable curved chrome claws.
5. `05_Tail_Components` — 10 banded capsule segments (`Tail_01`–`Tail_10`) coiled into a cute spiral pig tail (`t = 0.0`) and uncoiling into a bold C-curved black-and-white tiger tail (`t = 1.0`).
6. `06_Armature` — Unified mechanical rig `ARM_MechaPigTiger` (`Root_CTRL` master root, rigid `BONE` parenting for zero rubber deformation, stretchy 2-bone IK paired with non-scaling telescopic cylinders/pistons).
7. `07_Transformation_Controls` — Viewport `CTRL_TransformAmount_Handle` tracking `TransformAmount`.
8. `08_VFX` — Native Geometry Nodes icy-blue electrical arcs (`GN_ElecArcs`), mechanical lock sparks (`GN_LockSparks`), piston steam (`GN_MechSteam`), 3 counter-rotating segmented holographic energy rings (`VFX_HoloRing_01..03`), circular ground shockwave (`VFX_Shockwave_Ring`), and 3 tiger-run blue energy speed trails (`VFX_RunTrail_L/R/Tail`).
9. `09_Lighting` — 3-point + top softbox studio lighting + reflective `Studio_Floor`.
10. `10_Preview_Camera` — Hero `50mm` 3/4 framing camera.

---

## 2. Interactive Transformation Control (`TransformAmount`)

Select `ARM_MechaPigTiger` → enter **Pose Mode** → select `Root_CTRL` → open **Properties ▸ Bone ▸ Custom Properties** (or Sidebar `N` ▸ Item ▸ Properties):
- **`TransformAmount`** (`0.0` → `1.0`):
  - `0.0` = Compact Robotic Pig Form
  - `0.5` = Mid Mechanical Transformation (lifted dorsal armor, exposed spinning gears/pistons/energy core, holographic rings & arcs)
  - `1.0` = Powerful Robotic White Tiger Form (extended spine, bold black tiger stripes revealed via shader + physical ribs, prowling legs, unfolded paws & chrome claws, long C-curved tail)
- **`EnergyPulse`** (`0.0` → `1.0`): Triggers eye/core overdrive glow, crackling blue electrical arcs, and circular ground shockwave (`p > 0.38`).
- **`RunTrailAlpha`** (`0.0` → `1.0`): Activates blue electrical energy speed trails during Tiger Run.
- *(Note: Disconnect or mute the active Action in Action Editor when scrubbing `TransformAmount` manually.)*

---

## 3. Animation Actions (10 Named Actions, 30 FPS, Fake User = `True`)

| # | Action Name | Frames | Duration | Type | Loop QA (`loop_check.py`) |
|---|---|---:|---:|---|---|
| 1 | `Pig_Idle` | `1..91` | `3.0 s` | Seamless Loop | `0` pops |
| 2 | `Pig_Walk` | `1..37` | `1.2 s` | Seamless Loop | `0` pops |
| 3 | `Pig_Run` | `1..25` | `0.8 s` | Seamless Loop | `0` pops |
| 4 | `Transform_Pig_To_Tiger` | `1..151` | `5.0 s` | Phased Transform (7 beats + Roar) | One-shot |
| 5 | `Tiger_Idle` | `1..91` | `3.0 s` | Seamless Loop | `0` pops |
| 6 | `Tiger_Walk` | `1..43` | `1.4 s` | Seamless Loop | `0` pops |
| 7 | `Tiger_Run` | `1..25` | `0.8 s` | Seamless Loop (w/ blue trails) | `0` pops |
| 8 | `Tiger_Roar` | `1..61` | `2.0 s` | Mechanical Roar + Shockwave | One-shot |
| 9 | `Transform_Tiger_To_Pig` | `1..151` | `5.0 s` | Complete Reverse Transform | One-shot |
| 10 | `Full_Transformation_Loop` | `1..481` | `16.0 s` | Seamless Loop (Active on Timeline) | `0` pops |

---

## 4. QA Verification Summary

- **`blender-asset-qa` (`qa_check.py`, profile `game`)**:
  - **Pig Form (`f=1`, `t=0.0`)**: **`PASS = True` (`0` errors)** — `0` inverted normals, `0` non-manifold/degenerate faces, `0` floating parts, `0` z-fighting pairs, `0` unused material slots, `minZ = 0.0012 m`.
  - **Tiger Form (`f=211`, `t=1.0`)**: **`PASS = True` (`0` errors)** — `0` inverted normals, `0` floating fangs/claws/flanks, `0` z-fighting pairs, `minZ = 0.0014 m`.
- **Loop Continuity (`loop_check.py`)**: All 7 looping actions verified **`0` pops**.
- **Driver Validation**: `571 / 571` valid (`0` invalid expressions).
- **Visual Inspection**: Multi-angle EEVEE rendered & wireframe sheets + 6-frame `Full_Transformation_Loop` filmstrip + 4 final `1280×720` showcase renders inspected and verified.

---

## 5. Pending / Optional Next Steps
- Optional: Bake/export game-engine subset (FBX/GLB) if future Roblox Studio integration is requested (current deliverable is strictly the full native Blender `.blend` showcase & animation master).
