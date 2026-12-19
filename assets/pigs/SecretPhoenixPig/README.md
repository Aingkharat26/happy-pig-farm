# Secret Phoenix Pig

Open SecretPhoenixPig.blend in Blender 5.3.1. Choose Phoenix_03, frame 10. Press Space to play Hover. In the Outliner, select a camera and press Ctrl+Numpad 0 to make it active. Review · Face frames the eyes and crown. Review · Portrait shows the full model. Review · Dorsal and Review · Shoulder show the back and wing roots. The six orthographic cameras remain available.

## Review

- Preview/FaceComparison.png compares the face before and after the final pass in the same camera. The earlier state is on the left in every comparison.
- Preview/Portrait.png and Detail.png show the face straight on and in three-quarter view. Studio.png shows all four feet, the train and both wings with emission and effects disabled.
- Preview/RearComparison.png, RearSolid.png and WingTailDetail.png use solid Workbench shading with cavity enabled. FullBack.png shows the complete span.
- Preview/Comparison.png compares the initial crowned pig with the final model. BodyComparison.png starts from the later smooth-nape revision. Reveal.png restores the rim light, embers and aura.
- Original contains local snapshots including CURRENT.blend, Before_Coverts.blend, BeforeFace_Live.blend and Live_Review.blend. The main file also contains CURRENT • backed up and BEFORE • Smooth nape. The old Actions have matching prefixes.

## Rig and playback

All rigs share Root at the origin, with +Z up and the snout pointing toward −Y. The stage 3 rig retains the 18 original bone rest matrices. Body and Head drive the contour feathers. Ear.L and Ear.R drive the ear trim. The four leg groups carry the new leg feathers. The wings use WingBase, WingMid and WingTip on each side. Tail, TailMid and TailTip control the streamers.

| Model | Actions | Triangles | FBX mesh sections |
| --- | --- | ---: | ---: |
| Normal_Pig | Idle, Walk | 30,252 | 2 |
| Phoenix_01 | Idle, Walk | 27,836 | 2 |
| Phoenix_02 | Idle, Walk, Walk_Flap | 54,996 | 3 |
| Phoenix_03 | Hover, Fly | 146,824 | 8 |

The detailed stage 3 source has 819 skinned meshes and 21 materials. Its rest bounds span about 10.995 × 9.095 × 8.609 Blender units. It is a high-detail hero asset. Profile performance before placing multiple instances on mobile.

Scenes named Transform_To_01 through Transform_To_03 run for 72 frames at 24 fps. The model swap at F29 takes place inside the opaque cocoon. F40 reveals the target. F72 joins Idle or Hover. Hover and Idle loop over frames 1–48 with a matching key at 49. Walk, Walk_Flap and Fly use 1–24 with a matching key at 25. Moving preview scenes add parent travel for world-space trails. Individual FBX locomotion clips play in place.

## Studio integration

1. Use the FBX/ file for the desired form and action. Each file contains one sampled animation and its skinned model. Keep the shared origin and a consistent import scale. Use a custom skinned creature rig with an AnimationController and Animator. The rigs are quadrupeds, and the humanoid R15 checklist consequently reports missing human bones.
2. Pair Transform_To_03_Normal.fbx with Transform_To_03.fbx, for example. Play both at the same time and switch visibility at 28/24 seconds. Repeat with the appropriate suffix for stages 1 and 2. Use the corresponding loop after the final sample.
3. The FBX material uses the shared Phoenix_Atlas.png color map and Phoenix_Normal.png tangent-space normal map, both 2048 square. The files are in Textures and embedded in each FBX. Set ColorMap and NormalMap on SurfaceAppearance as needed. Pigment UVs deliberately reuse the same color and feather tiles. Create a unique secondary unwrap for per-object baking.
4. Use Sockets.json for attachment placement. Each entry gives a bone, a rest point and a displacement from the bone head in Blender armature coordinates. Convert axes and units consistently with the imported rig. Chest, Underbody, TailTip, WingBase.L/R and WingTip.L/R identify effect emitters on the winged forms.
5. Recreate the Blender-only emission, sparks, shell, light burst, trails and shockwave in Studio. Emit falling feathers and sparks in world space so they remain behind the moving pet. The MP4 files are timing references. No place file, Studio cloud assets or live game state are changed by this package.

## Checks

QA.json covers geometry, skinning, loops and wing contact. The Blender asset QA Roblox geometry profile and the game rig profile pass. RigRoblox is the separate humanoid check. Surface contacts inside overlapping pieces, shared UVs and a tail below ground in the unposed rest layout are recorded. Inspect the lifted pose for flight. WingClearance.json reports the furthest longitudinal band touching the body, measured from each feather root. These figures describe the contact location along the vane, not a physical penetration distance. Reimport.json records all 15 clean-scene FBX round trips and the animation joins. Checksums.json lists SHA-256 values for local deliverables.

## Rebuilding

Use a fresh output directory via PHOENIX_OUT. Place copies of Original/CURRENT.blend and Original/Before_Coverts.blend beside scripts/build.py. Run scripts/sculpt.py with Python, NumPy and scikit-image to regenerate cheeks.npz and snout.npz. Use Blender in background mode with factory startup, --python-exit-code 1, -P scripts/build.py and a trailing --. The checked-in spacing.json records the fit adjustments. Set BLENDER_SKILLS to the extracted skills directory containing the blender-asset-qa and related folders.

Run each subsequent Blender script in a fresh background process opening the new blend first. Use export.py, verify.py and clearance.py for checks, then rear.py, proof.py and hero.py for the review renders. Run movies.py with arguments -- 1 2 3. Copy the historical Preview/BeforeFace.png into the new Preview folder before running compare.py. Run release.py with system Python, Pillow and OpenCV and the release directory as its sole argument. The Git repository omits local .blend and .fbx binaries.
