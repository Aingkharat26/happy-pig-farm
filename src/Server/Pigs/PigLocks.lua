--!strict
-- [CoopBooth 2026-12-15] ล็อกหมูชั่วคราว (เก็บใน memory เท่านั้น ไม่เซฟ) เช่น หมูที่ตั้งในซุ้มยืมพ่อแม่พันธุ์
-- หมูที่ถูกล็อก: ขาย / แปรรูป / ส่งออเดอร์ / ลบ / เก็บโกดัง / ออกสำรวจ / ผสมในคอก ไม่ได้
-- ตรวจใน: PigDataStore.Remove, PigBreedingService.Reason, PigService.StorePig/commerce,
--          ExpeditionService.checkEligibility, FarmUpgradeAndFactoryService (แปรรูป)
local PigLocks = {}

type Lock = { OwnerUserId: number, Reason: string }
local locks: { [string]: Lock } = {}

function PigLocks.Lock(ownerUserId: number, pigId: string, reason: string): boolean
	local existing = locks[pigId]
	if existing and existing.OwnerUserId ~= ownerUserId then
		return false
	end
	locks[pigId] = { OwnerUserId = ownerUserId, Reason = reason }
	return true
end

function PigLocks.Unlock(pigId: string?)
	if type(pigId) == "string" then
		locks[pigId] = nil
	end
end

function PigLocks.UnlockOwner(ownerUserId: number)
	for id, lock in locks do
		if lock.OwnerUserId == ownerUserId then
			locks[id] = nil
		end
	end
end

-- คืนรหัสเหตุผล (เช่น "BoothLocked") ถ้าหมูถูกล็อก ไม่งั้น nil
function PigLocks.Reason(pigId: any): string?
	if type(pigId) ~= "string" then
		return nil
	end
	local lock = locks[pigId]
	return if lock then lock.Reason else nil
end

function PigLocks.IsLocked(pigId: any): boolean
	return PigLocks.Reason(pigId) ~= nil
end

return PigLocks
