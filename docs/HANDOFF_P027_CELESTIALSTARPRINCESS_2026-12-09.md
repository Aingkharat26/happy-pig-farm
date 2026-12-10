# Hand-off — P027 Celestial Star Princess Pig (Special) — 2026-12-09

## สรุป
หมูตัวใหม่ **P027 Celestial Star Princess Pig** (เจ้าหญิงหมูดวงดาว) ทำใน Blender ตาม reference sheet ของผู้ใช้
- หมูกลมอ้วน ขาสั้น หูพับไปข้างหน้า หางขดเล็ก
- ผิวกาแล็กซี่ไล่สี: น้ำเงินเข้ม → indigo-violet, มีละอองดาวสีทอง
- เส้นกลุ่มดาวเรืองแสงสีทองที่สีข้างทั้งสองข้างและหลัง
- ดาวทองบนหน้าผาก
- จมูกชมพูมีรูจมูก 2 รู, แก้มชมพูมีกระดาวเล็ก ๆ
- ตาโตเป็นประกาย: ม่านตาม่วงเข้ม, จุดสะท้อนแสงขาว + ประกายดาว, มีขนตา, ยิ้มอ่อน ๆ
- **เครื่องประดับ**
  - มงกุฎ tiara ทองลายฟิลิกรี: อัญมณีดาวคริสตัลสีลาเวนเดอร์ตรงกลาง, ดาวเล็ก, สร้อยมุกห้อย + มุกหยดน้ำ, จี้พระจันทร์เสี้ยว
  - ปกลูกไม้ระบาย 2 ชั้น (ขาวมุก + ลาเวนเดอร์ โปร่งแสงมีรูลายลูกไม้) + สร้อยมุก + จี้พระจันทร์เสี้ยวสีทองที่อก
  - กำไลทองประดับดาวที่กีบทั้ง 4 ขา
- **VFX aura** (อยู่ใน collection `P027_VFX_Aura` แยก เปิด/ปิดได้)
  - วงโคจรเรืองแสง 3 วง (ทอง / ฟ้าพาสเทล) เอียงคนละมุม
  - ดาวเคราะห์คริสตัลจิ๋ว 4 ดวง + ดาวทอง 1 ดวงวิ่งตามวง
  - ดาวทองลอย 11 ดวง, ละอองดาวโคจร 3 ชั้น, ดาวตกพร้อมหาง
  - วงเวทย์ดาวบนพื้นใต้เท้า
  - ทุกอย่างวนลูปพอดี 120 เฟรม (24 fps = 5 วิ)

**เลข ID:** ใช้ **P027** เพราะมี P024, P025, P026 (V1 ถูกลบออกแล้วแต่ไม่นำเลขกลับมาใช้), P030 แล้ว ส่วน P027–P029 ยังว่าง (ค้นทั้ง repo แล้ว)

**วิธีสร้าง:** สร้างด้วยสคริปต์ทั้งหมด สร้างใหม่ได้ทุกเมื่อ
- add-on socket ของ Blender ที่เปิดอยู่ (127.0.0.1:9876) **ไม่ได้เปิด server** รอบนี้ จึงรันผ่าน Blender 5.3.1 CLI (`blender -b`) แทน
- ไม่ได้แตะ scene ที่เปิดค้างอยู่ใน Blender ของผู้ใช้เลย
- สคริปต์ `p027_build.py` รองรับโหมด live ด้วย: `python scripts\blender_live.py scripts\p027_build.py` จะสร้างเป็น scene ใหม่ชื่อ `P027_CelestialStarPrincess` ไม่ทับงานเดิม

