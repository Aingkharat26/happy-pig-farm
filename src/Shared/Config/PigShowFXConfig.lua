--!nonstrict
--[[
	PigShowFXConfig  [Limited FX+SFX 2026-12-09]
	ReplicatedStorage.Shared.Config.PigShowFXConfig
	ตั้งค่า "เสียง + VFX ตอนโชว์" ของหมู Limited แยกตาม BreedId (ใช้โดย Shared.Modules.PigShowFX ฝั่ง client)

	โครงสร้างต่อหมู 1 ตัว:
	  SoundBone  = ชื่อ bone ที่ติดเสียง (ไม่ใส่ = RootPart ของโมเดล) — ใช้ bone ถ้าหมูบินขึ้นฟ้า เสียงจะตามตัว
	  Sounds     = { ชื่อ = {Id, Volume, Speed, Looped, StartAt} }      Id = เลข asset เสียง
	  Emitters   = { ชื่อ = {Preset, Bone/Bones/Attach, Offset, Color, Count, Rate, Size, Brightness, Range} }
	               Preset: Ring / Sparks / Burst / Smoke / Ignite / Dust / GroundRing / Light
	               Bone(s) = ติดที่ bone (หันขึ้นฟ้าเสมอ), Attach = ติดที่ Attachment ชื่อนี้ (ใช้ทิศของ Attachment)
	               Offset = ระยะเลื่อน (stud ที่ขนาด ×1 — คูณขนาดหมูให้อัตโนมัติ)
	  Events     = รายการ {Clip, At | AtAttr+AtOffset, Sound/Emit, Count, Volume, Speed}
	               Clip = ชื่อคลิป (หรือ list) ที่กำลังเล่น, At = วินาทีในคลิป
	               AtAttr = อ่านเวลาจาก attribute ของโมเดล (เช่น SwapToTiger) + AtOffset
	               ยิงครั้งเดียวต่อการเข้าคลิป (ใส่ EveryLoop=true ถ้าต้องการยิงทุกรอบของคลิปวน)
	  Windows    = รายการ {Clip, From, To, Enable}  เปิด emitter/ไฟ ช่วงเวลา From..To ของคลิป (ไม่ใส่ = ทั้งคลิป)
	  Loops      = รายการ {Sound, Clips = {ชื่อคลิป = {Volume, Speed}}, Fade}  เสียงวนที่เปิดตามคลิป แล้วค่อย ๆ เบาลงเมื่อออก

	ปิดเสียงทั้งหมด: Workspace attribute PigShowSounds = false
	ปิด VFX ทั้งหมด: Workspace attribute PigSpecialEffects = false (สวิตช์เดียวกับเอฟเฟกต์หมูเดิม)
]]

local Config = {}

-- ระยะเสียง 3D (stud): ได้ยินเต็มที่ภายใน RollOffMin, เงียบสนิทที่ RollOffMax
Config.RollOffMin = 14
Config.RollOffMax = 120
-- ความดังรวมของเสียงโชว์ทั้งหมด (คูณทุกเสียง)
Config.MasterVolume = 1.0

-- เท็กซ์เจอร์ที่ใช้ร่วม (ชุดเดียวกับ VFX ของ P030 ที่อยู่ใน template)
Config.Textures = {
	Spark = "rbxassetid://135691831476461",
	Ring = "rbxassetid://94277561701079",
	Burst = "rbxassetid://81057301838675",
	Smoke = "rbxasset://textures/particles/smoke_main.dds",
	Fire = "rbxasset://textures/particles/fire_main.dds",
}

