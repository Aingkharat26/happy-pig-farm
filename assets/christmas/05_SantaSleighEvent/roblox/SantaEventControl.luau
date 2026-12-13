--!strict
-- Studio: ServerScriptService.Services.SantaEventControl (ModuleScript) — copy of the installed version, 2026-12-13
--[[
    SANTA SLEIGH EVENT CONTROL (2026-12-13)
    จุดกลางสำหรับ "เปิด/ปิดอีเวนต์เลื่อนซานต้า" — ใช้โดยคำสั่งแอดมิน (/santaevent, ปุ่มในแผงแอดมิน F2)
    และป้ายบอกเวลา EventBoardDisplay (อ่าน attribute บน ReplicatedStorage)

    สถานะ (attribute บน ReplicatedStorage, เวลาเป็น workspace:GetServerTimeNow()):
      SantaEvent_Active     : boolean
      SantaEvent_StartedAt  : number
      SantaEvent_EndsAt     : number
      SantaEvent_NextStart  : number   (รอบถัดไป ถ้ามีการตั้งเวลา)
      SantaEvent_StartedBy  : string

    สัญญาณสำหรับสคริปต์ server ของอีเวนต์ (เลื่อน/กวาง/ของดรอป) ที่จะติดตั้งภายหลัง:
      ServerStorage.SantaEventSignals.StartRequested  (BindableEvent) :Fire(duration: number, by: string)
      ServerStorage.SantaEventSignals.StopRequested   (BindableEvent) :Fire(reason: string)
      หรือ require โมดูลนี้แล้วต่อ SantaEventControl.Started / SantaEventControl.Stopped
]]

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")

local SantaEventControl = {}
SantaEventControl.DEFAULT_DURATION = 180 -- วินาที
SantaEventControl.MIN_DURATION = 30
SantaEventControl.MAX_DURATION = 1800

local function signal(name: string): BindableEvent
	local folder = ServerStorage:FindFirstChild("SantaEventSignals")
	if not folder then
		folder = Instance.new("Folder")
		folder.Name = "SantaEventSignals"
		folder.Parent = ServerStorage
	end
	local ev = folder:FindFirstChild(name)
	if ev and ev:IsA("BindableEvent") then
		return ev
	end
	local b = Instance.new("BindableEvent")
	b.Name = name
	b.Parent = folder
	return b
end

local startSignal = signal("StartRequested")
local stopSignal = signal("StopRequested")
SantaEventControl.Started = startSignal.Event
SantaEventControl.Stopped = stopSignal.Event

function SantaEventControl.IsActive(): boolean
	return ReplicatedStorage:GetAttribute("SantaEvent_Active") == true
end

function SantaEventControl.Stop(reason: string?)
	-- แอดมินสั่งหยุด = ยกเลิกรอบที่ตั้งเวลาไว้ด้วย (หมดเวลาเองไม่ยกเลิก)
	local hadSchedule = false
	if reason ~= "timeout" then
		hadSchedule = ReplicatedStorage:GetAttribute("SantaEvent_NextStart") ~= nil
		ReplicatedStorage:SetAttribute("SantaEvent_NextStart", nil)
	end
	if not SantaEventControl.IsActive() then
		return hadSchedule
	end
	ReplicatedStorage:SetAttribute("SantaEvent_Active", false)
	ReplicatedStorage:SetAttribute("SantaEvent_EndsAt", nil)
	stopSignal:Fire(reason or "stop")
	print(("[SantaEvent] หยุดอีเวนต์ (%s)"):format(reason or "stop"))
	return true
end

-- เปิดอีเวนต์ทันที; คืนค่า (endsAt, duration)
function SantaEventControl.StartNow(by: string?, duration: number?): (number, number)
	local d = math.clamp(math.floor(duration or SantaEventControl.DEFAULT_DURATION), SantaEventControl.MIN_DURATION,
		SantaEventControl.MAX_DURATION)
	local now = Workspace:GetServerTimeNow()
	local endsAt = now + d
	ReplicatedStorage:SetAttribute("SantaEvent_Active", true)
	ReplicatedStorage:SetAttribute("SantaEvent_StartedAt", now)
	ReplicatedStorage:SetAttribute("SantaEvent_EndsAt", endsAt)
	ReplicatedStorage:SetAttribute("SantaEvent_StartedBy", by or "")
	local nextStart = ReplicatedStorage:GetAttribute("SantaEvent_NextStart")
	if typeof(nextStart) == "number" and nextStart <= endsAt then
		ReplicatedStorage:SetAttribute("SantaEvent_NextStart", nil)
	end
	startSignal:Fire(d, by or "")
	print(("[SantaEvent] เปิดอีเวนต์ทันที %d วินาที (โดย %s)"):format(d, by or "?"))
	task.delay(d, function()
		if ReplicatedStorage:GetAttribute("SantaEvent_EndsAt") == endsAt then
			SantaEventControl.Stop("timeout")
		end
	end)
	return endsAt, d
end

-- ตั้งเวลารอบถัดไป (นาทีจากตอนนี้) ให้ป้ายนับถอยหลัง; เมื่อถึงเวลาจะเปิดอีเวนต์เอง
function SantaEventControl.ScheduleIn(minutes: number, by: string?, duration: number?): number
	local at = Workspace:GetServerTimeNow() + math.max(0, minutes) * 60
	ReplicatedStorage:SetAttribute("SantaEvent_NextStart", at)
	task.delay(math.max(0, at - Workspace:GetServerTimeNow()), function()
		if ReplicatedStorage:GetAttribute("SantaEvent_NextStart") == at then
			ReplicatedStorage:SetAttribute("SantaEvent_NextStart", nil)
			SantaEventControl.StartNow(by, duration)
		end
	end)
	return at
end

return SantaEventControl
