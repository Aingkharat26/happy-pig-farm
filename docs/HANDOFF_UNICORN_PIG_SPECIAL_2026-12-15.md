# Hand-off — Special-Tier Unicorn Pig (`UnicornPiggySpecial`) Rig, Animations & VFX — 2026-12-15

## 1. Status & Scope
- **Asset**: **Unicorn Pig (หมูยูนิคอน)** — **Special Tier (ระดับ Special)**, rigged, animated, and equipped with full Special-tier pastel rainbow VFX directly in the user's live **Blender 5.3.1** session.
- **Roblox Studio Status**: Not yet imported into Roblox Studio (`[BETA TEST] HAPPY PIG FARM`, `PlaceId: 117448148254928`, `UniverseId: 10780225925`, TeamCreate remains clean at Version `683`). Ready for Roblox import upon user approval.
- **Roblox Asset IDs**: Pending upload (Blender phase complete; FBX/GLB + VFX PNG sprites ready).

---

## 2. Blender 5.3 Deliverables (Local Workspace)
Root folder: `D:\ModelPigHappyPigFarm\UnicornPiggy_Special\`

| File | Size | Description |
|---|---|---|
| `UnicornPiggy_SourceBackup.blend` | Raw backup | Untouched backup of original 499,594-tri `Mesh_0` before optimization |
| `UnicornPiggy_Special_AnimatedVFX.blend` | `48.43 MB` | Active live Blender scene: `_Source_HighPoly` (hidden backup), `UnicornPig_Character`, `UnicornPig_VFX`, `UnicornPig_Stage`, all PBR & VFX textures packed |
| `exports/UnicornPiggy_Special_Skinned.fbx` | `44.71 MB` | Roblox-preset FBX (`UnicornPig_Rig` + `UnicornPig_Mesh` + all 8 baked Actions, no leaf bones, embedded textures) |
| `exports/UnicornPiggy_Special_Skinned.glb` | `34.63 MB` | glTF 2.0 binary (`UnicornPig_Rig` + `UnicornPig_Mesh` + all 8 Actions, `+Y` up) |
| `exports/UnicornPiggy_Special_VFXKit.fbx` | `0.57 MB` | Static 3D VFX meshes (ribbons, stars, hearts, moons, horn core, magic circle disc) |
| `textures/T_UnicornPig_FX_MagicCircle.png` | `2048×2048` | Seamless pastel rainbow ground magic circle (5-point stars, crescent moons, spiral swirls, pearl dots) — ready for Roblox `Decal` |
| `textures/T_UnicornPig_FX_HoofRipple.png` | `1024×1024` | Concentric pastel rainbow hoof ripple texture |
| `textures/T_UnicornPig_FX_StarFlare.png` | `1024×1024` | Radiant white-gold & pastel rainbow horn starburst flare sprite — ready for Roblox `ParticleEmitter` |

Mirrored into Git repository (`happy-pig-farm/assets/pigs/UnicornPiggySpecial/`):
- `scripts/build_unicorn_animations.py`
- `scripts/build_unicorn_vfx.py`
- `scripts/gen_unicorn_vfx_textures.py`
- `renders/UnicornPig_Special_HeroBeauty.png`
- `renders/UnicornPig_Special_MagicBlessing_Climax.png`
- `renders/UnicornPig_Special_MagicBlessing_Strip.png`
- `textures_vfx/T_UnicornPig_FX_{MagicCircle,HoofRipple,StarFlare}.png`

---

## 3. Mesh, Rig & Special-Tier Animation Suite

### Game-Ready Mesh (`UnicornPig_Mesh`)
- Decimated from `499,594` tris (`Mesh_0`, preserved hidden in `_Source_HighPoly`) to **`17,800` tris** (`8,882` verts) preserving UVs (`UVMap`, 4K PBR Color/Roughness/Metallic/Normal packed in `M_UnicornPig_PBR` + subtle pearlescent clearcoat).
- Centered cleanly on `X = 0`, stance-centered on `Y = 0`, facing `-Y`, resting strictly on `Z = 0.0000` (`0.53 × 0.94 × 0.76 m`).

### Armature (`UnicornPig_Rig`, 23 Bones: 22 Deform + 1 Root)
- **Bone Collections**: `Core` (`Root`, `Body`, `Spine`), `Head` (`Head`, `Horn`, `Ear_L`, `Ear_R`, `Mane_1`, `Mane_2`), `Wings` (`Wing_L_1`, `Wing_L_2`, `Wing_R_1`, `Wing_R_2`), `Legs` (`Leg_FL/FR/BL/BR`, `Hoof_FL/FR/BL/BR`), `Tail` (`Tail_1`, `Tail_2`).
- `QUATERNION` rotation mode on all pose bones, zero bone scale keys (Roblox-safe), `0` weights on `Root`, `<= 4` influences per vertex.

### 8 Special-Tier Actions (30 FPS, Fake User + Muted NLA Tracks)
| Action Name | Frames | Duration | Role |
|---|---|---|---|
| `01_Idle` | `1..91` | `3.00s` | Dreamy royal breathing, gentle head/ear glance, periodic fairy-wing shimmer & flowing tail |
| `02_Walk` | `1..31` | `1.00s` | Bouncy royal diagonal prance trot with hoof curl, ear bob & rhythmic wing bounce |
| `03_Run` | `1..25` | `0.80s` | Pegasus glide-gallop with airborne wing-assisted bounds |
| `04_Eat` | `1..61` | `2.00s` | Cute trough nibble with 4 rapid chomps, ear bounces, happy tail wag & wing flutters |
| `05_Sleep` | `1..91` | `3.00s` | Tucked loaf cloud nap with slow deep breathing & tiny dreamy ear/wing twitch |
| `06_HappyJump` | `1..41` | `1.33s` | Anticipation crouch, mid-air joy hop with double wingbeat & playful hoof kicks |
| `07_Special_MagicBlessing` *(Active Preview)* | `1..121` | `4.00s` | **Signature Special Skill**: Charge bow → Pegasus wingbeat levitation (`+0.225m`) → Unicorn Horn figure-8 starlight blessing sweep → feather-soft descent |
| `08_Special_HoverFloat` | `1..61` | `2.00s` | **Signature Special Hover Idle**: Effortless angelic levitation (`+0.165m`) above magic circle with rhythmic wingbeats |

---

## 4. Special-Tier Unicorn VFX (`UnicornPig_VFX`, 48 Objects, 120f Seamless Loop)
1. **Horn Tip Magic Starburst (`VFX_HornTip_Anchor` — Bone-Parented to `Horn`)**:
   - Tracks the unicorn horn tip dynamically across every animation.
   - 3 crossed `T_UnicornPig_FX_StarFlare` translucent pastel rainbow starburst planes + rotating 3D `VFX_HornStarCore_3D` gem + shadowless pulsing `VFX_Horn_MagicLight` — surges in scale & brightness during the `07_Special_MagicBlessing` climax.
2. **Swirling Pastel Rainbow Energy Ribbons (`VFX_Ribbons_Root`)**:
   - `VFX_Ribbon_BodySwirl_Main` + `VFX_Ribbon_BodySwirl_Twin`: layered translucent 5-band pastel rainbow (`Pink → Gold → Mint → Cyan → Lavender`) diagonal bands wrapping the torso with continuously scrolling UV shimmer (`LINEAR` + `CYCLES`).
   - `VFX_Ribbon_HornArc`: sweeping upper rainbow ribbon arcing past the left cheek right through the horn tip and trailing behind the mane/wings.
   - `VFX_Ribbon_BackWisp`: delicate rear halo trail for 360° depth.
3. **Floating Celestial Charms (`VFX_Celestials_Root`)**:
   - `16` glowing 3D 4-point diamond stars, `4` plump 3D pastel pink hearts, `4` symmetrical pale-gold crescent moons (all bobbing & twinkling seamlessly), plus `295` fine orbiting pastel stardust motes (`Gold`, `Pink`, `Cyan`) kept clear of the face sightline.
4. **Pastel Rainbow Ground Magic Circle & Hoof Ripples (`VFX_MagicCircle_Root`)**:
   - `VFX_MagicCircle_Main` (`+90°/120f` 4-fold seamless rotation) + counter-rotating `VFX_MagicCircle_OuterHalo` (`-90°/120f`) + 4 pulsing hoof ripple rings + shadowless soft pastel uplight.
5. **Stage & Bloom (`UnicornPig_Stage`)**:
   - Seamless radially-faded studio floor, 3-point soft pastel studio lights, hero 3/4 camera (`Stage_HeroCamera`), and Blender 5.3 Compositor `CompositorNodeGlare` (`Type = "Bloom"`, `Quality = "High"`) enabled for both Render & Live Viewport.

---

## 5. QA & Verification Results
- `qa_check.py (profile="roblox")` on `UnicornPig_Mesh`: **PASS** (`0` errors, `17,800` tris `<= 20,000`, `0` boundary/non-manifold edges, `0` n-gons, `0.0%` OOB UVs, `ground_z = 0.0`).
- `rig_check.py (profile="game")` on `UnicornPig_Rig`: **PASS** (`0` errors, `23` bones / `22` deform, `unweighted = 0`, `over_4 = 0`, `not_normalized = 0`, `weights_on_root = 0`, `weights_on_nondeform = 0`).
- `loop_check.py`: **8 / 8 clips PASS** (`loops = true`, `hitches = 0`).
- Visual renders verified (`UnicornPig_Special_HeroBeauty.png`, `UnicornPig_Special_MagicBlessing_Climax.png`, `UnicornPig_Special_MagicBlessing_Strip.png`).

---

## 6. Pending Next Steps
1. Review live animations & VFX in Blender (`Spacebar` plays `07_Special_MagicBlessing`; switch actions in Dope Sheet / Action Editor to preview all 8 clips).
2. Upon user approval, assign a BreedId (e.g. `P031` or next available Special ID), upload FBX/GLB + VFX textures to Roblox Open Cloud, build `ServerStorage.AssetTemplates.Pigs.Special.<BreedId>` + `Client` Aura/VFX controller, and register in `PigBreedRegistry`.
