# Hand-off — Happy Pig Farm Shopkeeper (`HappyPigFarm_Shopkeeper.blend`)

- **Date**: 2026-12-07
- **Author / Branch**: `DarkRecon` / `DrNeet-DEV` (`https://github.com/Aingkharat26/happy-pig-farm`)
- **Blender Version**: Blender 5.3.0 (built & verified live via Blender MCP Addon v2.2 + headless CLI re-open test)
- **Roblox Studio Status**: **Live & Saved to Roblox Cloud (`TeamCreate Version 363`)** in `[BETA TEST] HAPPY PIG FARM` (`Place ID: 117448148254928`, `Universe ID: 10780225925`, `Creator UserId: 1224025393`) — replaced NPC `Lily` (`GENERAL MERCHANT`) in both `Workspace` and `ServerStorage.MapAssetTemplates`.

---

## 1. Deliverable Summary

Complete 3D chibi anime **Happy Pig Farm Shopkeeper** character modeled, textured, rigged, animated, and equipped with an in-Blender proximity greeting test scene and verification cameras inside **`HappyPigFarm_Shopkeeper.blend`** (local workspace paths — `.blend` binary excluded from Git per `.gitignore`):

- Primary `.blend` file (Master v2): `D:\ModelPigHappyPigFarm\HappyPigFarm_Shopkeeper\HappyPigFarm_Shopkeeper.blend` (`13.49 MB`, all 14 images packed, `0` unpacked)
- Root convenience copy: `D:\ModelPigHappyPigFarm\HappyPigFarm_Shopkeeper.blend`
- Pre-remodel backup: `D:\ModelPigHappyPigFarm\HappyPigFarm_Shopkeeper\HappyPigFarm_Shopkeeper_v1_backup.blend` (`7.29 MB`)

### Master v2 Art-Direction Remodel (`FACE.md` + `/blender-sculpting` + `/blender-facial-shapekeys` + `/blender-hair-grooming`)
- **Dimensional Sculpted Head, Attached Ears & Expressive Face**:
  - Voxel-fused Head + Seamlessly Attached Cupped Ears (`0.0030 m` remesh + 4-iter smooth) with sculpted inner ear concha, plump apple cheeks (readable in Front & 3/4 Front), short rounded chin, cute upturned chibi button nose, and real recessed 3D mouth cavity.
  - Upgraded soulful amber-brown eyes (`T_Shopkeeper_Eye.png`) with sleek tapered dark-chocolate 3D upper eyelashes, outer cat-wing + 4 dainty lash spikes + delicate lower lash line, wider joyful open "D" smile with forward-corrected normals, white upper teeth crescent & warm coral tongue, plus rosy cheek blush + anime highlight dots.
  - Added **`FACE.md` Eye Rig** (`Eye.L` / `Eye.R` Damped Track -> world-space `Eye_LookTarget`), **exponential non-linear blink profile** (`0, .45, 1, 1, .55, .25, .10, .03, 0`), and Shape Keys: `Basis`, `Blink`, `eyeBlinkLeft`, `eyeBlinkRight`, `Smile_Wide`, `lips_closed`.
- **Lower Slouchy Cream Beret, Layered Bangs & Interlocking Woven Plait Braids**:
  - Lowered & softened cream beret dome (`BERET_RZ = 0.146`, 35° slouch back, crown at `Z = 1.178 m`), zero hair poke-through on dome or rim piping, blush inner pleated lining, high-res 6×7 curled velvety multi-petal roses.
  - Replaced rope-twist braids with **13 interlocking pillowy heart-plait lobes per braid** tapering smoothly from thick roots down to waist-level pink bows (`Z = 0.558`) with 3 plush curled tail tufts.
  - Added stylized hair-strand clump flutes on layered bangs & sweeping cheek locks (all roots tucked deep inside beret crown, revealing eyebrows, eyes & attached ears).
- **Sloped Gathered Puff Sleeves, Exact Bodice, Delicate Lace Apron, Deep Pleats & Voluminous Back Bow**:
  - Reshaped puff sleeves from smooth balls into downward-sloping teardrop puffs with sculpted radial cloth gather pleats at shoulder & elbow cinch + scalloped white cuffs.
  - Matched exact reference bodice layout: flat 2-flap scalloped Peter-Pan collar -> red bow + circular gold brooch -> white blouse placket + 1st gold button -> lower pink bib (`Z = 0.54..0.598`) + 2nd gold button -> berry-pink upper straps + gold rectangular buckles -> soft pink lower straps.
  - Replaced chunky apron border with thin 22-scallop flat white lace edging, softened plaid contrast (`T_Shopkeeper_PlaidSkirt.png`) while deepening 18 3D skirt pleats, refined leather satchel pouches, and sculpted voluminous pinched back waist bow with rippling ribbon tails.