Config.Breeds = {
	------------------------------------------------------------------
	-- P023 AeroPig Mk-II (หมู ⇄ เครื่องบินเจ็ต)
	-- ลำดับโชว์: 10_TransformToJet 4s → 11_JetIdle 2s → 12_JetFly 2s → 13_JetBoost 2s → 15_JetLanding 2s → 14_TransformToPig 4s
	------------------------------------------------------------------
	P023 = {
		Sounds = {
			Servo = {Id = 9118981164, Volume = 0.7},                    -- เสียงเซอร์โวกลไกพับเกราะ
			PowerUp = {Id = 9120732643, Volume = 0.45, Speed = 1.25},   -- ไฟฟ้าชาร์จพลัง
			Lock = {Id = 9113469138, Volume = 0.55, Speed = 1.15},      -- เกราะล็อกเข้าที่
			Ignition = {Id = 9119414209, Volume = 0.5, Speed = 1.1},    -- จุดเครื่องยนต์เจ็ต
			JetLoop = {Id = 82496091617037, Volume = 0.42, Looped = true}, -- เสียงเครื่องเจ็ตวน
			Boost = {Id = 9114376837, Volume = 0.5},                    -- วูบเร่งความเร็ว
			Land = {Id = 9113469138, Volume = 0.8, Speed = 0.85},       -- ลงจอดกระแทกพื้น
			ServoBack = {Id = 9118377325, Volume = 0.7},                -- เซอร์โวตอนแปลงกลับเป็นหมู
		},
		Emitters = {
			ChargeRing = {Preset = "Ring", Bone = "BodyCore", Color = Color3.fromRGB(90, 220, 255)},       -- วงแหวนพลังงานตอนชาร์จ
			PanelSparks = {Preset = "Sparks", Bones = {"ArmorPanel_L", "ArmorPanel_R"}, Rate = 26},          -- ประกายไฟกลไก
			CoreGlow = {Preset = "Light", Bone = "BodyCore", Color = Color3.fromRGB(110, 225, 255), Brightness = 3.5, Range = 12}, -- แผงเรืองแสง
			TransformBurst = {Preset = "Burst", Bone = "BodyCore", Color = Color3.fromRGB(150, 235, 255)},  -- แสงวาบตอนแปลงเสร็จ
			BurstSparks = {Preset = "Sparks", Bone = "BodyCore", Rate = 0},                                  -- ประกายกระจายตอนวาบ (Emit อย่างเดียว)
			IgnitePuff = {Preset = "Ignite", Attach = {"AeroJetNozzle_L", "AeroJetNozzle_R"}},               -- ไฟจุดเครื่อง
			SmokeTrail = {Preset = "Smoke", Attach = {"AeroJetNozzle_L", "AeroJetNozzle_R"}, Rate = 16},    -- ควันท้ายเจ็ต
			LandDust = {Preset = "Dust", Bone = "Root", Offset = Vector3.new(0, -0.9, 0)},                  -- ฝุ่นตอนลงจอด
			LandRing = {Preset = "GroundRing", Bone = "Root", Offset = Vector3.new(0, -0.85, 0)},           -- คลื่นกระแทกพื้น
		},
		Events = {
			-- แปลงร่างเป็นเจ็ต
			{Clip = "10_TransformToJet", At = 0.0, Sound = "PowerUp"},
			{Clip = "10_TransformToJet", At = 0.15, Sound = "Servo"},
			{Clip = "10_TransformToJet", At = 0.0, Emit = "ChargeRing", Count = 1},
			{Clip = "10_TransformToJet", At = 0.45, Emit = "ChargeRing", Count = 1},
			{Clip = "10_TransformToJet", At = 0.9, Emit = "ChargeRing", Count = 1},
			{Clip = "10_TransformToJet", At = 1.35, Emit = "ChargeRing", Count = 1},
			{Clip = "10_TransformToJet", At = 2.2, Sound = "Servo", Speed = 1.15, Volume = 0.55},
			{Clip = "10_TransformToJet", At = 3.5, Sound = "Lock"},
			{Clip = "10_TransformToJet", At = 3.55, Emit = "TransformBurst", Count = 2},
			{Clip = "10_TransformToJet", At = 3.55, Emit = "BurstSparks", Count = 40},
			-- จุดเครื่อง + บิน
			{Clip = "12_JetFly", At = 0.0, Sound = "Ignition"},
			{Clip = "12_JetFly", At = 0.05, Emit = "IgnitePuff", Count = 14},
			{Clip = "13_JetBoost", At = 0.0, Sound = "Boost"},
			{Clip = "13_JetBoost", At = 0.05, Emit = "IgnitePuff", Count = 10},
			-- ลงจอด
			{Clip = "15_JetLanding", At = 1.3, Sound = "Land"},
			{Clip = "15_JetLanding", At = 1.3, Emit = "LandDust", Count = 30},
			{Clip = "15_JetLanding", At = 1.3, Emit = "LandRing", Count = 1},
			-- แปลงกลับเป็นหมู
			{Clip = "14_TransformToPig", At = 0.0, Sound = "ServoBack"},
			{Clip = "14_TransformToPig", At = 0.1, Emit = "ChargeRing", Count = 1},
			{Clip = "14_TransformToPig", At = 2.0, Sound = "Servo", Speed = 0.9, Volume = 0.5},
			{Clip = "14_TransformToPig", At = 3.45, Sound = "Lock", Volume = 0.45},
			{Clip = "14_TransformToPig", At = 3.5, Emit = "TransformBurst", Count = 1},
			{Clip = "14_TransformToPig", At = 3.5, Emit = "BurstSparks", Count = 24},
		},
		Windows = {
			{Clip = "10_TransformToJet", From = 0.5, To = 3.3, Enable = "PanelSparks"},
			{Clip = "10_TransformToJet", From = 0.0, To = 3.8, Enable = "CoreGlow"},
			{Clip = {"12_JetFly", "13_JetBoost"}, Enable = "SmokeTrail"},
			{Clip = "14_TransformToPig", From = 0.3, To = 3.0, Enable = "PanelSparks"},
			{Clip = "14_TransformToPig", From = 0.0, To = 3.6, Enable = "CoreGlow"},
		},
		Loops = {
			{Sound = "JetLoop", Fade = 2.5, Clips = {
				["11_JetIdle"] = {Volume = 0.5, Speed = 0.85},
				["12_JetFly"] = {Volume = 1.0, Speed = 1.0},
				["13_JetBoost"] = {Volume = 1.35, Speed = 1.18},
				["15_JetLanding"] = {Volume = 0.55, Speed = 0.9},
			}},
		},
	},

	------------------------------------------------------------------
	-- P025 Christmas Magic Sleigh Pig (หมู ⇄ เลื่อนซานต้า) — VFX มีใน template แล้ว เพิ่มเสียง
	-- SleighShow: Transform_ToSleigh 1.2s → Sleigh_Fly (วน, บินบนฟ้า) → Transform_ToPig 0.6s
	------------------------------------------------------------------
	P025 = {
		SoundBone = "Root", -- เลื่อนบินขึ้นฟ้าด้วย Root bone ให้เสียงตามตัว
		Sounds = {
			MagicIn = {Id = 9119447936, Volume = 0.65},                 -- กระดิ่งวิเศษตอนแปลงเป็นเลื่อน
			Whoosh = {Id = 9113840530, Volume = 0.55},                  -- ลมวูบตอนแปลง
			TakeOff = {Id = 9113840624, Volume = 0.5},                  -- ลมพัดตอนออกบิน
			Bells = {Id = 9114826038, Volume = 0.42, Looped = true},     -- กระดิ่งเลื่อนวนระหว่างบิน
			MagicOut = {Id = 9119448154, Volume = 0.6},                 -- กระดิ่งวิเศษตอนแปลงกลับ
			Land = {Id = 9113469138, Volume = 0.35, Speed = 1.2},       -- แตะพื้น
		},
		Emitters = {},
		Events = {
			{Clip = "Transform_ToSleigh", At = 0.0, Sound = "MagicIn"},
			{Clip = "Transform_ToSleigh", At = 0.4, Sound = "Whoosh"},
			{Clip = "Sleigh_Fly", At = 0.0, Sound = "TakeOff"},
			{Clip = "Transform_ToPig", At = 0.0, Sound = "MagicOut"},
			{Clip = "Transform_ToPig", At = 0.0, Sound = "Land"},
		},
		Windows = {},
		Loops = {
			{Sound = "Bells", Fade = 1.5, Clips = {
				["Sleigh_Fly"] = {Volume = 1.0, Speed = 1.0},
			}},
		},
	},

	------------------------------------------------------------------
	-- P030 Mecha White Tiger V2 (หมู ⇄ เสือขาวกลไก) — VFX มีใน template แล้ว เพิ่มเสียงคำราม + แปลงร่าง
	-- TigerShow: Transform_Pig_To_Tiger 5s → Tiger_Roar 2s → Tiger_Run 2s → Tiger_Jump 1.2s → Tiger_Idle → Transform_Tiger_To_Pig 5s
	------------------------------------------------------------------
	P030 = {
		Sounds = {
			PowerUp = {Id = 9120732643, Volume = 0.5},                  -- โล่พลังงาน/ชาร์จ
			Servo = {Id = 9118981164, Volume = 0.7, Speed = 0.9},       -- กลไกขยับ
			Swap = {Id = 9118201688, Volume = 0.75},                    -- ชิ้นส่วนเหล็กเปลี่ยนร่าง (จังหวะแสงวาบ)
			Lock = {Id = 9113469138, Volume = 0.6},                     -- เกราะล็อก
			Roar = {Id = 9120048710, Volume = 1.0},                     -- เสียงคำรามเสือ
			Rumble = {Id = 9126100173, Volume = 0.45, Speed = 0.85},    -- เสียงครางต่ำใต้คำราม
			Land = {Id = 9113469138, Volume = 0.55, Speed = 0.8},       -- กระโดดลงพื้น
			ServoBack = {Id = 9118377325, Volume = 0.65},               -- กลไกตอนแปลงกลับ
		},
		Emitters = {},
		Events = {
			-- หมู → เสือ (sigil t0, แสงวาบ ~SwapToTiger, ล็อก 4.45)
			{Clip = "Transform_Pig_To_Tiger", At = 0.0, Sound = "PowerUp"},
			{Clip = "Transform_Pig_To_Tiger", At = 0.3, Sound = "Servo"},
			{Clip = "Transform_Pig_To_Tiger", AtAttr = "SwapToTiger", AtOffset = -0.05, Default = 2.133, Sound = "Swap"},
			{Clip = "Transform_Pig_To_Tiger", At = 3.0, Sound = "Servo", Speed = 1.1, Volume = 0.5},
			{Clip = "Transform_Pig_To_Tiger", At = 4.45, Sound = "Lock"},
			-- คำราม (วงแหวนคำรามเริ่ม 0.55)
			{Clip = "Tiger_Roar", At = 0.45, Sound = "Roar"},
			{Clip = "Tiger_Roar", At = 0.5, Sound = "Rumble"},
			-- กระโดด
			{Clip = "Tiger_Jump", At = 0.95, Sound = "Land"},
			-- เสือ → หมู
			{Clip = "Transform_Tiger_To_Pig", At = 0.0, Sound = "PowerUp", Speed = 0.9},
			{Clip = "Transform_Tiger_To_Pig", At = 0.2, Sound = "ServoBack"},
			{Clip = "Transform_Tiger_To_Pig", AtAttr = "SwapToPig", AtOffset = -0.05, Default = 2.867, Sound = "Swap"},
			{Clip = "Transform_Tiger_To_Pig", At = 4.4, Sound = "Lock", Volume = 0.45},
		},
		Windows = {},
		Loops = {},
	},
}

return Config