## ตำแหน่งไฟล์
ต้นฉบับบนเครื่อง: `D:\ModelPigHappyPigFarm\P027_CelestialStarPrincess\`

| ไฟล์ | รายละเอียด |
|---|---|
| `P027_CelestialStarPrincess.blend` | ไฟล์ hero: collections `P027_Pig`, `P027_Accessories`, `P027_VFX_Aura`, `P027_Stage` (ไฟ, พื้น, world สีกรมท่ามีดาว) |
| `P027_CelestialStarPrincess_Game.blend` | ไฟล์ hero + collection `P027_Game` (mesh เกม bake แล้ว) + `P027_Game_VFX` |
| `scripts/p027_lib.py` | helper: รูปทรง, ดาว, พระจันทร์เสี้ยว, ท่อ, material |
| `scripts/p027_build.py` | สร้างทั้งฉาก (ใช้ `p027_vfx.py` + `p027_stage.py`) |
| `scripts/p027_render.py` | render ภาพนิ่ง/วิดีโอ: `--shots`, `--engine`, `--samples`, `--video`, `--game` |
| `scripts/p027_game.py` | สร้าง game mesh + bake + export FBX/GLB |
| `scripts/p027_sheet.py` | ประกอบ reference sheet (Python + Pillow) |
| `renders/` | `P027_beauty.png` (3/4 + VFX เต็ม), `P027_beauty_far.png`, turnaround ไม่มี VFX: `P027_front/side/back/q34.png`, close-up `P027_tiara.png`, `P027_collar.png`, ตรวจ game mesh `P027_GameMesh_front/q34/tiara.png` |
| `sheets/P027_CelestialStarPrincess_RefSheet.png` | reference sheet 3200x1900 |
| `videos/P027_idle_aura_loop_0001-0120.mp4` | วิดีโอ idle + aura loop (EEVEE 1440x810, 5 วิ) |
| `textures/T_P027_<Part>_{Color,Roughness,Metalness,Emissive}.png` | texture เกม (Body/Tiara/Collar 1024, Cuffs 512) |
| `export/` | FBX/GLB + `P027_game_report.json` |

ใน repo: `assets/pigs/CelestialStarPrincess/`
- มี scripts, renders, sheets, textures, video, `P027_game_report.json`
- ไม่มี .blend/.fbx/.glb เพราะ `.gitignore` กันไว้ ไฟล์พวกนี้อยู่บนเครื่องตาม path ด้านบน

## Game version (สำหรับ Roblox — ยังไม่ได้ import)
ทุก mesh ต่ำกว่า 20k tris (Roblox limit) และไม่เกิน 15k:

| Mesh | Tris | Texture | หมายเหตุ |
|---|---|---|---|
| `P027_Game_Body` | 14,991 | 1024 | ผิว + จมูก + ตา + ขนตา + ปาก + หู + หาง |
| `P027_Game_Glow` | 5,050 | – | กลุ่มดาว + ดาวหน้าผาก + กระแก้ม → ใน Roblox ใช้ Material **Neon** สี (255,190,90) |
| `P027_Game_Tiara` | 7,532 | 1024 | ทอง + มุก + อัญมณีดาว |
| `P027_Game_Collar` | 13,994 | 1024 | ลูกไม้ 2 ชั้น (alpha อยู่ใน ColorMap → AlphaMode Transparency) + มุก + จี้ |
| `P027_Game_Cuffs` | 6,000 | 512 | กำไลกีบ 4 ขา |
| **รวมตัวหมู** | **47,567** | | |
| VFX kit | 2,560 ต่อวง x3, วงเวทย์ 4,000, ดาวเคราะห์ 960 ต่อดวง, หางดาวตก 640 | – | ใช้ Neon/Beam ใน Roblox |

- Bake แบบ selected-to-active จาก hero mesh (Cycles GPU)
  - สีพื้น / metal / alpha ใช้วิธีส่งค่าผ่าน emission (ถ้าใช้ DIFFUSE bake ทองจะออกมาสีดำ — แก้แล้วรอบนี้)
  - roughness ใช้ ROUGHNESS bake
- Export
  - `export/P027_Game_<Part>.fbx` (แยกชิ้น)
  - `P027_CelestialStarPrincess_Game.fbx` (รวม 5 ชิ้น)
  - `P027_CelestialStarPrincess_Game.glb`
  - `P027_CelestialStarPrincess_VFXKit.fbx`
- FBX ตั้งค่า: Apply Scalings = FBX Units Scale, Embed textures, ไม่มี leaf bones
- ขนาดตัวหมู 0.80 x 1.49 x 1.19 m (กว้าง x ยาว x สูง) หัวหัน -Y ของ Blender (= -Z ใน Roblox แบบ P030)
- ยังไม่มีริก/แอนิเมชันสำหรับเกม ใน Blender มีแค่ idle หายใจ (scale ของ `P027_Pig_Root`) + VFX วนลูป

## Asset ID
- ยังไม่มี: ยังไม่อัปโหลด/ยังไม่ import เข้า Roblox Studio ตามคำขอ (ให้ผู้ใช้ดู render ก่อน)

## สำรองไว้
- ไม่ได้แก้/ลบไฟล์เดิมใด ๆ ทุกอย่างเป็นไฟล์ใหม่ในโฟลเดอร์ `P027_CelestialStarPrincess`
- ไฟล์ .blend สร้างใหม่ได้จากสคริปต์ทุกเมื่อ (`p027_build.py` → `p027_game.py`)

## ทดสอบ / QA แล้ว
- build สำเร็จจาก scene ว่าง: hero 106,773 tris (pig) + 29,236 (accessories) + 32,836 (VFX)
- render พรีวิว 3 รอบ แล้วแก้
  - สีเข้มขึ้นให้เป็นน้ำเงินกรมท่า/indigo, ลดแสง, look = AgX Punchy
  - วงโคจรบางลงและเอียงไม่บังหน้า
  - หูพับไปข้างหน้ามากขึ้น ขอบสีชมพูในหูเรียบขึ้น
  - มงกุฎใหญ่ขึ้น 1.25 เท่า
  - เพิ่มมุกที่หายไป, จี้พระจันทร์หันหน้าออก, ขนตาบางลง
- render จริง Cycles 192 samples 1920x1080 (8 ภาพ) ตรวจด้วยตาแล้ว
- game mesh: render ตรวจ bake แล้ว (`renders/P027_GameMesh_*.png`) สี/ทอง/ลูกไม้/กลุ่มดาวออกถูกต้อง
- ขนาดไฟล์ export ไม่เป็นศูนย์ทุกไฟล์ (ดู `P027_game_report.json`)

## ค้าง / ข้อสังเกต
1. **รอผู้ใช้ดู render และอนุมัติดีไซน์** ก่อนทำต่อ
2. ยังไม่ได้ทำริก + แอนิเมชันเกม (Idle/Walk/Eat/Show) และยังไม่ได้ทำ installer Roblox
   - ทำตาม pipeline P025/P030: GLB + AnimPoses → rbxm → `ServerStorage.AssetTemplates.Pigs.<Rarity>.P027_CelestialStarPrincess` + `PigBreedRegistry`
3. tier "Special" ยังไม่มีใน registry: ต้องตัดสินใจว่าจะใส่ใน `Limited` หรือสร้าง rarity ใหม่
4. ขอบสีชมพูในหูยังเป็นขั้นบันไดเล็กน้อยใน game mesh (มาจากการกำหนด material ต่อ face) ถ้าต้องการเนียนขึ้นให้ทำ mask ใน shader แล้ว bake ใหม่
5. ลูกไม้ใน Roblox ต้องตั้ง `SurfaceAppearance.AlphaMode = Transparency` และควรเปิด `DoubleSided`
6. ครั้งหน้าถ้าต้องการให้ทำสดใน Blender ที่เปิดอยู่ ให้กด Start server ของ add-on MCP ก่อน (port 9876)

## วิธีทำต่อ
```powershell
cd D:\ModelPigHappyPigFarm\P027_CelestialStarPrincess
$bl = "E:\SteamLibrary\steamapps\common\Blender\blender.exe"
& $bl -b --factory-startup --python-exit-code 1 -P scripts\p027_build.py                 # hero .blend
& $bl -b P027_CelestialStarPrincess.blend -P scripts\p027_render.py -- --samples 192      # ภาพนิ่งทั้งหมด
& $bl -b P027_CelestialStarPrincess.blend -P scripts\p027_render.py -- --video --engine EEVEE --samples 32 --scale 75 --out videos
& $bl -b P027_CelestialStarPrincess.blend -P scripts\p027_game.py                         # game mesh + bake + FBX
python scripts\p027_sheet.py                                                               # reference sheet
```
- ค่าที่ปรับบ่อยอยู่ต้นไฟล์ `p027_build.py`: palette, `SK` (ขนาดตัว/หัว/ขา), `CONST` (กลุ่มดาว), `CREST_S` (ขนาดมงกุฎ)
- VFX อยู่ที่ `RINGS` ใน `p027_vfx.py`
- มุมกล้องอยู่ที่ `CAMS` ใน `p027_render.py`

---

## รอบ 2 (2026-12-09) — เอฟเฟคแสง + Aura ตามภาพ concept ใหม่ของผู้ใช้
ผู้ใช้ขอ: "ให้มีเอฟเฟคแสงด้วยนะ Aura ด้วยนะ" พร้อมภาพ concept ใหม่ (หมูอยู่กลางวงโคจรทอง, ดาวเคราะห์คริสตัล, กลุ่มดาว, ดาวตก, วงแสงบนพื้น)

### สิ่งที่เปลี่ยน
- **ดีไซน์ตัวหมู**
  - หูทั้ง 2 ข้างพับไปข้างหน้าแล้วห้อยลง (เดิมข้างหนึ่งดูตั้งเหมือนเขา)
  - มงกุฎย้ายขึ้นไปอยู่ตรงกลางบนหัว ระหว่างหู และตั้งตรงขึ้น
  - จี้พระจันทร์เสี้ยวย้ายมาห้อยตรงกลาง ให้สมมาตร
  - หางขดใหญ่ขึ้นและม้วนขึ้น มองเห็นชัดจากด้านข้าง
  - ชมพูในหูเปลี่ยนเป็น mask แบบไล่ระดับ (vertex attribute `pink` + material `M_P027_GalaxyEar`) ขอบเนียน ไม่เป็นขั้นบันไดแล้ว
- **Aura ใหม่** (`scripts/p027_vfx.py` เขียนใหม่ทั้งไฟล์ ยังอยู่ใน collection `P027_VFX_Aura` เปิด/ปิดได้)
  - วงโคจรทอง 3 วง (A/B/C) เป็นหลัก + วงลาเวนเดอร์-ฟ้าเส้นบาง 1 วง (D) ทุกวงมี halo เรืองแสง
  - ดาวเคราะห์คริสตัลใส 6 ดวงวิ่งตามวง ข้างในมีเกลียวทอง / ดาวทอง / ละอองทอง (มีลูกแก้วทองที่มีดาวข้างใน และลูกสีทองอ่อน)
  - ละอองดาวสีทองตามวง หนาแน่นตรงด้านหลังดาวเคราะห์
  - กลุ่มดาวลอย 4 กลุ่ม (ดาวต่อเส้น), ดาวลอย 9 ดวง, ประกายรอบตัว
  - ดาวตกมุมขวาบน
  - glow อุ่นรอบตัวหมู (rim glow shell) + ไฟ PointLight สีทองที่ค่อย ๆ เต้น
  - วงเวทย์ + วงแสงบนพื้น
  - bloom ใน compositor แรงขึ้น (0.55 → 0.85)
  - ทุกอย่างวนลูปพอดี 120 เฟรม
- **Game textures**
  - Emissive mask ใช้สเกลค่าจริง (emission 3.0 = 1) กำไลกีบไม่เรืองแสงเกินแล้ว
  - ขอบชมพูในหูเนียนขึ้น
- **Roblox VFX kit (ใหม่, ยังไม่ import)**
  - Mesh `export/roblox_vfx/` (สร้างด้วย `scripts/p027_roblox_vfx.py`) จำนวน tris:
    - RingGold 1,152 / RingThin 960
    - Planet 360 / PlanetCoreStar 20 / PlanetCoreSwirl 340
    - Star 20 / ConstellationCluster 164
    - ShootingStarTrail 288 / GroundCircle 586
    - ไฟล์: แยกชิ้น `.fbx` + รวม `P027_RobloxVFX_Meshes.fbx`
  - Sprite `export/roblox_vfx/textures/` (สร้างด้วย `scripts/p027_roblox_tex.py`)
    - `T_P027_FX_Sparkle4` (ประกาย 4 แฉก)
    - `T_P027_FX_Star5` (ดาวทอง)
    - `T_P027_FX_Dust` (ละออง)
    - `T_P027_FX_SparkleFlipbook_4x4` (ประกายกระพริบ 16 เฟรม)
    - `T_P027_FX_RingTrail` (Beam/Trail ละอองตามวง)
    - `T_P027_FX_GroundCircle` (decal วงเวทย์)
    - `T_P027_FX_Glow`
    - พรีวิวรวม: `renders/P027_RobloxVFX_Sprites.png`
  - สคริปต์แผน `roblox/P027_AuraController.lua` (ModuleScript ฝั่ง client, คอมเมนต์ไทย, **ยังไม่ได้ใส่ใน Studio**)

### แผนติดตั้งใน Roblox (ทำหลังผู้ใช้อนุมัติ)
**Instance tree**
```
ReplicatedStorage.Assets.VFX.P027Aura          (Folder: template)
  RingGold        MeshPart  Neon  Color 255,170,70     (P027_RVFX_RingGold)
  RingThin        MeshPart  Neon  Color 170,170,255    (P027_RVFX_RingThin)
  Planet          MeshPart  Glass Transparency 0.35 Reflectance 0.3
  PlanetCoreStar  MeshPart  Neon  Color 255,200,110
  PlanetCoreSwirl MeshPart  Neon  Color 255,200,110
  Star            MeshPart  Neon  Color 255,200,110
  Constellation   MeshPart  Neon  Color 255,215,150