- **Luminous Warm Cream Studio & Harmonized AO Materials**:
  - Warm ivory studio backdrop (`#FBF5EC` via Light Path camera ray), warm AO crevice shading on hair, braids, cloth folds, leather sheen & burnished brass highlights.
- **Preserved Rig (`55` bones, all original names kept), `Idle`/`Greet` Actions & `Proximity_Greeting.py` Demo (`verify_reopen.py` 100% PASS)**.

### Key Features Implemented & Verified
1. **4-View Silhouette-Matched Character Modeling (`19` meshes, `Z = 0.000..1.216 m`)**:
   - Reference Image Empties (`Ref_Front`, `Ref_Side` at identical `1.20 m` height in `00_Reference` collection, plus `Ref_34Front` / `Ref_34Back`).
   - **Flush Sculpted Chibi Head & Face (`Mesh_Head_Face`, `Mesh_Eyes`)**: Anime custom normals (`DATA_TRANSFER`), recessed smooth eye sockets & mouth pocket so amber-brown eyes and smiling mouth sit 100% flush with cheek contour from 3/4 & side angles, rosy cheek blush, arched brows, curved eyelashes, plus **`Blink`** and **`Smile_Wide`** Shape Keys.
   - **Continuous Cream Beret (`Mesh_Beret_Dome`, `Mesh_Beret_Roses`, `Mesh_Beret_InnerRuffle`)**: Single continuous fabric dome from crown to nape with stitched rim, front embroidered piggy + golden laurel sprigs, sculpted multi-petal pink roses & leaves on both sides, and analytical clearance clamping guaranteeing **zero hair poke-through** at rest or during head tilts.
   - **Pink Hair & 3-Strand Woven Braids (`Mesh_Hair_Head`, `Mesh_Hair_Braids`, `Mesh_Hair_Bows`)**: Layered crescent-profile bangs, back nape hair strictly tucked under beret rim, twin 3-strand intertwined helical braids emerging from under the beret rim with upper & lower pink bows + curled tail tips.
   - **Full 360° Outfit**: White blouse with **closed watertight puff sleeves** tucked into bodice, seamless Peter-pan collar & wrist cuffs, red neck bow + gold clasp, **5 distinct cleanly separated chibi fingers per hand** (`Mesh_Arms_Hands`), pink pinafore straps with gold chest buckles + **back criss-cross (`X`) straps** + **large pink back waist bow with long flowing ribbon tails**, crimson-pink plaid pleated skirt + plush white scalloped petticoat hem, front pink scalloped apron with embroidered piggy + golden laurel wreath, brown leather waist belt + dual SubD-beveled hip satchel pouches, and chunky brown fantasy boots with fluffy cream fur cuffs & buckled ankle straps grounded flat at `Z = 0.000`.

2. **Production Rig (`Shopkeeper_Rig` — `53` bones, `0` unweighted verts, `0` >4-influence verts)**:
   - Core humanoid hierarchy (`Root -> Hips -> Spine -> Chest -> Neck -> Head`, `Shoulder/UpperArm/Forearm/Hand/Fingers/Thumb.L/R`, `Thigh/Shin/Foot/Toe.L/R`).
   - **Reverse-Toe Foot IK**: `IK_Foot.L/R -> IK_HeelRoll.L/R -> IK_AnkleTarget.L/R` + `MCH_FootRot.L/R` / `MCH_ToeRot.L/R` + `Pole_Knee.L/R` anchoring feet flat at `Z = 0.000` while allowing clean right heel lift with toes grounded.
   - **4-Segment Independent Braid Chains**: `Braid_01/02/03/Tip.L/R` with lower braid bow bound 100% to `Braid_03.L/R`; beret, roses, eyes, head, and head hair bound 100% to `Head`.
   - **Unified Face Control (`CTRL_Face`)**: Custom properties `Blink` & `Smile_Wide` driving `Mesh_Head_Face` Shape Keys so NLA blends body + face seamlessly.

