# SP003 · Frost Queen Pig

Saved in [BETA TEST] Raise a Piggy! on 2026-12-18. Place `117448148254928`, universe `10780225925`, Team Create save **818**. The game was not published.

![Studio Play Mode](../assets/pigs/FrostQueenSpecial/SP003_PlayMode.jpg)

## Game integration

The template is at `ServerStorage.AssetTemplates.Pigs.Special.SP003`. Its species is `FrostQueenPig` (หมูราชินีน้ำแข็ง). The earlier Iron Pig MK 85 proposal used SP003 as a candidate only. Frost Queen now owns that ID.

The breed uses SP002's baseline of five stars, 85 power, 20,000 coins and 1.35 adult scale. The registry uses Breeding and the expedition tags are Ice, Royal and Crystal. No drop rates, player records, purchases or explicit parent recipes were changed.

The GLB import retained one mesh, 16 bones and all four 1024 px PBR maps. It arrived facing local −Z after aligning the mesh to the root. Scaling the nested model by four gives a 3.692 × 3.228 × 4.229 stud mesh before growth scaling (adult height 4.36 studs). The root is welded to the anchored farm rig by the existing spawn path. The skinned mesh and ground rune use non-colliding Motor6Ds. Template parts remain unanchored in storage for that path.

## Asset references

Four uploads were approved under user 1224025393.

| Asset | Roblox ID |
| --- | --- |
| Source model | 86193896786700 |
| Ground seal | 74087076044119 |
| Snowflake | 129787652392273 |
| Play heart | 112875356231746 |

The importer created mesh 84285452862305 and the following SurfaceAppearance images.

| Map | Roblox ID |
| --- | --- |
| Color | 111004869760205 |
| Normal | 93758678039819 |
| Roughness | 115732866133502 |
| Metalness | 85226863187019 |

The source package contains the mesh and bones. Studio adds scale, joints, AnimSaves and FX locally. Updating the package can replace local repairs. Preserve the full Studio template. To rebuild in a clean copy, insert the original package as `ServerStorage["SP003 Frost Queen Pig"]` and run [install_SP003.lua](../assets/pigs/FrostQueenSpecial/install_SP003.lua) in the Studio command bar. The installer refuses to replace an existing SP003.

## Motion and effects

The 60 fps Blender project contains 720 frames. Frames 1–360 are frost ascension, 361–540 are a walk in place and 541–720 are a playful hop. The Studio template uses interpolated local poses sampled every four frames and four eyelid bones in place of the Blender blink shape keys.

| Embedded sequence | Length | Keys |
| --- | --- | --- |
| 01_Idle | 6 s | 91 |
| 02_Walk | 3 s | 46 |
| 06_HappyJump | 3 s | 46 |

The shared keyframe player handles speed scaling, loop playback and transitions. The hop triggers three heart particles. Four snow emitters and four sparkle emitters orbit with eight beam sections. A top-facing SurfaceGui keeps the ground seal bright at night. The seal is raised slightly and can still be occluded by tall terrain. The client respects the PigSpecialEffects setting. Eating and bathing clips were intentionally left out.

## Verification

- Blender Roblox QA passed at 19,046 triangles, one material, 9,507 vertices, no open edges, no inconsistent normals, no UVs outside 0–1 and at most four bone weights per vertex.
- In Studio Play Mode, PigModel resolved the registered species. A temporary farm clone exercised Idle, Walk and Happy on server and client. Confirmed eyelid movement, lift, hoof motion, heart trigger, visible textures, tail, wings, ground seal, reset and the effects toggle.
- Client and server LogService showed zero MessageError entries. The test clone disappeared when Play Mode stopped. The Studio template remained in ServerStorage. No live breeding outcome was tested.
- Git's existing economy and skin modules predate several unrelated Studio edits. The SP003 changes were applied to those files selectively, retaining their existing values. The registry and embedded track player were missing from Git and were added from Studio. Use the Studio place as the authoritative game version.

[Blender render](../assets/pigs/FrostQueenSpecial/FrostQueen_185.png) · Local GLB and motion data are in `D:\ModelPigHappyPigFarm\SP003_FrostQueen`. Heavy model binaries are excluded by the repository's gitignore.
