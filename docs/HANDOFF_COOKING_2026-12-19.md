# Hand-off: ครัวในสวน + มินิเกมทำอาหาร + อาหารเสีย + ป้อนอาหารหมู (Bond)

วันที่: 2026-12-19 ถึง 2026-12-20 · Studio TeamCreate **v915** (ยังไม่ publish) · tag ในโค้ด `[Cooking 2026-12-19]`

## คำสั่ง owner
"ทำครัวในสวนผู้เล่น มีหม้อบราๆ เวลาทำอาหารให้มี มินิเกมส์ด้วยในการทำอาหาร ทำปิดจะได้อาหารที่ผิดพลาดนำไปขายทิ้งได้อย่างเดียว" + spec จาก coordinator (ตัวเลือก ก)

## ไฟล์ / ตำแหน่ง
| Repo | Studio | หน้าที่ |
|---|---|---|
| `src/Shared/Config/RecipeConfig.lua` (ใหม่) | `ReplicatedStorage.Shared.Config.RecipeConfig` | 30 เมนู F001-F030 (Tier, CookTime, Ingredients, Icon), TierInfo, FailedDishes T1-T4, ค่าความยากมินิเกม, ของโปรดต่อ SpeciesId |
| `src/Shared/Config/MaterialRegistry.lua` | เดียวกัน | ต่อท้าย: อาหาร F001-F030 (`Cooked = true`) + `FAILED_DISH_T1..T4` (`FailedDish = true`) |
| `src/Server/Services/CookingService.lua` (ใหม่) | `ServerScriptService.Services.CookingService` | Remotes `CookingAction` / `CookingEvent`, ทำอาหาร, คิดคะแนน, ซื้อ/ขาย, ป้อน/Bond |
| `src/Server/World/BuildFarmKitchens.lua` (ใหม่) | `ServerScriptService.World.BuildFarmKitchens` | สร้างครัวในทุกฟาร์ม (`EnsureAll` ตอนเซิร์ฟเริ่ม) |
| `src/Client/UI/KitchenUI.client.lua` (ใหม่) | `StarterPlayer.StarterPlayerScripts.UI.KitchenUI` | หน้าครัว + มินิเกม + VFX ป้อนหมู |
| `src/Client/UI/GameHUD.client.lua` | `...UI.GameHUD` | กระเป๋าแสดงอาหาร/อาหารเสีย (อาหารเสียไม่มีรูป → ตัวหนังสือ) |
| `src/Client/UI/HudLayoutGuard.client.lua` | เดียวกัน | PANELS `{ "KitchenUI", "Window" }` |
| `src/Server/Main.server.lua` | `ServerScriptService.Main` | `CookingService.Start()` |
| — (มีเฉพาะ Studio) | `ServerScriptService.Pigs.PigProgression` | `Rate()`: FavBuffEnd ×1.15 / NormalBuffEnd ×1.05 |

ครัว: `Workspace.World.FarmPlots.Farm N.FarmObstacles.FarmKitchen` · origin = FarmBounds.CFrame × (−31, −14, 0) หมุน −90° (แถบว่างข้างรั้วซ้าย) · Pot มี ProximityPrompt `KitchenCookPrompt` · `KitchenReturnPoint` (ForagingService.homeCFrame ใช้จุดนี้)

## การเก็บข้อมูล
- อาหารและอาหารเสียเก็บใน `Economy.Materials` ผ่าน MaterialRegistry (ไม่ได้แยกตาราง) → กระเป๋า/InventoryService ใช้ได้ทันที
- `Economy.CookedFoods[id]` = จำนวนครั้งที่ทำสำเร็จ · `Economy.DiscoveredFavorites[species] = true`
- หมูแต่ละตัว: `BondXP`, `BondLevel`, `FavBuffEnd`, `NormalBuffEnd`, `LastBondFeedTime` (os.time) — PigDataStore เก็บฟิลด์ใหม่ให้อัตโนมัติ; model attribute BondLevel/BondXP/FavBuffEnd/NormalBuffEnd
- อาหารที่ทำสำเร็จขายที่ร้านรับซื้อของป่าไม่ได้ (ForagingService รับเฉพาะ ForageConfig.Ingredients)

