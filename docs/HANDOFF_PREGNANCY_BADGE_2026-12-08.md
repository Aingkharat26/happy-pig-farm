# Hand-off Log: Fix Pregnancy Badge Position Above Pig Head (`2026-12-08`)

## 1. สถานะ Place / Studio
- **Place:** `[BETA TEST] HAPPY PIG FARM` (`placeId: 117448148254928`, `universeId: 10780225925`)
- **TeamCreate Version:** ล่าสุดหลังบันทึก (`Saved to Roblox`)

## 2. สาเหตุและสรุปการแก้ไข
- **สาเหตุ:** เดิม `BillboardGui` (`PigStageBadge`) ใน `StarterPlayer.StarterPlayerScripts.UI.PigCareHUD` มีขนาด `168x96` แต่ตั้ง `PregnantCard.AnchorPoint = (0.5, 0)` และ `Position = UDim2.new(0.5, 0, 1, -4)` ทำให้ป้ายห้อยลงมาต่ำกว่าจุดยึดจนทับลำตัวหมู อีกทั้ง `StudsOffsetWorldSpace` (`extY * 0.78 + 1.1`) ยังอยู่ต่ำเกินไปเมื่อเทียบกับตำแหน่ง `PrimaryPart`
- **การแก้ไข (`StarterPlayer.StarterPlayerScripts.UI.PigCareHUD`):**
  1. ปรับขนาด `BillboardGui` (`PigStageBadge`) เป็น `UDim2.fromOffset(172, 42)`
  2. จัดกึ่งกลาง `PregnantCard` ด้วย `AnchorPoint = Vector2.new(0.5, 0.5)` และ `Position = UDim2.fromScale(0.5, 0.5)` (ไม่ห้อยลงด้านล่างอีก)
  3. ยก `bill.StudsOffsetWorldSpace` เป็น `Vector3.new(0, math.max(2.8, extY * 0.95 + 1.25), 0)` เพื่อให้ลอยเหนือหัวหมูชัดเจน
  4. ขยับ `sickBadges` (`sb.StudsOffsetWorldSpace`) ขึ้นเป็น `math.max(2.2, extY * 0.95 + (if isPreg then 2.55 else 0.85))` เพื่อไม่ให้ทับป้ายตั้งท้อง

## 3. ผลตรวจสอบ (QA)
- ตรวจสอบ `PigCareHUD` ใน Studio (`execute_luau`) ยืนยันค่า `bill.Size`, `pregCard.Position`, และ `StudsOffsetWorldSpace` ครบถ้วน
- บันทึก Place ขึ้น Roblox Cloud แล้ว
