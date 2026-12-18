# SP003 Frost Queen lighting

Team Create saved Raise a Piggy! [BETA] (place 117448148254928) as version 849 on 2026-12-19. The place was not published.

[Moonlight](../assets/pigs/FrostQueenSpecial/SP003_Moonlight.jpg) · [Daylight](../assets/pigs/FrostQueenSpecial/SP003_Daylight.jpg)

## What changed

The client-side FrostAura handler in `ReplicatedStorage.Shared.Modules.ImportedPigSkin` creates a cool pearl light in front of the head and an ice-blue rim light behind the wings. Four glints follow the crown, both wingtips and the snowflake at the end of the tail. Each anchor uses its bone's animated world transform and the visual's growth scale.

The light pulse follows the levitation and jump clips. Full daylight reduces the two new point lights to 26% of their night power. The added lights cast no shadows. They fade between 45 and 65 studs, turn off with PigSpecialEffects and reuse their attachments on rebind. The glints use the built-in Roblox glow texture. No uploads, global lighting changes or other breed edits were needed.

## Play Mode checks

- Viewed the same adult SP003 at midnight and noon in a temporary client session. Confirmed both eyes remain clear, with glow at the crown, wings and tail.
- Exercised 01_Idle, 02_Walk and 06_HappyJump through the shared animation player. Measured movement of the left wing light in each clip.
- Verified six active nodes when near, zero with effects disabled, six after enabling, zero at long distance and zero after reset. Rebinding retained exactly six anchors.
- Checked both server and client logs with zero Script Errors. The preview pig, test camera and clock overrides existed only in Play Mode.

The Git change is scoped to FrostAura and its binding. Keep unrelated Studio changes when syncing. To roll back this lighting alone, restore the previous FrostAura handler and its one-argument binding together.