ReplicatedStorage.Shared.Modules.P027Aura      (ModuleScript = roblox/P027_AuraController.lua)
<pig model>.P027Aura (สร้างตอนรันบน client)
  AuraCore (Part ใส) -> PointLight + ParticleEmitter x3
  GroundCircle (Part บาง) -> Decal วงเวทย์ (หมุนช้า)
  RingA..D + Planet + Core (Anchored, CanCollide=false, CastShadow=false) + Trail ตามดาวเคราะห์
```

**ParticleEmitter**
| ชื่อ | Texture | Rate | Lifetime | Size | อื่น ๆ |
|---|---|---|---|---|---|
| Stardust | Dust | 40 | 1.5–2.8 | 0.08xL/4 → 0 | ทรงกลมผิว, LightEmission 1, สีทอง → ทองอ่อน |
| Sparkles | SparkleFlipbook 4x4 | 6 | 0.8–1.2 | 0.35xL/4 | Flipbook OneShot, LightEmission 1 |
| FloatStars | Star5 | 2 | 3–4 | 0 → 0.25xL/4 → 0 | ลอยขึ้น (Acceleration Y 0.15), RotSpeed ±40 |

(L = ความยาวตัวหมูใน stud)

**แสงและการหมุน**
- PointLight: สี 255,185,110, Brightness 2.2 (เต้น ±0.4), Range 2.2xL, Shadows ปิด
- หมุนด้วย `RenderStepped` ฝั่ง client
  - วงหมุน 0.2 รอบ/วินาที (A, C ทางหนึ่ง / B, D สวนทาง)
  - มุมเอียงวงเท่ากับใน Blender
  - ดาวเคราะห์วิ่งตามวง + core หมุนในตัว
  - decal พื้นหมุน 0.6 rad/s
- ต้องอัปโหลด sprite 7 ไฟล์แล้วใส่ asset id ใน `TEX` ที่หัวสคริปต์
- ถ้าใช้ทั้งฟาร์มหลายตัว ควรเปิดออร่าเฉพาะตอนอยู่ใกล้กล้อง

### ไฟล์ render รอบ 2 (ใน repo: `assets/pigs/CelestialStarPrincess/`)
- `renders/P027_beauty.png` (aura เต็ม), `renders/P027_beauty_far.png`
- `renders/P027_front.png`, `P027_side.png`, `P027_back.png`, `P027_q34.png`, `P027_tiara.png`, `P027_collar.png`
- `renders/P027_GameMesh_front/q34/tiara.png`
- `sheets/P027_CelestialStarPrincess_RefSheet.png`
- `videos/P027_idle_aura_loop_0001-0120.mp4`
- `renders/P027_RobloxVFX_Sprites.png`

### Tris รอบ 2
- Hero: หมู 107,157 / เครื่องประดับ 29,076 / aura 153,067 (render เท่านั้น)
- Game: Body 14,991 / Glow 5,050 / Tiara 7,372 / Collar 13,994 / Cuffs 6,000

### สำรองไว้
- ผลงานรอบ 1 ทั้งหมด (renders, sheets, videos, textures, .blend ทั้ง 2 ไฟล์, VFXKit.fbx เดิม) อยู่ที่ `D:\ModelPigHappyPigFarm\P027_CelestialStarPrincess\backup\round1_2026-12-09\`
- ใน git ดูรอบ 1 ได้ที่ commit `1e1968c`

### ทดสอบแล้ว
- build ใหม่จาก scene ว่างสำเร็จ
- render พรีวิว 1 รอบ แล้วลด rim glow ลง และขยายดาวเคราะห์ให้ใหญ่และสว่างขึ้น
- render จริง Cycles 192 samples 8 ภาพ ตรวจด้วยตาแล้ว
- bake game ใหม่ แล้ว render ตรวจ: กำไลไม่เรืองแสงเกิน, ขอบชมพูในหูเนียน
- export VFX kit สำเร็จ (ดู `export/roblox_vfx/P027_RobloxVFX_report.json`)
- **ยังไม่ได้ทดสอบใน Roblox** (ยังไม่ import)

### ค้าง
- รอผู้ใช้อนุมัติดีไซน์ + aura
- ยังไม่ได้ import เข้า Studio และยังไม่ได้อัปโหลด sprite (ยังไม่มี asset id)
- ยังไม่มีริก/แอนิเมชันเกม
- tier "Special" ใน registry ยังต้องตัดสินใจ
- glow รอบตัวใน render ทำให้ผิวดูสว่าง/ขุ่นขึ้นเล็กน้อย
  - ปรับได้ที่ `rim_glow_mat()` ใน `p027_vfx.py` (ค่า `fa` = ความทึบ, `st` = ความแรง)

---

## รอบ 3 (2026-12-09) — นำลงเกมเป็น **P021** (Roblox Studio, TeamCreate v490, ยังไม่ publish)
ผู้ใช้สั่ง: "นำลงเกมส์เลยเป็น P021" — งานนี้สร้างใน Blender ในชื่อ P027 แต่ในเกมใช้ ID **P021**

### P021 เดิมคืออะไร
- เดิม P021 = **Ninja Hog** (Epic/Special "นินจา") แต่**ถูกลบออกจาก `PigBreedRegistry` ไปก่อนแล้ว** และไม่มีโมเดลเหลือใน `ServerStorage.AssetTemplates.Pigs` (โฟลเดอร์ `Special` ว่าง)
- ที่ยังเหลืออยู่คือโค้ดเก่าที่อ้าง `"P021"`:
  - `PigStats` (+40% พลังผจญภัย, `NinjaCritBonus`)
  - `AdventureService` / `CoopBossService` (`IsNinja`)
  - `FarmUpgradeAndFactoryService.applyNinjaAccessories` (ใส่อนุภาคนินจาสีแดง)
  - `Localization.BreedRaritySpecial` ("Special ★★★★★ (Ninja)")
  - คอมเมนต์ใน `FestivalGachaService`
- สิ่งที่ผมแก้:
  - ปิดอนุภาคนินจาสำหรับ P021 (ไม่ให้ทับ aura)
  - เอาคำว่า "(นินจา)/(Ninja)" ออกจากชื่อ tier Special
- **โบนัสเกมเพลย์ของนินจายังทำงานกับ P021** (+40% พลังผจญภัย, ถูกนับเป็นนินจาใน Adventure/CoopBoss) ต้องให้ผู้ใช้ตัดสินใจว่าจะเก็บไว้หรือเอาออก
- ถ้ามีผู้เล่นที่ยังมีข้อมูลหมู P021 (นินจา) เก่าใน DataStore หมูตัวนั้นจะกลายเป็นเจ้าหญิงดาว

### สิ่งที่เพิ่ม/เปลี่ยนในเกม
- **Template**: `ServerStorage.AssetTemplates.Pigs.Special.P021_CelestialStarPrincess`
  - RootPart อยู่ที่จุดกำเนิด เท้าอยู่ที่ y=0
  - 20 bone (ริกแบบเดียวกับ P030: bone แบนใต้ Root)
  - AnimSaves 6 ท่า: `01_Idle` `02_Walk` `03_Run` `04_Eat` `05_Sleep` `06_HappyJump`
  - 10 MeshPart:
    - Body / Tiara / Collar / Cuffs ใช้ SurfaceAppearance (Color/Roughness/Metalness/Emissive)
    - Glow ใช้ Neon ทองอ่อน
    - AuraGold Neon / AuraHalo Neon ใส 0.82 / AuraLav Neon / AuraGlass Glass ใส 0.45 / AuraGround Neon
  - `P021_AuraVolume` (ลูกบอลล่องหน เชื่อมกับ RootPart) มี:
    - PointLight `P021_AuraLight`
    - ParticleEmitter: `P021_Stardust`, `P021_Sparkles` (flipbook 4x4), `P021_FloatStars`
- **`PigBreedRegistry`**: เพิ่ม `P021 CelestialStarPrincessPig`
  - ชื่อ "Celestial Star Princess Pig" / "หมูเจ้าหญิงดาวกาแล็กซี่"
  - **Rarity "Special"** (tier นี้มีครบทั้งเกมอยู่แล้ว: สี, growth, economy, leaderboard, ข้อความ)
  - ★5, BasePower 80, ได้จาก "Special Event", IsObtainable, ผสมพันธุ์ได้
  - BodyScale **1.5** (สูงราว 4.6 stud ตอนโต, วงออร่ากว้างราว 8.4 stud)
- **`ImportedPigSkin`**: เพิ่ม `bindCelestialAura` / `stepCelestialAura` (สำเนาที่ `roblox/ImportedPigSkin_P021_block.lua`)
  - หมุนวง A–D, ดาวลอย และวงเวทย์บนพื้นทุกเฟรม (ฝั่ง client)
  - กลุ่มดาวลอยขึ้นลง และไฟเต้น
  - ปิดทั้งหมดเมื่อ `workspace:GetAttribute("PigSpecialEffects") == false`
  - ตั้ง aura ให้ `CanQuery=false` (คลิกทะลุได้)
- **`PigAnimationController`**: เพิ่ม P021 ในเงื่อนไข Idle → Walk/Run แบบเดียวกับ P023/P025/P030
- **`FarmUpgradeAndFactoryService`**: P021 ไม่ใส่อนุภาคนินจาแล้ว
- **`Localization`**: ชื่อ tier Special ไม่มี "(นินจา)" แล้ว

### Asset ID
| อะไร | Asset ID | Image ID (ใช้ในเกม) |
|---|---|---|
| ริก + mesh (GLB → Model) | 128604321029624 | – |
| AnimSaves (rbxm) | 128396405015282 | – |
| T_P021_Body_Color / Rough / Metal / Emissive | Decal 117126432156407 / 117850208810373 / 107467943708654 / 88195825421685 | 73795085641399 / 134967260249720 / 114701514300311 / 89175881276970 |
| T_P021_Collar_Color / Rough / Metal / Emissive | 96256507898112 / 112618157956743 / 82446953564054 / 80668465419246 | 76314456484399 / 78286768943345 / 116060343313817 / 116881091941391 |
| T_P021_Cuffs_Color / Rough / Metal / Emissive | 89334913386463 / 100324930451366 / 76264264050093 / 122696561706082 | 132594570824026 / 135793696246500 / 138807645448068 / 140217564503731 |
| T_P021_Tiara_Color / Rough / Metal / Emissive | 120239862424280 / 93400098300059 / 78076158910656 / 124108637367366 | 81200318483082 / 75503916197193 / 121344875092086 / 130056352876355 |
| FX Dust / Glow / SparkleFlipbook / Star5 / Sparkle4 | 108203870156674 / 104259709700018 / 109796166617212 / 137755880133772 / 103596125007794 | 132289028589529 / 125742611731763 / 117217093629112 / 94078402300613 / 121354712709448 |

### Tris ในเกม (ต่อ 1 ตัว)
- รวม 61,377 tris
- ตัวหมู: Body 14,991 / Glow 5,050 / Tiara 7,372 / Collar 13,994 / Cuffs 6,000
- ออร่า: AuraGold 6,824 / Halo 3,072 / Lav 1,472 / Glass 1,344 / Ground 1,258

### Pipeline (ทำซ้ำได้)
1. ส่งออกจาก Blender (headless, ไม่ save .blend) ได้ GLB + `P021_AnimPoses.json` + `P021_Export.json` ใน `roblox/`
   ```
   blender -b P027_CelestialStarPrincess_Game.blend --python-exit-code 1 -P scripts/p021_roblox.py
   ```
2. `python scripts/p021_animsaves_rbxm.py` → `roblox/P021_AnimSaves.rbxm`
3. อัปโหลดด้วย Open Cloud `POST /assets/v1/assets`
   - GLB/rbxm เป็น Model
   - PNG เป็น Decal แล้วหา image id ด้วย `InsertService:LoadAsset(decalId)`
4. รัน `roblox/install_p021_template.lua` ใน Studio (Edit) เพื่อสร้าง template ใหม่
- ไฟล์ .glb และ .rbxm อยู่ในเครื่องที่ `D:\ModelPigHappyPigFarm\P027_CelestialStarPrincess\roblox\` (ไม่อยู่ใน git)

### สำรองไว้
- `ServerStorage.Backups.P021Install_2026-12-09` เก็บสคริปต์ต้นฉบับก่อนแก้: `ImportedPigSkin`, `PigBreedRegistry`, `FarmUpgradeAndFactoryService`, `Localization`, `PigAnimationController`
- ไม่ได้ลบโมเดลใด ๆ ในเกม (P021 เดิมไม่มีโมเดลเหลือแล้ว)

### ทดสอบแล้ว (Studio Play)
- Admin GivePig P021 → ClaimAll → GrowAllAdult: หมูเกิดใน Farm 1 (`Workspace.World.FarmPlots.Farm 1`)
  - scale 1.5
  - เดินได้ หลับ/ตื่นได้ (ท่า 05_Sleep ตัวต่ำลง ขาพับ)
- ออร่า:
  - วงหมุนจริง (Bone.Transform ของ Aura_Ring_A เปลี่ยนทุกเฟรม)
  - เห็นวงทอง วงเวทย์บนพื้น ดาวลอย และประกาย
- Output: ไม่มี script error
  - มีเตือน "Asset content representation is being generated" ช่วงแรก เพราะ asset เพิ่งอัปโหลด หายเองเมื่อประมวลผลเสร็จ
- ประสิทธิภาพ: client ~157 fps (เฟรมแย่สุด 16 ms) ตอนมีหมู P021 1 ตัวในฟาร์ม
- ภาพหน้าจอ: `assets/pigs/CelestialStarPrincess/renders/roblox/P021_Studio_Play_Front.jpg`, `P021_Studio_Play_Sleep.jpg`, `P021_Studio_Play_Farm_Wide.jpg`
- Save ลง Roblox แล้ว (**TeamCreate v490**), **ยังไม่ได้ publish**

### ค้าง / ทำต่อ
- ผู้ใช้ตัดสินใจ: โบนัสนินจาเก่า (+40% พลัง, `IsNinja`) จะเก็บให้ P021 หรือเอาออก
- ถ้าจะ publish ให้ผู้ใช้กด Publish เอง
- ยังไม่มีท่าโชว์พิเศษ (show action แบบ P023/P025/P030) และยังไม่มีเสียง
- ยังไม่ได้ทำไอคอน/การ์ดสีพิเศษใน Admin panel และร้านค้า
- ยังไม่ได้ตั้งราคา/ช่องทางได้รับจริง (`EconomyConfig.PigPrices`, gacha/event) ตอนนี้ได้จาก Admin เท่านั้น
- ปรับขนาด: แก้ `bodyScales.P021` ใน `PigBreedRegistry`
- ปรับความเร็ววงหมุน: แก้ `CELESTIAL_SPIN` ใน `ImportedPigSkin`
- ปรับความสว่าง: ค่า `LOOK` / emitter ใน `install_p021_template.lua` (รันใหม่ได้)