3. **Two Editable 30 FPS Actions (`use_fake_user = True` + NLA Blend Tracks)**:
   - **`Idle`** (`frames 1..121`, 4.0s seamless loop): `max_seam_pos_err = 0.000000`, gentle 2-cycle breathing, 1 natural blink (`58..66`), subtle weight shift on hips with IK-locked feet, relaxed fingers, progressive-lag braids.
   - **`Greet`** (`frames 1..73`, 2.4s): Head turns toward player first -> `Smile_Wide` rises -> weight shifts to left leg, right knee bends & right heel lifts (`+1.7 cm` ankle lift, toes grounded at `Z = 0.000`) -> right hand raises beside cheek showing open 5-finger palm clearly from Front -> waves twice (Wave 2 shorter than Wave 1, elbow leading / wrist trailing by 3 frames), left hand opens in welcoming invite gesture -> lowers smoothly clearing cheek/braid/beret -> torso stops at frame 64 while braids settle smoothly through frame 73.

4. **In-Blender Proximity Greeting Controller & Demo Timeline (`frames 1..380` @ 30 FPS)**:
   - `NPC_Origin` Empty at `(0, 0, 0)` with editable Custom Properties: `GreetDistance = 3.0`, `ResetDistance = 4.0`.
   - `Player_Proxy` Empty with separate editable Action `Player_Proxy_Demo` (mute/unlink to drag manually on XY plane).
   - Embedded Blender Text Block **`Proximity_Greeting.py`** (100% idempotent on repeated **Run Script / Alt+P** — removes prior tagged handler before registering).
   - 7 Timeline Markers (`01_Start_Outside_5.5m` .. `07_Greet2_Done_Idle`).

5. **Cameras & Verification**:
   - 4 Orthographic cameras (`Cam_Ortho_Front`, `Cam_Ortho_34Front`, `Cam_Ortho_Side`, `Cam_Ortho_34Back`) + 1 Perspective Preview camera (`Cam_Preview_34Front`, active).

---

## 2. QA & Re-Open Test Results

Executed `verify_reopen.py` on freshly reopened `HappyPigFarm_Shopkeeper.blend` via Blender 5.3.0 headless CLI:
- `Packed Images: 14 | Unpacked: 0`
- `QA AUDIT: meshes=19 | bad_scale=0 | no_uv=0 | unweighted=0 | over4=0`
- `IDLE LOOP AUDIT: 116 F-curves | max_seam_pos_err=0.000000 | max_seam_slope_diff=0.000113`
- `Active Proximity Handlers after 2x Run Script: 1` (idempotent verified)
- `RE-OPEN PLAYBACK PROOF (frames 1..380)`:
  - Frame 33 (`2.95 m <= 3.00 m`) -> **Greet #1 triggered** (`Hand.R max Z = 0.847 m`, right ankle lifted to `0.1050 m`)
  - Frames 106–192 (`2.00 m` close wait) -> **Remains in `Idle`** (`Hand.R max Z = 0.414 m`, no repeat trigger)
  - Frame 193 (`4.03 m > 4.00 m`) -> **Reset READY**
  - Frame 251 (`2.97 m <= 3.00 m`) -> **Greet #2 triggered** (`Hand.R max Z = 0.847 m`, right ankle lifted to `0.1050 m`)
  - Final `GreetCount = 2` — **ALL RE-OPEN & QA CHECKS PASSED 100%!**

---

## 3. Synced Files in Git Repository (`happy-pig-farm`)

- `assets/characters/HappyPigFarm_Shopkeeper/scripts/`
  - `generate_textures.py`
  - `build_character.py`
  - `rig_character.py`
  - `animate_character.py`
  - `Proximity_Greeting.py`
  - `setup_proximity_demo.py`
  - `verify_reopen.py`
  - `export_roblox_lily.py`
  - `resample_lily_poses.py`
  - `compile_roblox_clips.py`
- `assets/characters/HappyPigFarm_Shopkeeper/textures/` (`T_Shopkeeper_*.png` — 9 stylized hand-painted textures)
- `assets/characters/HappyPigFarm_Shopkeeper/roblox_pbr/` (`T_Lily_*.png` — 12 Cycles OPTIX-baked `1024×1024` PBR maps for Roblox `SurfaceAppearance`)
- `assets/characters/HappyPigFarm_Shopkeeper/renders/` (`final_4views_turnaround.png`, `final_greet_verification.png`, `final_preview_standing.png`, `studio_lily_front.jpg`, `studio_lily_back.jpg`, `studio_lily_stall.jpg`, `studio_lily_greeting_wave.jpg`)
- `docs/HANDOFF_SHOPKEEPER_BLEND_2026-12-07.md`

