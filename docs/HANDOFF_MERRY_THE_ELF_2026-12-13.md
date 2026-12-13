# Hand-off Log — Merry the Elf (3D NPC & Props) — 2026-12-13

## 1. Overview
- **Character:** Merry the Elf (Event Merchant — Candy Cane Shop) for *Raise a Piggy!* (Roblox)
- **Built Live in:** Blender `5.3.1` (`MCP for Blender` on `localhost:9876`)
- **Builder Script:** `tools/build_merry_the_elf.py`
- **Local Output Files (`.blend` / `.fbx` ignored by `.gitignore`, textures/renders/script synced to GitHub):**
  - `assets/characters/merry_the_elf/MerryTheElf.blend` (`387,235 bytes`)
  - `assets/characters/merry_the_elf/MerryTheElf_Character.fbx` (`289,292 bytes`, `-Z Forward, +Y Up`, embedded face texture)
  - `assets/characters/merry_the_elf/Prop_CandyCane.fbx` (`36,972 bytes`)
  - `assets/characters/merry_the_elf/Prop_GiftSack.fbx` (`121,100 bytes`)
  - `assets/characters/merry_the_elf/textures/T_MerryTheElf_Face.png` (`1024x1024` stylized rosy cheek blush & warm smile)
  - `assets/characters/merry_the_elf/renders/merry_the_elf_turnaround.png`
  - `assets/characters/merry_the_elf/renders/merry_the_elf_wireframe.png`
  - `assets/characters/merry_the_elf/renders/prop_candycane.png`
  - `assets/characters/merry_the_elf/renders/prop_giftsack.png`

## 2. Scene Hierarchy, Topology & Dimensions
All origins/pivots are strictly at `(0, 0, 0)` (bottom center between feet / ground plane `Z = 0`), scale `(1, 1, 1)`, upright `+Z` Up facing `-Y` in Blender (exported as `-Z` Forward, `+Y` Up for Roblox).

### Collection: `MerryTheElf_Character` (**8,920 tris total** — target `6,000–9,500 tris`)
| Object | Tris | Dimensions (m) | Notes |
|---|---:|---|---|
| `Elf_Head` | 720 | `0.668 x 0.415 x 0.470` | Chibi head, pointed elf ears, button nose, neck, `T_MerryTheElf_Face.png` UV |
| `Elf_FaceDetails` | 600 | `0.257 x 0.063 x 0.114` | Glossy dark-brown eyes + white specular highlights + curved eyebrows |
| `Elf_Hair` | 832 | `0.484 x 0.483 x 0.393` | Layered front bangs, sideburns, scalloped back nape cap |
| `Elf_Hat` | 1,268 | `0.672 x 0.527 x 0.461` | Fluffy white trim, even crimson stripe, drooping green cap (+X left), golden jingle bell |
| `Elf_Tunic_Arms` | 2,552 | `0.902 x 0.330 x 0.312` | Forest-green tunic, white hem, 2 gold buttons, A-pose (~35°), jagged red elbow cuffs, striped forearms, smooth hands |
| `Elf_Collar` | 880 | `0.381 x 0.336 x 0.176` | 7-point jagged crimson collar shawl, neck wrap, back scarf tail |
| `Elf_Belt` | 364 | `0.416 x 0.348 x 0.072` | Dark brown waist belt + hollow chamfered golden buckle & prong |
| `Elf_Legs_Boots` | 1,704 | `0.348 x 0.248 x 0.335` | Brown trousers, red/white striped socks, red cuffs, curled-toe warm-brown elf boots + gold toe bells |

### Collection: `MerryTheElf_Props` (origins at `(0, 0, 0)`, hidden in viewport by default to avoid overlapping character at origin)
| Object | Tris | Dimensions (m) | Notes |
|---|---:|---|---|
| `Prop_CandyCane` | 816 | `0.282 x 0.072 x 0.720` | Smooth helical diagonal red/white striped candy cane |
| `Prop_GiftSack` | 3,532 | `0.467 x 0.410 x 0.584` | Burlap sack with tied rope torus + bow tails, 3 wrapped gift boxes, 2 helical mini candy canes |

## 3. QA Verification (`blender-asset-qa`, `roblox` profile)
- **`MerryTheElf_Character`:** `pass: True` — **0 errors, 0 warnings**
- **`Prop_CandyCane`:** `pass: True` — **0 errors, 0 warnings**
- **`Prop_GiftSack`:** `pass: True` — **0 errors, 0 warnings**
- **Visual Check:** Verified Front, Right (Side), Back, 3/4 material views + wireframe view via Blender MCP `look`.

## 4. Next Steps
- Optional: Rig `MerryTheElf_Character` (Roblox R15 / custom armature) or import `MerryTheElf_Character.fbx`, `Prop_CandyCane.fbx`, and `Prop_GiftSack.fbx` directly into Roblox Studio via Asset Manager.
