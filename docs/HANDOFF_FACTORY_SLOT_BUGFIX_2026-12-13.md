# Hand-off Log: Fix FarmFull / SpawnFailed Bug After Factory Processing (`2026-12-13`)

## 1. สถานะ Place / Studio
- **Place:** `[BETA TEST] Raise a Piggy!` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **TeamCreate Version:** `540` (`Saved to Roblox`)

## 2. สาเหตุของบัคและจุดที่แก้ไข
- **สาเหตุ:** เดิม `FarmUpgradeAndFactoryService` ตอนรับคำสั่ง `Process` (ส่งหมูเข้าโรงงานแปรรูป) ทำแค่ `model:Destroy()` และ `PigDataStore.Remove(player, id)` โดยไม่ได้เรียก `PigService.RemoveOwnedPig(player, id)` ทำให้:
  1. `active[id]`, `owned[player][id]`, และ `total` ใน `PigService` ไม่ถูกลบ เกิดสล็อตค้าง (Ghost Slot) จนดึงหมูเข้าฟาร์มหรือซื้อหมูใหม่ไม่ได้ (`SpawnFailed`)
  2. หากหมูที่ส่งแปรรูปกำลังตั้งท้องอยู่ `pregnancies` ยังค้างจองช่องว่างใน `Breeding.Available(player)` ทำให้ขึ้น `FarmFull`
- **การแก้ไข:**
  1. **`ServerScriptService.Services.FarmUpgradeAndFactoryService`:**
     - เปลี่ยนมาเรียก **`PigService.RemoveOwnedPig(player, id)`** เพื่อให้เคลียร์ `active`, `owned[player]`, `total`, `Shower`, `Care` และอัปเดต `PigCount` / `StoredPigCount` ครบถ้วน
     - ล้าง `PregnancyId` และแถวใน `PigDataStore.Pregnancies(player)` (รวมถึงของคู่ผสม) หากหมูที่แปรรูปมีสถานะตั้งท้องค้างอยู่
  2. **`ServerScriptService.Pigs.PigBreedingService` (`Breeding.Available`):**
     - เปลี่ยนเงื่อนไขจาก `if not mother or not mother.InStorage then` เป็น `if mother and not mother.InStorage then` เพื่อไม่ให้แม่หมูที่ถูกลบ/แปรรูปไปแล้วค้างจองช่องในฟาร์ม

## 3. ผลตรวจสอบ (Playtest QA)
- ทดสอบใน Studio Playtest จริง:
  - ส่งหมูเข้าโรงงานแปรรูป `FarmFactory:InvokeServer("Process", "771f4623-6acd-4cf9-b9b2-096def369c0f")` → `true, "Started"` (`avail: 6`, `cap: 7`)
  - ดึงหมูจากคลังเข้าฟาร์มทันที `PigStorageAction:InvokeServer("Withdraw", storedId)` → `true, "Withdrawn"`
  - `get_console_output` ไม่มี Script Error
