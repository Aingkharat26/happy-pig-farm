# Rainbow Cloud Pig · 2026-12-19

Blender asset delivery for Raise a Piggy! on DrNeet-DEV. No Studio place changes, upload or Play Mode test.

Local delivery is in D:/ModelPigHappyPigFarm/RainbowCloudPig. The editable file is RainbowCloudPig.blend. Import RainbowCloudPig_Idle.fbx once for the rig and use the Idle and Rainbow_Hop FBXs as individual clips. Both FBXs include an atlas. See assets/pigs/RainbowCloudPig/README.md for timing, the five attachment offsets and Blender controls. The model binaries follow the repository ignore rules.

## Checks

- Blender 5.3.1 reopened the saved scene. Idle contact error was zero over 73 samples. Hop frame 49 matches frame 1 across bone matrices, object transforms, trail points, thicknesses and material values. The render range is 1–48 at 24 fps.
- The source has 28 skinned objects. Each FBX reimported into a fresh Blender scene with one clip, 11 bones at unit rig scale and one embedded 1024 px atlas. Three meshes total 30,740 triangles, with a maximum of 17,688 on one mesh. All sampled bone deformation matrices agree to within 0.000001.
- Roblox mesh QA passed. UV overlaps are intentional for shared atlas colors. The game rig profile passed. The separate humanoid R15 check lists missing human bones because this pet is a custom quadruped.
- The Blender effects use collection groups 03–07. Studio needs its own effects using the reference sockets. Keep the ground ring at impact position.

## Rebuild

Use Blender 5.3.1 and the blender-skills package. Set BLENDER_SKILLS to the absolute skills directory and NIMBUS_OUT to an existing empty output folder. Run from assets/pigs/RainbowCloudPig/scripts. Use Python with numpy and scikit-image for the first command. The mesh fields are generated locally as NPZ files.

```powershell
python forms.py
blender -b --factory-startup --python-exit-code 1 -P main.py -- qa save export
blender -b --factory-startup "$env:NIMBUS_OUT/RainbowCloudPig.blend" --python-exit-code 1 -P verify.py
blender -b --factory-startup "$env:NIMBUS_OUT/RainbowCloudPig.blend" --python-exit-code 1 -P render.py
blender -b --factory-startup --python-exit-code 1 -P video.py
```

On systems without OptiX select a supported rendering device in render.py. Keep Blender in background mode for the build and round-trip scripts since they use clean scenes.
