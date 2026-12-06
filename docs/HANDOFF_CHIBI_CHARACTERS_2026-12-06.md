# Happy Pig Farm — Chibi Character Pack Hand-off (2026-12-06)

## Overview & Status

- **Workspace**: `D:\ModelPigHappyPigFarm\chibi_characters\` (`.blend` & `.glb` binaries stored locally; non-binary scripts, PBR textures, and Cycles renders synced to `happy-pig-farm/assets/characters/`).
- **Blender Pipeline**: Blender `5.3.0` headless CLI (`E:\SteamLibrary\steamapps\common\Blender\blender.exe`), 30 FPS, Slotted Actions + muted NLA tracks, QUATERNION bone rotations, zero bone scale keys, packed PNG textures, and embedded-texture `.glb` exports.
- **Roblox Place / Studio Status**: Models are built, rigged, animated, QA-verified (`0` errors), and exported to `.glb` locally — **not yet uploaded/imported into Roblox Studio** (`[BETA TEST] HAPPY PIG FARM`, Place ID `117448148254928`, Universe ID `10780225925`). Ready for Roblox Studio 3D Importer / Open Cloud upload when desired.
- **Critical Design Verification**: All 3 characters were independently audited by `qa-verifier` (visual render review against the 3-row reference turnaround sheet + close-up 5-finger audit + headless Blender `.blend` & `.glb` round-trip verification). Every character has **5 clearly distinct, separated, countable 3D fingers per hand** (`Thumb`, `Index`, `Middle`, `Ring`, `Pinky`) on BOTH Left & Right hands, rigged with **20 dedicated finger bones** (`10` chains × `2` segments).

---

## Summary Table

| Character | Reference Row | Height (Rest) | Meshes | Verts | Tris | Bones (Deform / Total) | Finger Bones | Animations (30 FPS, 0 pops/hitches) | Textures | GLB Size | QA (`game`) |
|---|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---|
| **`FarmerBoy`** | Row 1 (Top) | `1.3116 m` | `8` | `15,978` | `31,676` | `40` / `41` | `20` (5 L + 5 R × 2 seg) | `Idle` (`1..60`), `Wave` (`1..48`), `HappyBounce` (`1..36`) | `17` PNGs | `10.71 MB` | **PASS** (`0` errors, `z=0.0`) |
| **`PinkPigGirl`** | Row 2 (Middle) | `1.2993 m` | `12` | `18,709` | `36,836` | `51` / `52` | `20` (5 L + 5 R × 2 seg) | `Idle` (`1..61`), `Wave` (`1..49`), `HappyBounce` (`1..49`) | `10` PNGs | `3.81 MB` | **PASS** (`0` errors, `z=0.0`) |
| **`ReindeerGirl`** | Row 3 (Bottom) | `1.3892 m`* | `4` | `15,196` | `30,040` | `45` / `46` | `20` (5 L + 5 R × 2 seg) | `Idle` (`1..60`), `Wave` (`1..48`), `HappyBounce` (`1..36`) | `13` PNGs | `3.08 MB` | **PASS** (`0` errors, `z=0.0`) |

*\*`ReindeerGirl` is `1.21 m` to head crown and `1.3892 m` to antler tips.*

---

## Per-Character Deliverables & Verification Details

### 1. `FarmerBoy` (Row 1 — Straw Hat Farm Boy)
- **Design**: Cute chibi boy (`~1:2.6` ratio), woven golden straw hat with red/yellow/navy band (`-4.5°` gentle backward tilt), dark-brown hair with bangs, glossy brown eyes & warm rosy cheeks, red collared short-sleeve shirt with white rolled cuffs, yellow neckerchief, dark navy denim overalls with centered pink piggy-face chest patch and gold buttons, brown leather-gloved 5-finger hands, chunky brown lace-up boots.
- **Local Binary Deliverables**:
  - `D:\ModelPigHappyPigFarm\chibi_characters\FarmerBoy\FarmerBoy.blend` (`10,196,785 B`, 17 packed PNGs)
  - `D:\ModelPigHappyPigFarm\chibi_characters\FarmerBoy\FarmerBoy.glb` (`10,713,384 B`, embedded textures + skinning + 3 clips)
- **Synced Git Repository Assets (`happy-pig-farm/assets/characters/FarmerBoy/`)**:
  - `scripts/build_farmer_boy.py`, `scripts/generate_textures.py`, `scripts/render_sheets.py`
  - `textures/T_FarmerBoy_*.png` (`17` maps: Face, Eye, Hair BC/Rough, StrawHat BC/Rough/Normal, HatBand, Shirt, Neckerchief, Denim BC/Rough/Normal, PigPatch, Leather BC/Rough/Normal)
  - `renders/FarmerBoy_Turnaround.png`, `renders/FarmerBoy_Hands5Fingers.png`, `renders/FarmerBoy_AnimPreview.png`
- **Rig & Animation Verification**:
  - Armature `FarmerBoy_Armature`: `41` bones (`40` deform + `Root`), `10/10` 2-segment finger chains (`Thumb/Index/Middle/Ring/Pinky _01/_02 .L/.R`), `0` unweighted verts, `0` verts >4 influences.
  - `loop_check.py`: `Idle` (`1..60`), `Wave` (`1..48`), `HappyBounce` (`1..36`) -> `loops: true`, `0` pops, `0` hitches.
  - GLB round-trip import: `8` character meshes, `40` deform bones (`10/10` 2-seg finger chains), `3` clips, `16` materials, `17` images.
- **Visual QA & Fix Loop**:
  - 5-finger check: **PASS** — 5 plump, clearly separated gloved fingers confirmed on both Left and Right hands.
  - Initial review caught 3 tiny front hair-bang tips clipping through the front straw hat brim; author adjusted hat pitch (`-4.5°`) and tucked bang roots cleanly underneath, rebuilt `.blend`/`.glb`, and re-rendered. Re-audit confirmed **zero clipping** across all turnaround views and animation frames.

### 2. `PinkPigGirl` (Row 2 — Piggy Bonnet Baker/Farmer Girl)
- **Design**: Cute chibi girl with bright pink hair, front bangs, and two long braided pigtails with red ribbon ties; white piggy bonnet/beret cap with sculpted piggy snout, ears, eyes, and pink ruffled trim; white puff-sleeve blouse with red bow tie; pink pinafore apron dress with white ruffled hem, piggy face emblem on front, and laced corset back; brown leather hip pouches; bare peach 5-finger hands; white sock cuffs and brown boots.
- **Local Binary Deliverables**:
  - `D:\ModelPigHappyPigFarm\chibi_characters\PinkPigGirl\PinkPigGirl.blend` (`2,809,158 B`, 10 packed PNGs)
  - `D:\ModelPigHappyPigFarm\chibi_characters\PinkPigGirl\PinkPigGirl.glb` (`3,808,640 B`, embedded textures + skinning + 3 clips)
- **Synced Git Repository Assets (`happy-pig-farm/assets/characters/PinkPigGirl/`)**:
  - `scripts/build_pink_pig_girl.py`
  - `textures/T_PinkPigGirl_*.png` (`10` maps: Face, Eye, Hair BC/Rough, Apron, PiggyHat, Leather BC/Rough, Blouse, Skin)
  - `renders/PinkPigGirl_Turnaround.png`, `renders/PinkPigGirl_Hands5Fingers.png`, `renders/PinkPigGirl_AnimPreview.png`
- **Rig & Animation Verification**:
  - Armature `PinkPigGirl_Rig`: `52` bones (`51` deform + `Root`), `10/10` 2-segment finger chains (`Thumb/Index/Middle/Ring/Pinky _01/_02 .L/.R`), `6` braid bones, `4` skirt helper bones, `0` unweighted verts, `0` verts >4 influences.
  - `loop_check.py`: `Idle` (`1..61`), `Wave` (`1..49`), `HappyBounce` (`1..49`) -> `loops: true`, `0` pops, `0` hitches.
  - GLB round-trip import: `12` character meshes, `51` deform bones (`10/10` 2-seg finger chains), `3` clips, `20` materials, `10` images.
- **Visual QA**:
  - 5-finger check: **PASS** — 5 smooth, continuous, clearly separated fingers confirmed on both Left and Right hands.
  - Turnaround & animation renders: **PASS** — clean silhouette, faithful details, natural wave & bounce poses with braid follow-through.

### 3. `ReindeerGirl` (Row 3 — Festive Reindeer Winter Girl)
- **Design**: Cute chibi girl with voluminous wavy chestnut-brown hair and bangs; white headband with sculpted brown reindeer antlers, green holly leaves, and red berries; crimson-red winter dress & shoulder cape trimmed with thick fluffy white fur along collar, front cape edges, sleeve cuffs, and bottom hem; red bow with gold bell/clasp at neck; brown waist belt with gold buckle; crisp white snowflake ornament on the back of the red cape; brown winter gloves with 5 distinct fingers; brown winter boots with white fur cuffs.
- **Local Binary Deliverables**:
  - `D:\ModelPigHappyPigFarm\chibi_characters\ReindeerGirl\ReindeerGirl.blend` (`2,424,455 B`, 13 packed PNGs)
  - `D:\ModelPigHappyPigFarm\chibi_characters\ReindeerGirl\ReindeerGirl.glb` (`3,075,556 B`, embedded textures + skinning + 3 clips)
- **Synced Git Repository Assets (`happy-pig-farm/assets/characters/ReindeerGirl/`)**:
  - `scripts/build_reindeer_girl.py`
  - `textures/T_ReindeerGirl_*.png` (`13` maps: Face, Face_Roughness Non-Color, Skin, Hair, CapeDress, WhiteFur, Leather, Sole, Antler, Holly, Berry, Gold, Stockings)
  - `renders/ReindeerGirl_Turnaround.png`, `renders/ReindeerGirl_Hands5Fingers.png`, `renders/ReindeerGirl_AnimPreview.png`
- **Rig & Animation Verification**:
  - Armature `RIG_ReindeerGirl`: `46` bones (`45` deform + `Root`), `10/10` 2-segment finger chains (`Thumb/Index/Middle/Ring/Pinky _01/_02 .L/.R`), plus `HairBack`, `HairSide.L/R`, and `CapeBack` secondary bones, `0` unweighted verts, `0` verts >4 influences.
  - `loop_check.py`: `Idle` (`1..60`), `Wave` (`1..48`), `HappyBounce` (`1..36`) -> `loops: true`, `0` pops, `0` hitches.
  - GLB round-trip import: `4` character meshes, `45` deform bones (`10/10` 2-seg finger chains), `3` clips, `12` materials, `13` images.
- **Visual QA**:
  - 5-finger check: **PASS** — 5 clearly separated gloved fingers confirmed on both Left and Right hands.
  - Turnaround & animation renders: **PASS** — clean silhouette, crisp back snowflake, festive cape/fur proportions, natural wave & bounce poses.

---

## Pending Next Steps

1. **GitHub Push**: Click **Push** in **Fork** to push branch `DrNeet-DEV` to `origin/DrNeet-DEV`.
2. **Optional Roblox Studio Import**:
   - Note that each character is currently `30k–37k` tris (game-profile high-detail chibi with 5-finger meshes). If importing into Roblox Studio as skinned MeshParts (20,000-tri per-MeshPart limit), each character's meshes are already split across multiple sub-meshes (`4–12` meshes each, all well under 20k tris per MeshPart), so they can be imported directly via Roblox Studio's **3D Importer** (`Avatar` / `Custom` rig) or Open Cloud upload.
   - Apply the workspace scale convention (`1 m = 1 stud` -> `~3.57×` or desired chibi NPC stud height ~4.5–5.5 studs) and publish the `Idle`, `Wave`, and `HappyBounce` AnimationClips via Animation Editor if using them as live NPCs or playable avatars.
