# Hand-off Log — Merry the Elf NPC, Candy Cane Exchange Shop & Christmas Farm Arch Skin — 2026-12-13

## 1. Roblox Studio & TeamCreate Status
- **Place ID:** `117448148254928` (`[BETA TEST] Raise a Piggy!`)
- **TeamCreate Saved Version:** **563**

## 2. Uploaded Roblox Assets (Real Blender FBX & Clean UI PNGs)
| Asset | Source File | Roblox Asset ID | Notes |
|---|---|---|---|
| **Merry the Elf Character (FBX)** | `assets/characters/merry_the_elf/MerryTheElf_Character.fbx` | `111725741184862` | Approved, 8,920 tris, placed in Plaza at `(1.6, 3.5, 13.03)` facing `+X` |
| **Prop Candy Cane (FBX)** | `assets/characters/merry_the_elf/Prop_CandyCane.fbx` | `73064976228739` | Approved, 816 tris, placed beside Merry's left hand |
| **Prop Gift Sack (FBX)** | `assets/characters/merry_the_elf/Prop_GiftSack.fbx` | `72242332285060` | Approved, 3,532 tris, placed beside Merry's feet |
| **Christmas Farm Arch Skin (FBX)** | `assets/farm/christmas_farm_arch/ChristmasFarmArch.fbx` | `105898325203003` | Approved, 11,500 tris (`qa_check` roblox profile: `pass: True`, 0 errors/warnings), scaled `19.20 x 13.64 x 2.83` studs with `Neon` fairy lights + `PointLight` |
| **Candy Cane Exchange Shop BG** | `assets/ui/candy_cane_exchange_bg.png` | `rbxassetid://89469549139499` | `1024x867` RGBA transparent border, cleaned placeholder text & blanked ribbons |
| **Christmas Farm Arch Icon** | `assets/ui/icon_christmas_farm_arch.png` | `rbxassetid://87694629188553` | `332x218` RGBA rounded blue-sky preview for Slot 5 |

## 3. Studio Instances & Scripts Added / Updated
1. **NPC Placement:** `Workspace.World.FarmWorld.HappyPigValley.CommunityPlaza.VillageNPCs.MerryTheElf`
   - Standing at `(1.6, 3.5, 13.03)` in front of the cyan gift box at the Plaza Christmas Tree, facing `+X` toward the plaza (`4.75` studs tall matching Lily).
   - Includes `CharacterMesh` (real Blender FBX), `Prop_CandyCane`, `Prop_GiftSack`, `NPCName` BillboardGui, and `CandyCaneShopPrompt` ProximityPrompt.
2. **Farm Arch Skin Template:** `ReplicatedStorage.Shared.Assets.FarmSkins.ChristmasFarmArch`
   - Uses real Blender FBX (`105898325203003`) with `ArchPivot` at bottom center `(0, 0, 0)` to replace `Farm X.EntranceGate.StylizedGateArch` cleanly while preserving `OwnerSign`.
3. **Persistence (`ServerScriptService.Data.PigDataStore`):**
   - Added `economy.UnlockedGateSkins` (`table`) and `economy.EquippedGateSkin` (`string`).
4. **Server Service (`ServerScriptService.Services.CandyCaneShopService`, wired in `ServerScriptService.Main`):**
   - Exposes `ReplicatedStorage.Remotes.CandyCaneShopAction` (`RemoteFunction`): `GetState` & `Redeem`.
   - **Slot 5 (`Skin_ChristmasFarmArch`, `300 CC`):** Deducts `300` Candy Canes via `EconomyService.RemoveCandyCanes`, unlocks & equips `ChristmasFarmArch` onto the player's own farm entrance gate (subsequent clicks toggle equip/unequip for free). Auto-applies on join and restores default arch when player leaves.
   - **Slot 6 (`Pig_P025`, `1,500 CC`):** Deducts `1,500` Candy Canes and grants Adult `P025` (`Christmas Magic Sleigh Pig`) via `PigService.GrantAdultPig` (with automatic refund if grant fails).
5. **Client Shop GUI (`StarterPlayer.StarterPlayerScripts.UI.CandyCaneShopUI`):**
   - Opens on `CandyCaneShopPrompt` trigger (`IgnoreGuiInset = true`, transparent backdrop).
   - Displays live Candy Canes balance (`YOUR CANDY CANES`), Slots 1–4 as Coming Soon, Slot 5 (`EVENT SPECIAL`, Christmas Farm Arch `300 CC` + Equip/Unequip), and Slot 6 (`LIMITED EVENT PIG`, spinning 3D `P025` preview, `1,500 CC`).

## 4. Blender & QA Verification
- `tools/build_christmas_farm_arch.py`: `qa_check(profile="roblox")` **`pass: True` (0 errors, 0 warnings)**, saved `assets/farm/christmas_farm_arch/ChristmasFarmArch.blend` + `.fbx` + render `assets/farm/christmas_farm_arch/renders/christmas_farm_arch.png`.
- Verified `MerryTheElf` facing direction in Studio (`faceX > rootX` -> facing `+X` out into Plaza).

---

## 5. แก้ไข Error `NPCAnimationController` และใส่ Texture ให้โมเดล FBX (TeamCreate Version 565)

- **Place ID:** `117448148254928` (`TeamCreate` Saved Version **565**)
- **แก้ไข `StarterPlayer.StarterPlayerScripts.Controllers.NPCAnimationController`:**
  - เพิ่ม `local faceFolder = model:FindFirstChild("Face"); if not faceFolder then continue end` เพื่อไม่ให้ error `Face is not a valid member of Model "...MerryTheElf"`
