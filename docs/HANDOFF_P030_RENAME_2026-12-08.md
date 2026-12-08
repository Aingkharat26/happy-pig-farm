# Hand-off Log: Rename `P030` Model to `P030_MechaTigerWhite` (`2026-12-08`)

## 1. สถานะ Place / Studio
- **Place:** `[BETA TEST] HAPPY PIG FARM` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **TeamCreate Version:** `459` (`Saved to Roblox`)

## 2. สรุปการเปลี่ยนแปลง
- เปลี่ยนชื่อ Model Template ใน Studio จาก `P030_MechaTigerV2` เป็น `ServerStorage.AssetTemplates.Pigs.Limited.P030_MechaTigerWhite`
- อัปเดต `modelRefs.P030` ใน `ReplicatedStorage.Shared.Config.PigBreedRegistry` (บรรทัด 27) จาก `"P030_MechaTigerV2"` เป็น `"P030_MechaTigerWhite"` เพื่อให้ระบบ Spawn / Portrait ดึงโมเดลใหม่ได้ตรงกัน

## 3. ผลตรวจสอบ (QA)
- `ServerStorage.AssetTemplates.Pigs.Limited:FindFirstChild("P030_MechaTigerWhite") ~= nil` และไม่เหลือ `P030_MechaTigerV2`
- `script_grep` ยืนยัน `ReplicatedStorage.Shared.Config.PigBreedRegistry` บรรทัด 27 เป็น `P030="P030_MechaTigerWhite",`
- บันทึกขึ้น Roblox Cloud แล้ว (`TeamCreate Version 459`)
