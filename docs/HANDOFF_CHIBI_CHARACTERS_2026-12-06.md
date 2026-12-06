# Happy Pig Farm — Chibi Character Pack Hand-off (2026-12-06 — v2 Reference-Fidelity Polish)

## Overview & Status

- **Workspace**: `D:\ModelPigHappyPigFarm\chibi_characters\` (`.blend` & `.glb` binaries stored locally; non-binary scripts, PBR textures, and Cycles renders synced to `happy-pig-farm/assets/characters/`).
- **Revision**: **v2 Reference-Fidelity Polish** — All 3 chibi characters were reworked against the 3-row turnaround reference sheet to upgrade facial charm, eye gloss/size, eyebrows, open smiling mouths, velvety skin shading, organic hair silhouettes (layered bangs, smooth braids, genuine 3D helical curls), headwear fit, and outfit silhouette details while preserving 5 distinct fingers per hand, 20 finger bones, 3 seamless animations, and 0 QA errors.
- **Blender Pipeline**: Blender `5.3.0` headless CLI (`E:\SteamLibrary\steamapps\common\Blender\blender.exe`), 30 FPS, Slotted Actions + muted NLA tracks, QUATERNION bone rotations, zero bone scale keys, packed PNG textures, and embedded-texture `.glb` exports.
- **Roblox Place / Studio Status**: Models are built, rigged, animated, QA-verified (`0` errors), and exported to `.glb` locally — **not yet uploaded/imported into Roblox Studio** (`[BETA TEST] HAPPY PIG FARM`, Place ID `117448148254928`, Universe ID `10780225925`). Ready for Roblox Studio 3D Importer / Open Cloud upload when desired.
- **Critical Design Verification**: Independently audited by `qa-verifier-v2` (strict side-by-side visual comparison against the 3-row reference sheet + close-up 5-finger render audit + headless Blender `qa_check.py --profile game` + `.glb` round-trip verification). Every character has **5 clearly distinct, separated, countable 3D fingers per hand** (`Thumb`, `Index`, `Middle`, `Ring`, `Pinky`) on BOTH Left & Right hands, rigged with **20 dedicated finger bones** (`10` chains × `2` segments).

---

## Summary Table (v2 Final)

| Character | Reference Row | Meshes | Verts | Tris | Bones (Deform / Total) | Finger Bones | Animations (30 FPS, 0 pops/hitches) | Textures | GLB Size | QA (`game`) |
|---|---|---:|---:|---:|---:|---:|---|---:|---:|---|
| **`FarmerBoy`** | Row 1 (Top) | `8` | `17,738` | `35,184` | `40` / `41` | `20` (5 L + 5 R × 2 seg) | `Idle` (`1..60`), `Wave` (`1..48`), `HappyBounce` (`1..36`) | `18` PNGs | `11.39 MB` | **PASS** (`0` errors, `z=0.0`) |
| **`PinkPigGirl`** | Row 2 (Middle) | `12` | `23,925` | `46,992` | `51` / `52` | `20` (5 L + 5 R × 2 seg) | `Idle` (`1..61`), `Wave` (`1..49`), `HappyBounce` (`1..49`) | `10` PNGs | `4.13 MB` | **PASS** (`0` errors, `z=0.0`) |
| **`ReindeerGirl`** | Row 3 (Bottom) | `4` | `24,900` | `49,412` | `45` / `46` | `20` (5 L + 5 R × 2 seg) | `Idle` (`1..60`), `Wave` (`1..48`), `HappyBounce` (`1..36`) | `13` PNGs | `3.92 MB` | **PASS** (`0` errors, `z=0.0`) |

---

## Per-Character Deliverables & v2 Verification Details

### 1. `FarmerBoy` (Row 1 — Straw Hat Farm Boy)
- **v2 Reference-Fidelity Upgrades**:
  - **Face & Expression**: Chubbier soft chibi cheeks & chin, huge round glossy dark chocolate-brown eyes with golden-amber lower crescent glow, large upper-left catchlight + lower-right sparkle, dark curved upper lash arch, visible curved dark-brown eyebrows below parted bangs, cheerful open D-shaped smiling mouth with pink tongue, warm peach-pink radial cheek blush, velvety matte skin (`roughness=0.72`, zero plastic forehead shine).
  - **Hair & Straw Hat**: Replaced v1 cone bangs & dangling back sausages with softly tapered overlapping fluffy anime bangs, cheek-tucking sideburns, and a compact short rounded layered back nape; fuller dome golden straw hat tilted snugly back (`-7.5°`) with gently downturned brim, woven straw PBR texture, crisp red + yellow/orange band & left side ribbon, zero hair clipping.
  - **Outfit**: High-tied yellow neckerchief resting cleanly at the red shirt collar **above** the denim bib (zero overlap with the centered pink piggy emblem patch & 2 gold buttons), puffier short sleeves with thick white rolled cuffs, blue denim overalls with **thick rolled indigo ankle cuffs** right above chunky brown lace-up boots.
- **Local Binary Deliverables**:
  - `D:\ModelPigHappyPigFarm\chibi_characters\FarmerBoy\FarmerBoy.blend` (`10,816,287 B`, 18 packed PNGs)
  - `D:\ModelPigHappyPigFarm\chibi_characters\FarmerBoy\FarmerBoy.glb` (`11,388,964 B`, embedded textures + skinning + 3 clips)
- **Synced Git Repository Assets (`happy-pig-farm/assets/characters/FarmerBoy/`)**:
  - `scripts/build_farmer_boy.py`, `scripts/generate_textures.py`, `scripts/render_sheets.py`
  - `textures/T_FarmerBoy_*.png` (`18` PNG maps)
  - `renders/FarmerBoy_Turnaround.png`, `renders/FarmerBoy_Hands5Fingers.png`, `renders/FarmerBoy_AnimPreview.png`
- **Rig, Animation & QA Verification**:
  - `qa_check.py --profile game`: `pass: true`, `errors: []`, `ground_z: 0.0`, `zfighting: []`, `floating: []`, `back_to_back: []`, `unweighted_verts: 0`, `verts_over_4_influences: 0`.
  - GLB round-trip: `1` armature, `40` deform bones (`20` finger bones = `10/10` 2-seg chains), `3` actions (`Idle`, `Wave`, `HappyBounce`).
  - 5-finger visual check (`FarmerBoy_Hands5Fingers.png`): **PASS** — 5 plump, clearly separated brown-gloved fingers confirmed on both Left and Right hands.

### 2. `PinkPigGirl` (Row 2 — Piggy Bonnet Baker/Farmer Girl)
- **v2 Reference-Fidelity Upgrades**:
  - **Proportions & Face/Expression**: Compact ~1:2.4 chibi proportions (`1.208 m` tall, grounded `Z=0.0`), soft chubby mochi cheeks & gentle chin, huge surface-conformal glossy dark chocolate-to-amber eyes with glowing golden lower crescent & crisp catchlights (clean side profile with zero eye/mouth bulge), soft rose-brown eyebrows, tiny button nose, joyful open D-shaped smiling mouth (crimson interior + rosy-pink tongue), glowing rosy cheek blush, velvety stylized skin (`roughness=0.70`).
  - **Smooth Glossy Pink Hair & Braids**: Replaced v1 spiky bangs & lumpy back blobs with sleek, smooth, rounded overlapping pink curtain bangs, cheek-framing locks, and a cohesive glossy bubblegum-pink back hair dome; two plump, tightly woven pink braided pigtails with red/pink ribbon bows & curled tips.
  - **Piggy Bonnet & Outfit**: Plump cozy `-13°` tilted white piggy beret/bonnet cap with 26 pillowy pink & white scalloped ruffle puffs, sculpted pink oval snout with vertical nostrils, shiny dark piggy eyes + sparkles, rosy cheeks, floppy white+pink ears, and bows; crisp white puff-sleeve blouse with Peter Pan collar, red collar bow, back criss-cross red lacing & bow; fuller bell-shaped pink pinafore apron dress with crisp round piggy face emblem & white scalloped ruffle hem; compact brown leather hip pouches, white sock cuffs & chunky brown boots.
- **Local Binary Deliverables**:
  - `D:\ModelPigHappyPigFarm\chibi_characters\PinkPigGirl\PinkPigGirl.blend` (`3,067,809 B`, 10 packed PNGs)
  - `D:\ModelPigHappyPigFarm\chibi_characters\PinkPigGirl\PinkPigGirl.glb` (`4,134,440 B`, embedded textures + skinning + 3 clips)
- **Synced Git Repository Assets (`happy-pig-farm/assets/characters/PinkPigGirl/`)**:
  - `scripts/build_pink_pig_girl.py`
  - `textures/T_PinkPigGirl_*.png` (`10` PNG maps)
  - `renders/PinkPigGirl_Turnaround.png`, `renders/PinkPigGirl_Hands5Fingers.png`, `renders/PinkPigGirl_AnimPreview.png`
- **Rig, Animation & QA Verification**:
  - `qa_check.py --profile game`: `pass: true`, `errors: []`, `ground_z: 0.0`, `zfighting: []`, `floating: []`, `back_to_back: []`, `enclosed: []`, `unweighted_verts: 0`, `verts_over_4_influences: 0`.
  - GLB round-trip: `1` armature, `51` deform bones (`20` finger bones = `10/10` 2-seg chains), `3` actions (`Idle`, `Wave`, `HappyBounce`).
  - 5-finger visual check (`PinkPigGirl_Hands5Fingers.png`): **PASS** — 5 clearly separated, smooth continuous bare peach fingers confirmed on both Left and Right hands.

### 3. `ReindeerGirl` (Row 3 — Festive Reindeer Winter Girl)
- **v2 Reference-Fidelity Upgrades**:
  - **Face & Expression**: Chubbier, wider soft round chibi cheeks & chin, huge round glossy dark chocolate-brown anime-chibi eyes with warm amber-gold lower crescent glow + crisp catchlights + dark lash arch, arched chestnut brows, cute button nose, joyful open D-shaped smiling mouth (dark cherry interior + rosy-pink tongue), warm rosy cheek blush, velvety skin shading (`roughness=0.70`).
  - **Lush Curly Chestnut-Brown Hair**: Completely replaced v1 comb-tooth bangs & straight vertical ribbed tubes with a smooth glossy crown/upper-back dome, soft feathered bangs curving naturally over the forehead, cheek-framing locks, and **voluminous bouncy 3D helical spiral ringlets** cascading around both cheeks/shoulders and across the upper back (stopping cleanly above the cape snowflake).
  - **Antlers, Holly & Festive Fur Cape/Dress**: Chunkier cute warm-brown reindeer antlers with smooth rounded branches on a plush cloud-fluffy white headband, vivid green holly leaves + clusters of 3 glossy bright-red berries at both antler bases; rich festive crimson dress & flared shoulder cape trimmed with **plump pillowy cloud-like white fur** (collar, cape open front edges, sleeve cuffs, cape hem, dress hem, boot cuffs), plump red ribbon bow + gleaming gold bell, warm brown leather waist belt + chunky gold buckle, crisp centered white winter snowflake filigree on cape back, and chunky brown winter boots grounded at `Z=0.0`.
- **Local Binary Deliverables**:
  - `D:\ModelPigHappyPigFarm\chibi_characters\ReindeerGirl\ReindeerGirl.blend` (`2,959,557 B`, 13 packed PNGs)
  - `D:\ModelPigHappyPigFarm\chibi_characters\ReindeerGirl\ReindeerGirl.glb` (`3,924,748 B`, embedded textures + skinning + 3 clips)
- **Synced Git Repository Assets (`happy-pig-farm/assets/characters/ReindeerGirl/`)**:
  - `scripts/build_reindeer_girl.py`
  - `textures/T_ReindeerGirl_*.png` (`13` PNG maps)
  - `renders/ReindeerGirl_Turnaround.png`, `renders/ReindeerGirl_Hands5Fingers.png`, `renders/ReindeerGirl_AnimPreview.png`
- **Rig, Animation & QA Verification**:
  - `qa_check.py --profile game`: `pass: true`, `errors: []`, `ground_z: 0.0`, `zfighting: []`, `floating: []`, `unweighted_verts: 0`, `verts_over_4_influences: 0`.
  - GLB round-trip: `1` armature, `45` deform bones (`20` finger bones = `10/10` 2-seg chains), `3` actions (`Idle`, `Wave`, `HappyBounce`).
  - 5-finger visual check (`ReindeerGirl_Hands5Fingers.png`): **PASS** — 5 clearly distinct, separated, rounded brown-gloved fingers confirmed on both Left and Right hands.

---

## Pending Next Steps

1. **GitHub Push**: Click **Push** in **Fork** to push branch `DrNeet-DEV` to `origin/DrNeet-DEV`.
2. **Optional Roblox Studio Import**:
   - `FarmerBoy` (`8` meshes, max mesh `13,952` tris) and `PinkPigGirl` (`12` meshes, max mesh `14,928` tris) are already under Roblox's 20,000-tri per-MeshPart limit and can be imported directly via Roblox Studio's **3D Importer** (`Avatar` / `Custom` rig).
   - For `ReindeerGirl`, `ReindeerGirl_Outfit` is `22,252` tris (slightly above Roblox's 20k per-MeshPart limit); if importing into Roblox Studio directly, either split `ReindeerGirl_Outfit` into `Cape`/`Dress` sub-meshes or enable Roblox Studio's automatic mesh decimation on import.
   - Apply the workspace scale convention (`1 m = 1 stud` -> `~3.57×` or desired chibi NPC stud height ~4.5–5.5 studs) and publish the `Idle`, `Wave`, and `HappyBounce` AnimationClips via Animation Editor if using them as live NPCs or playable avatars.
