# Hand-off Log: Remove `P026_MechaTigerPig` (`2026-12-08`)

## 1. สถานะ Place / Studio
- **Place:** `[BETA TEST] HAPPY PIG FARM` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **TeamCreate Version:** `455` (`Saved to Roblox`)

## 2. สรุปการเปลี่ยนแปลง (นำ `P026_MechaTigerPig` ออกจากเกม ตัวผู้เล่น และคลังเก็บหมู)
1. **ลบ Model Template ออกจากเกม:**
   - ลบ `ServerStorage.AssetTemplates.Pigs.Limited.P026_MechaTigerPig` ออกเรียบร้อย
2. **ลบข้อมูลสายพันธุ์ออกจาก Registry (`ReplicatedStorage.Shared.Config.PigBreedRegistry`):**
   - ลบแถว `P026` (`MechaTigerPig`) และค่าที่ผูกกับ `P026` ทั้งหมด (`motions`, `modelRefs`, `bodyScales`, `animProfiles`, `isObtainable`, `FixedGender`, `BreedingEnabled`)
   - `OrderedIds` คงเหลือ: `P001, P002, P023, P025, P030` (ยังคง `P030` `MechaTigerV2` ไว้ครบถ้วน)
3. **การลบออกจากตัวผู้เล่น คลังเก็บหมู และ Pigdex อัตโนมัติ (`ServerScriptService.Data.PigDataStore`):**
   - เมื่อผู้เล่นเข้าเกม `PigDataStore.Open` จะรัน `migrate()` และ `cleanDiscoveries()` โดยตรวจสอบ `BreedRegistry.ById[record.BreedId]` และ `BreedRegistry.BySpecies[record.Species]`
   - เนื่องจาก `P026` / `MechaTigerPig` ถูกลบออกจาก `PigBreedRegistry` แล้ว หมู `P026` ทั้งในฟาร์ม (`session.Pigs`), ในคลังเก็บหมู (`InStorage == true`), และใน `Discoveries` (Pigdex) จะถูกคัดออกอัตโนมัติและบันทึกทับลง `OwnedPigs_v1` DataStore
4. **อัปเดตสคริปต์อื่น ๆ ที่อ้างอิง `P026`:**
   - `StarterPlayer.StarterPlayerScripts.Controllers.PigAnimationController` — ลบเงื่อนไข `BreedId == "P026"`
   - `StarterPlayer.StarterPlayerScripts.UI.RewardsAndAdminUI` — ลบเงื่อนไข `id == "P026"` ในแท็บ Pigs ของ Admin UI
   - `ServerScriptService.Pigs.PigAI` — ลบเงื่อนไข `P026` (คง `P030` ไว้)
   - `ServerScriptService.Pigs.PigCareService` — ลบเงื่อนไข `petBreedId == "P026"` (คง `P030` ไว้)
   - `ReplicatedStorage.Shared.Config.PigAnimationConfig` — อัปเดตคอมเมนต์ `-- P026:` เป็น `-- P030:`

## 3. ผลตรวจสอบ (QA)
- ตรวจสอบด้วย `execute_luau` หลังแก้ไข:
  - `PigBreedRegistry.ById["P026"] == nil`
  - `PigBreedRegistry.BySpecies["MechaTigerPig"] == nil`
  - `table.find(OrderedIds, "P026") == nil`
  - `ServerStorage.AssetTemplates.Pigs.Limited:FindFirstChild("P026_MechaTigerPig") == nil`
  - `P030` (`MechaTigerV2`) และ `P030_MechaTigerWhite` ยังใช้งานได้ตามปกติ
- `script_grep` คำว่า `MechaTigerPig` ไม่พบในสคริปต์ใด ๆ แล้ว