- **Bake Diffuse Texture จาก Blender & ใส่สี/Texture ใน Studio:**
  - **ChristmasFarmArch** (`ReplicatedStorage.Shared.Assets.FarmSkins.ChristmasFarmArch`): กำหนด `MeshPart.Color` และ `Material` (`Wood`, `Grass`, `Neon`, `Snow`, `SmoothPlastic`) ให้ครบทั้ง 5 ชิ้นส่วน
  - **MerryTheElf** (`Elf_Hair`, `Elf_Collar`): กำหนด `MeshPart.Color` โดยตรง
  - **MerryTheElf & Props (Multi-material MeshParts):** Bake `512x512` Diffuse PNG จาก UVs ใน Blender (`CYCLES` GPU) และอัปโหลดใส่ `MeshPart.TextureID`:
    - `Elf_Hat` → `rbxassetid://128267026699542`
    - `Elf_Tunic_Arms` → `rbxassetid://115964307490844`
    - `Elf_Belt` → `rbxassetid://106606751957316`
    - `Elf_Legs_Boots` → `rbxassetid://83010982164346`
    - `Elf_FaceDetails` → `rbxassetid://108414098020499`
    - `Prop_CandyCane` → `rbxassetid://103372788346662`
    - `Prop_GiftSack` → `rbxassetid://120045775531748`

---

## 6. เจนรูปการ์ดใหม่เต็มกรอบสำหรับ Slot 5 & Slot 6 (TeamCreate Version 568)

- **Place ID:** `117448148254928` (`TeamCreate` Saved Version **568**)
- **รูปภาพประกอบการ์ดใหม่ (`464×252` RGBA มุมมนตรงสัดส่วนกรอบเส้นประ):**
  - `assets/ui/icon_christmas_farm_arch.png` → `rbxassetid://117667353433160` (Slot 5: ซุ้มประตูฟาร์มคริสต์มาส)
  - `assets/ui/icon_sleigh_pig_p025.png` → `rbxassetid://140497757083588` (Slot 6: หมูรถเลื่อนคริสต์มาส P025 แทน `ViewportFrame` เดิม)
- **แก้ไข `StarterPlayer.StarterPlayerScripts.UI.CandyCaneShopUI`:** อัปเดต Asset IDs ใหม่ทั้ง 2 ช่อง และปรับระยะ `Preview_N` ให้อยู่ภายในกรอบเส้นประพอดี

---

## 7. เพิ่มแอนิเมชัน Merry the Elf, หน้าต่างจัดการสกินซุ้มประตูใน "ขยายฟาร์ม" และแก้ปุ่ม ล็อกอิน/ออร์เดอร์ เลื่อนซ่อน (TeamCreate Version 569)

- **Place ID:** `117448148254928` (`TeamCreate` Saved Version **569**)
- **ไฟล์ที่แก้ไข:**
  1. `StarterPlayer.StarterPlayerScripts.Controllers.NPCAnimationController`: เพิ่ม procedural idle animation (ขยับหายใจ/โยกตัวเบาๆ + ไม้เท้าลูกกวาดขยับตาม) และ approach animation (หันตัวรับและกระโดดทักทายเมื่อผู้เล่นเดินเข้าใกล้ `< 13 studs`) ให้ `MerryTheElf`
  2. `StarterPlayer.StarterPlayerScripts.UI.GameHUD` (`openUpgradeModal` → แท็บ `ขยายฟาร์ม`): เพิ่มการ์ด **🎄 สกินซุ้มประตูหน้าฟาร์ม** แสดงรูป `ChristmasFarmArch`, สถานะปลดล็อก, และปุ่ม **สวมใส่สกิน / ถอดสกินออก**
  3. `StarterPlayer.StarterPlayerScripts.UI.NewSystemsUI`: เชื่อม `LoginOrdersRow` (`ล็อกอิน` และ `ออร์เดอร์`) กับ `player:GetAttributeChangedSignal("HudLeftCollapsed")` และ `ViewportSize` ให้เลื่อนซ่อน/แสดงพร้อมแถบเมนูซ้ายใน `GameHUD`

---

## 8. แก้จุดหมุนแอนิเมชันของ MerryTheElf ให้อยู่ติดพื้น (TeamCreate Version 570)

- **Place ID:** `117448148254928` (`TeamCreate` Saved Version **570**)
- **แก้ไข `StarterPlayer.StarterPlayerScripts.Controllers.NPCAnimationController`:**
  - คำนวณจุด `GroundPos` (กึ่งกลางใต้เท้าจาก `GetBoundingBox()`) และ `Offset` จาก `BasePivot` เพื่อหมุนแกน `Y` รอบจุดใต้เท้าโดยตรง และให้ `bob >= 0` เสมอ ทำให้ Merry the Elf ยืนติดพื้นและหมุนตัวรับผู้เล่นอยู่กับที่ ไม่ลอยหรือหมุนเหวี่ยงรอบจุดอื่น

---

## 9. นำแอนิเมชัน MerryTheElf ออกให้ยืนนิ่งตามที่ผู้ใช้ต้องการ (TeamCreate Version 571)

- **Place ID:** `117448148254928` (`TeamCreate` Saved Version **571**)
- **แก้ไข `StarterPlayer.StarterPlayerScripts.Controllers.NPCAnimationController`:** นำบล็อกขยับ `CharacterMesh` / `Prop_CandyCane` ออก คงไว้เฉพาะ `local faceFolder = model:FindFirstChild("Face"); if not faceFolder then continue end` เพื่อให้ Merry the Elf ยืนนิ่งอยู่กับที่โดยไม่มี error
