# Phoenix Rebirth | 19 December 2026

## Scope

Adult Secret Phoenix Pig, form 3. Blender and isolated Luau only. No Studio edit, place save, asset upload, live player mutation, Play Mode test or publish. No breed ID was reserved. The work stays under `assets/pigs/SecretPhoenixPig/Rebirth` and outside the runtime tree.

## Files

The local working package is `D:\ModelPigHappyPigFarm\SecretPhoenixPig\Rebirth\`. Open `SecretPhoenixPig_Rebirth.blend` and choose Rebirth • Chain, Single or Miss. `Original\PreRebirth.blend` preserves the live scene used to build the package. `FBX\Phoenix_Rebirth.fbx` contains the full form 3 skin and a single baked action. The repository ignores .blend and .fbx. Previews, QA, rebuild scripts, the Luau module and tests are tracked.

## Animation and gameplay

- A shared 24 fps cast opens with a bow, charge and wing lift. Release is F33. Hit cues are F41, F49 and F57. F73 matches Hover F1. The 3-second previews play F1–72. The new wing and tail fire also appear in Hover, Fly and the final reveal.
- The server module emits Cast every 600 seconds of eligible farm time even on a miss. At release a 10% success allows a second independent draw of 5% for a maximum of three distinct recipients including the initial target. Affected pigs are selected in stable ID order, with sickness, poison and low health ahead of active expedition rest on every hop. A cure clears both flags and restores 100 HP. A rest reset clears ExpRestUntil only. The caster is excluded.
- Feed each farm scheduler a complete, authoritative roster and fractional Unix time. The module is session-scoped. An inactive caster loses the pending timer. An invalid target stops the chain. Preview hearts stand in for the game targets.
- Integration still needs a registered breed predicate, owner validation, event routing, attribute and save synchronization, animation asset ID and runtime particles. Avoid registering any placeholder ID. See README.md for API and local test commands.

## Quality checks

- Isolated Luau via luau-web 1.5.1 ran 26 checks including a 100 by 100 probability grid. Expected totals are 9,000 misses, 950 singles and 50 chains with adequate targets.
- Blender 5.3.1 re-imported the FBX in a clean scene with 18 bones and 73 frames. Maximum skin matrix error was 2.39e-6 or less. No extra wing collisions were detected in 73 samples. Some feather bases intersect the torso by design.
- 146,824 triangles in eight parts, maximum 19,184 each. The detailed source exceeds the character and texture recommendations in mesh_stats. Shared UV islands, internal contacts and the rest-pose tail height remain flagged. Optimize a separate runtime copy before deployment.
- Use scripts/verify_delivery.py on the local package to decode all three movies and verify visible branch differences. Checksums.json records local file hashes, excluding the backup.
