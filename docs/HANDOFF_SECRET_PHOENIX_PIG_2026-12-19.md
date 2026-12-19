# Secret Phoenix Pig | 19 December 2026

## Delivery

The editable Blender master, original snapshots, export clips and checks are under `D:\ModelPigHappyPigFarm\SecretPhoenixPig`. The matching repository package is `assets/pigs/SecretPhoenixPig`. Blender and FBX binaries stay on the workstation under the repository's existing ignore rules. Use the included README for camera selection, scene playback, rebuilding and Studio integration.

## Changes

- Built four forms and three 24 fps transformations. The normal and target armatures have paired clips. Switch models on frame 29 inside the fire shell.
- Revised Phoenix_03 on a copy of the live rig. Preserved the pre-revision actions, the original body and face base geometry and the 18 bone rest transforms. The revised brow, short cheek fans, crown and nose follow Head. The ear edges follow the ear bones.
- Added three sizes of sculpted contour feather across the nape, shoulders, back, haunches, breast, abdomen and legs. Widened the flight feathers and train. Corrected the wing clearance on downstroke and during the tucked reveal.
- Material and solid comparisons, a front portrait, close views, a VFX reveal and three MP4s are in Preview. FaceComparison.png compares the final pass with the earlier full-body plumage revision.

## Verification and remaining work

- Blender 5.3.1 reopened the file. Compared the saved and running stage 3 models against the export source, including vertex coordinates, UV coordinates, material slot names and the Hover, Fly and Transform_To_03 keys. Preserved the open session under Original/Live_Review.blend.
- Geometry checks passed for four forms. The custom game rig checks passed. The R15 check reports missing humanoid bones on the custom four-legged rigs. The atlas intentionally reuses UV space. Interlocking meshes have internal contact faces. The base tail extends below zero in rest space, so use Hover or Fly.
- BVH checks sampled the 49 Hover and 25 Fly keys including loop endpoints, plus 44 target frames in Transform_To_03. Contact with the torso was limited to the basal quarter of wing feathers. No hits were recorded against the head, ears, crown, breastplate or train in those checks.
- Fixed the different UV layer name on the crown finial before FBX mesh joining. Re-imported all 15 exports into empty Blender scenes and checked dimensions, poses, triangle counts and embedded textures. Decoded all 216 video frames. Game runtime performance is unmeasured. Stage 3 totals 146,824 triangles across eight sections, so test the intended pet count on target devices.
- This is an art delivery. Roblox Studio place data and published assets were untouched. Studio import, rebuilding effects, animation IDs, runtime tests and saving a place version remain separate steps.