## มินิเกม (server-authoritative)
1. StartCook: server หักวัตถุดิบทันที, สุ่มแผน (โซนเข็ม/phase, จังหวะคน, ลำดับวัตถุดิบ+ของหลอก 3 เลน) ส่งให้ client
2. client เล่น: เตรียมตัว 1 วิ → ด่าน 1 เตา (กด "หยุด!" ตอนเข็มในโซนเขียว ครบ Required ครั้ง) → ด่าน 2 คนหม้อ (วงแหวนหดมาทับหม้อ กด "คน!") → ด่าน 3 แตะวัตถุดิบในสูตรที่ลอยผ่าน; คีย์บอร์ดกด Space ได้ (ด่าน 1-2)
3. FinishCook: client ส่งเวลาแตะ → server คิดคะแนนเองจากแผน, เฉลี่ย 3 ด่าน ≥ PassScore (0.5/0.55/0.6/0.65) = ผ่าน; ใช้เวลาน้อยกว่า CookTime+1−1.5 วิ = TooFast (พลาด); ไม่ส่งผลภายใน 90+CookTime วิ / ยอมแพ้ / ออกเกม = พลาด
4. ผ่าน → ได้อาหาร 1 ชิ้น · พลาด → `FAILED_DISH_T<tier>` ขายที่แท็บ "ขายอาหารเสีย" 20/60/150/400

## ป้อนอาหาร / Bond (ทำแล้ว)
- อาหารปกติ: บัฟโต +5% 5 นาที, +10 Bond XP · ของโปรด: +15% 10 นาที (Lv4+ 12 นาที), +30 XP, เหรียญ 40 × rarity (Lv3+ +25%), ข้อความ "FAVORITE!" + เหรียญกระจาย
- กินซ้ำ = รีเซ็ตเวลาบัฟ ไม่ซ้อน · XP คูลดาวน์ 3 นาที/ตัว (บัฟยังได้)
- ของโปรดครั้งแรกต่อสายพันธุ์: เหรียญครั้งเดียว 250/500/1,000/2,500/5,000/8,000/15,000 + แสดงชื่อของโปรดในแท็บป้อนหมู
- VFX ทุกคนเห็น: BillboardGui บนหมู (รูปอาหาร + "อร่อย!"/"FAVORITE!") + เสียง

## ทดสอบ (Studio Play)
- เปิดหน้าครัวด้วย hook, การ์ด 30 เมนูรูป owner, 4 คอลัมน์, ตัวหนังสือบนปุ่มอ่านออก
- ทำอาหาร auto perfect = ผ่าน 100% (เตา 100/คน 100/ใส่ของ 100) อาหารเข้ากระเป๋า
- ส่งผลว่าง = พลาด FAILED_DISH_T1 · ส่งเร็ว 1 วิ = TooFast · session ปลอม = NoSession · ยืนไกล = TooFar
- ขายอาหารเสีย +20 · ซื้อแป้ง 2 = −80 · ป้อนหมู +10 XP, บัฟ 288 วิ, FedFX บน `Farm 1.Blue Mist Pig.RootPart`
- 800x360: UIScale 0.58 → แผง 545x336 พอดีจอ (คำนวณ; ไม่ได้เปิด device sim เพราะมีอีก session ใช้ Play อยู่ในเวลาเดียวกัน)
- Console ไม่มี Script Error · บันทึก v915

### Studio test hooks
- `player:SetAttribute("StudioKitchenTest", "OPEN" | "TAB:Cook|Shop|Sell|Feed" | "COOK:F001" | "CLOSE")`
- `player:SetAttribute("StudioKitchenAuto", "perfect")` เล่นมินิเกมให้อัตโนมัติ (Studio เท่านั้น)
- ให้ของ: temp Script ใน ServerScriptService เรียก `InventoryService.AddMaterial` (execute_luau require แยก cache)
- ⚠ `multi_edit` ที่ใช้ `replace_all` ไม่ทำงานใน Studio — แก้ทีละจุด แล้วเทียบ hash ของ Source กับไฟล์ใน repo

## ยังค้าง
1. **ตัวครัวสร้างด้วย Part (SmoothPlastic/Brick)** — ขัดกฎ owner 2026-12-20 (ห้ามปั้นโมเดลใน Roblox) → ต้องปั้นใหม่ใน Blender, upload เป็น MeshPart, เก็บ Pot (prompt), KitchenReturnPoint, ป้ายไว้เป็น Part ล่องหน; `BuildFarmKitchens` จะต้องเปลี่ยนเป็นวาง Model จาก asset
2. รูปอาหารเสีย T1-T4 และไอคอนครัว — รอ owner ส่ง (ตอนนี้แสดงตัวหนังสือ, ห้าม emoji)
3. ไอคอนหัวใจ Bond Lv2 ข้างชื่อหมู, Pig Index แสดงของโปรดที่ค้นพบ, Lv5 ลดเวลาพัก Expedition 10% (`CookingService.Bond.ExpeditionRestCutLv5` ยังไม่ต่อ), ท่าหมุนกระโดด + หน้ายิ้มเป็นรูป
4. `PigProgression` มีเฉพาะใน Studio (ไม่มีไฟล์ใน repo) · repo `GameHUD.client.lua` เก่ากว่า Studio มาก่อนแล้ว
5. ข้อความ hint ในมินิเกมบนมือถือเล็ก (~9px ที่ scale 0.58) — ถ้า owner เห็นว่าอ่านยาก ให้ขยาย TextSize ของ gHint/Count