---

## 4. Roblox Studio Integration — NPC `Lily` Replacement (`Version 363`)

### Export & Optimization Specs (`Lily_Shopkeeper_Roblox.glb`)
- Built via `export_roblox_lily.py` from Master v2 `HappyPigFarm_Shopkeeper.blend` without modifying the master `.blend`:
  - **Total Height**: `5.21 studs` (`4.42×` scale from `1.178 m`), boot soles planted flush on the Plaza stone floor at **`Y = 1.2656`**, facing outward along `LookVector = (-0.7270, 0, +0.6866)` in front of the `MARKET` booth.
  - **Skeleton**: `42` `Bone`s (`Root` + `41` deform bones, `<= 4` bone weights per vertex, `0` unweighted vertices).
  - **5 Skinned `MeshPart`s (`66,690` tris total, each `< 20,000` tris)**:
    - `Lily_Head_Mesh` (`8,444` tris)
    - `Lily_Hair_Mesh` (`13,190` tris)
    - `Lily_Beret_Mesh` (`10,538` tris)
    - `Lily_UpperOutfit_Mesh` (`16,486` tris)
    - `Lily_LowerOutfit_Mesh` (`18,032` tris)

### Uploaded Roblox Cloud Asset IDs (All `Approved`)
| Asset / MeshPart | Role | Roblox Asset ID |
|---|---|---|
| `Lily_Shopkeeper_Stylized_v2` | Skinned `.glb` Model | `132354068711483` |
| `Lily_Head_Mesh` | `ColorMap` / `RoughnessMap` | `113328315213315` / `126451358390676` |
| `Lily_Hair_Mesh` | `ColorMap` / `RoughnessMap` | `128192915345104` / `110500913302992` |
| `Lily_Beret_Mesh` | `ColorMap` / `RoughnessMap` | `84740190469901` / `136959068846184` |
| `Lily_UpperOutfit_Mesh` | `ColorMap` / `RoughnessMap` / `MetalnessMap` | `86156371004885` / `103359417409891` / `121356380960698` |
| `Lily_LowerOutfit_Mesh` | `ColorMap` / `RoughnessMap` / `MetalnessMap` | `113350478140961` / `86167324192007` / `121207184703966` |

### Studio Instance Paths & Animation Wiring
- **Replaced Live NPC**: `Workspace.World.FarmWorld.HappyPigValley.CommunityPlaza.VillageNPCs.Lily`
- **Replaced Template**: `ServerStorage.MapAssetTemplates.VillageNPCs.Lily`
- **Preserved Interactions & UI**:
  - Model Attributes: `NPCId = "Lily"`, `ImportedRig = true`, `PoseSeed = 3.56`, `GreetDuration = 2.4`
  - `RootPart.InteractionAnchor.VillageDialogue` (`ProximityPrompt`: `ActionText = "คุย"`, `ObjectText = "Lily"`)
  - `RootPart.NPCName` (`BillboardGui`: `Lily` / `GENERAL MERCHANT`, `StudsOffsetWorldSpace = (0, 5.68, 0)`)
- **Compiled `ImportedClips` (`0.000002` stud rest-chain alignment across all 42 bones)**:
  - `Idle` (`4.0s` seamless breathing, weight shift & braid lag)
  - `Greeting` & `Wave` (`2.4s` double wave, right heel lift with grounded toes, left invite hand & braid follow-through)
  - `Talking` (`2.4s` merchant speaking gestures), `PresentProducts` (`2.8s` counter showcase gesture), `LookAround` (`2.8s` curious plaza scan)
- **Updated Client Motion Controller**: `StarterPlayer.StarterPlayerScripts.Controllers.ImportedNPCMotion` updated to read per-NPC `GreetDuration` (`2.4s` for Lily, `1.35s` default) and `math.max(greet, Approach)` so proximity approach re-triggers `Greeting` reliably even after prior dialogue.

---

## 5. Pending Next Steps
- In Roblox Studio, press **Play** to walk up to Lily at the `CommunityPlaza` Market stall and press **Publish to Roblox** (`Alt + P`) when ready to push Place `Version 363` live to players.
