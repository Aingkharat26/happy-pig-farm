# Christmas Farmhouse LV.1–LV.5 — Roblox export

Source: `HappyPigFarm_ChristmasFarmhouse.blend` (built by `scripts/build_farmhouse.py`, exported by `scripts/export_roblox.py`).
Units: 1 stud = 0.28 m. FBX settings: forward -Z, up Y, FBX_SCALE_UNITS, no leaf bones, face smoothing, vertex colours sRGB, atlas texture embedded.

## Files

| File | What it is |
|---|---|
| `Farmhouse_LV01..05.fbx` | Static levels. One MeshPart per component, named `LV0N_<Component>[_Glow]` |
| `Farmhouse_LV0N_Collision.fbx` | Simplified collision boxes/cylinders (`COL_LV0N_<group>`) |
| `Farmhouse_Upgrade_LV0X_LV0Y.fbx` | One armature (Root + 1 bone per moving component, rigid weights) + skinned parts + one baked take (60 fps, 252/288/312/360 frames) |
| `Farmhouse_Idle_Windmill.fbx` | Windmill rotor rig, 0–360 (1 turn / 6 s, linear loop) |
| `Farmhouse_Idle_ChristmasBells.fbx` | Bell swing rig, 0–120 (2 s loop) |
| `textures/T_Farmhouse_Atlas.png` | Palette atlas: one 32 px colour cell per material (closest filtering) |
| `Farmhouse_UpgradeData.json` / `.lua` | Tween/CFrame fallback data for every clip + static part centres |
| `Farmhouse_RuntimeEffects.json` | Neon parts, glass parts, PointLights, chimney smoke ParticleEmitter, light-on events, collision names |
| `Farmhouse_AnimationController.lua` | ModuleScript that plays upgrades from the data and runs idle effects |
| `build_report.json`, `export_report.json` | Validation numbers |

## Import into Studio

1. Import each `Farmhouse_LV0N.fbx` with the 3D Importer (keep part names; anchor all). Put the models in `ReplicatedStorage/Farmhouse/Levels` named `Farmhouse_LV01`…`Farmhouse_LV05`.
2. Set every MeshPart `TextureID` to the uploaded `T_Farmhouse_Atlas.png` (the importer usually does this from the embedded texture).
3. Add `Farmhouse_UpgradeData.lua` and `Farmhouse_AnimationController.lua` as ModuleScripts next to `Levels`.
4. Server:
   ```lua
   local Farmhouse = require(ReplicatedStorage.Farmhouse.Farmhouse_AnimationController)
   local fh = Farmhouse.new({ origin = slotCFrame, levels = ReplicatedStorage.Farmhouse.Levels, parent = plot.FarmObstacles })
   fh:SetLevel(1)
   fh:PlayUpgrade(2)
   ```
   `slotCFrame` = ground centre of the old `Farmhouse` slot, with its look direction set so the front (+Z of the data) faces the plot centre.
5. Collision: import `Farmhouse_LV0N_Collision.fbx`, set `Transparency = 1`, `CanCollide = true`, and set `CanCollide = false` on the visual parts if you want cheap collision.

## Skinned-rig route (optional)

Import `Farmhouse_Upgrade_*.fbx` as a rig and the take as an animation. Parts not yet built / already removed sit 60 m below ground, so hide them with the `appear` / `hide` times in the data, or use the controller (recommended).

## Runtime-only effects

These are not baked into the FBX:
- **Lights:** PointLights are created by the controller. During an upgrade they switch on at the `light_on` events.
- **Neon:** `_Glow` parts are switched to Neon.
- **Glass:** glass parts get Glass material with Transparency 0.55.
- **Smoke:** chimney smoke on LV4/LV5 is a ParticleEmitter (config in `Farmhouse_RuntimeEffects.json`).
