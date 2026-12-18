local Replicated=game:GetService("ReplicatedStorage")
local Players=game:GetService("Players")
local Studio=game:GetService("RunService"):IsStudio()
local Economy=require(script.Parent.Parent.Services.EconomyService)
local Shared=Replicated.Shared
local Config=require(Shared.Config.PigCareConfig)
local FarmConfig=require(Shared.Config.FarmConfig)
local Registry=require(script.Parent.Parent.Services.FarmRegistry)
local Farms=require(script.Parent.Parent.Services.FarmService)
local AI=require(script.Parent.PigAI)
local Progression=require(script.Parent.PigProgression)
-- [Feeding 2026-12-08] ระบบให้อาหารแบบเข้าคิว (ใช้ถุงอาหาร N ถุง = จำนวนหมูในคอก)
local Feeding=require(script.Parent.FeedingManager)
local FoodPieces=require(Shared.Modules.FoodPieces)
local PigStats=require(Shared.Modules.PigStats)
local V=Vector3.new
local compartments={"Food","Water"}
local SLOT_OFFSETS={-2.55,0,2.55}
local CARE_RETRY_DELAY=1.0
local fields={Hunger="Fullness",Thirst="Hydration",Cleanliness="Cleanliness",Happiness="Happiness",Health="Health"}
local stations,tickets,retry,petted,lastRefill={},{},{},{},{}
local feedback,pourFx,openUiEvent
local activePigsRef=nil
local nextDecay=0
local Care={}
-- [FarmLevel 2026-12-15] EXP เลเวลฟาร์ม (หมูดื่มน้ำ / ลูบหมู)
local function farmExp(player,amount,source,pigId)
    if not player then return end
    local ok,FL=pcall(require,script.Parent.Parent.Services.FarmLevelService)
    if ok and FL then FL.AddExp(player,amount,source,pigId) end
end

local function normalized(value)
    return if type(value)=="number" and value==value then math.clamp(value,0,100) else 100
end

local function publish(pig)
    local data,model=pig.Data,pig.Brain.Model
    for key,attribute in fields do
        local display=math.round(data[key])
        if model:GetAttribute(attribute)~=display then model:SetAttribute(attribute,display) end
    end
    local canFeed = data.Hunger < 50
    if model:GetAttribute("CanFeedIndividually") ~= canFeed then model:SetAttribute("CanFeedIndividually", canFeed) end
    data.IsDirty=data.Cleanliness<=Config.Threshold.Cleanliness
    model:SetAttribute("IsDirty",data.IsDirty)
    data.State=PigStats.ComputeState(data)
    if model:GetAttribute("State")~=data.State then model:SetAttribute("State",data.State) end
    local need,lowest=nil,math.huge
    for key,threshold in Config.Threshold do
        if data[key]<=threshold and data[key]<lowest then need,lowest=fields[key],data[key] end
    end
    if model:GetAttribute("CareNeed")~=need then model:SetAttribute("CareNeed",need) end
end

function Care.Initialize(pig)
    for key in fields do pig.Data[key]=normalized(pig.Data[key]) end
    publish(pig)
end

local function showAmount(station,kind,amount)
    local part=station[kind].Part
    local max=Config[kind].Capacity
    station.Model:SetAttribute(kind.."Amount",amount)
    station.Model:SetAttribute(kind.."Capacity",max)
    local ratio=amount/max
    station.Model:SetAttribute(kind.."Level",if ratio==0 then "Empty" elseif ratio<=.25 then "Low" elseif ratio<.8 then "Medium" else "Full")
    local resource=station[kind]
    part.Transparency=if amount==0 then 1 else resource.Transparency
    local thickness=.07
    local fillY=resource.FloorY+.04+ratio*.25
    part.Size=V(resource.Size.X,thickness,resource.Size.Z)
    part.CFrame=resource.Frame+V(0,fillY-resource.Frame.Position.Y,0)
    for _,pellet in resource.Pellets do
        pellet.Part.Transparency=if amount==0 then 1 else pellet.Transparency
        pellet.Part.Position=pellet.Position+V(0,fillY+.075-resource.Frame.Position.Y-.18,0)
    end
end

local function amount(station,kind)
    return station.Model:GetAttribute(kind.."Amount")
end

local function detach(pig,now)
    local ticket=tickets[pig]
    if not ticket then return end
    tickets[pig]=nil
    if ticket.SlotIndex and ticket.Lane.Slots and ticket.Lane.Slots[ticket.SlotIndex]==ticket then
        ticket.Lane.Slots[ticket.SlotIndex]=nil
    end
    if ticket.Lane.Active==ticket then ticket.Lane.Active=nil end
    AI.CancelCare(pig.Brain,now)
    if pig.Brain.Model.Parent then pig.Brain.Model:SetAttribute("CareState",nil) end
end

function Care.Remove(pig,now)
    Feeding.RemovePig(pig) -- หมูถูกขาย/เก็บ ระหว่างเข้าคิว
    detach(pig,now)
    retry[pig],petted[pig]=nil,nil
end

local function applyFeedTierVisual(station, tierId)
    -- รองรับทั้งอาหาร 10 ชนิดใหม่ (Config.FoodMenu) และ tier เดิม
    local tier = (Config.FoodMenu and Config.FoodMenu[tierId]) or Config.FeedTiers[tierId] or Config.FeedTiers.Standard
    station.Model:SetAttribute("FeedTier", tier.Id)
    station.Model:SetAttribute("FeedTierWeightBonus", tier.WeightBonus or tier.WeightGainKg)
    local foodPart = station.Food and station.Food.Part
    if foodPart then
        foodPart.Color = tier.Color
        foodPart.Material = if tier.Glow then Enum.Material.Neon else Enum.Material.Sand
    end
    if station.Food and station.Food.Pellets then
        for i, pellet in ipairs(station.Food.Pellets) do
            pellet.Part.Color = if i % 3 == 0 then tier.Color else tier.PelletColor
            pellet.Part.Material = if tier.Glow then Enum.Material.Neon else Enum.Material.SmoothPlastic
        end
    end
end

-- [Feeding 2026-12-08] กองอาหารในรางแยกตามชนิด (Config.FoodVisual) — ค่อย ๆ หายตาม FoodRemaining / หายหมดเมื่อ 0
local function updateFoodPile(station, foodId, remaining, total)
    local pile = station.Model:FindFirstChild("FoodPile")
    local vis = foodId and Config.FoodVisual and Config.FoodVisual[foodId]
    if remaining <= 0 or total <= 0 or not vis then
        if pile then pile:Destroy() end
        return
    end
    if pile and pile:GetAttribute("FoodId") ~= foodId then pile:Destroy(); pile = nil end
    local lane = station.Food
    if not pile then
        pile = Instance.new("Model")
        pile.Name = "FoodPile"
        pile:SetAttribute("FoodId", foodId)
        local rng = Random.new(#foodId * 131 + 7)
        local count = vis.TroughCount or 8
        local size = (vis.TroughSize or vis.PieceSize or .5) * (Config.FoodVisualScale and Config.FoodVisualScale.Trough or 1)
        local frame = lane.Frame
        for i = 1, count do
            local piece = FoodPieces.Build(vis.PieceShape, size * rng:NextNumber(.9, 1.1), vis, rng)
            local p = frame:PointToWorldSpace(V(rng:NextNumber(-lane.Size.X * .42, lane.Size.X * .42), 0, rng:NextNumber(-lane.Size.Z * .3, lane.Size.Z * .3)))
            local y = lane.FloorY + .22 + size * .22 + (if i > count * .6 then size * .25 else 0)
            piece:PivotTo(CFrame.new(p.X, y, p.Z) * CFrame.Angles(0, rng:NextNumber(0, math.pi * 2), rng:NextNumber(-.35, .35)))
            piece:SetAttribute("Order", i)
            piece.Parent = pile
        end
        if vis.Sparkle then
            local anchor = Instance.new("Attachment")
            anchor.Name = "PileFX"
            anchor.Parent = lane.Part
            local fx = Instance.new("ParticleEmitter")
            fx.Name = "FoodPileSparkle"
            fx.Texture = "rbxasset://textures/particles/sparkles_main.dds"
            fx.Color = ColorSequence.new(vis.PieceColor2 or vis.PieceColor)
            fx.Rate = if vis.Glow then 10 else 5
            fx.Speed = NumberRange.new(.4, 1.2)
            fx.Lifetime = NumberRange.new(.6, 1.1)
            fx.Size = NumberSequence.new(.28, 0)
            fx.LightEmission = .8
            fx.SpreadAngle = Vector2.new(60, 60)
            fx.Parent = anchor
            local holder = Instance.new("ObjectValue")
            holder.Name = "FXRef"
            holder.Value = anchor
            holder.Parent = pile
            pile.Destroying:Connect(function() anchor:Destroy() end)
            if vis.Glow then
                local light = Instance.new("PointLight")
                light.Color = vis.PieceColor
                light.Brightness = 1.6
                light.Range = 9
                light.Parent = anchor
            end
        end
        pile.Parent = station.Model
    end
    -- แสดงชิ้นอาหารตามสัดส่วนที่เหลือ (ชิ้นบนสุดหายก่อน)
    local count = 0
    for _, piece in pile:GetChildren() do if piece:IsA("Model") then count += 1 end end
    local shown = math.max(1, math.ceil(count * remaining / total))
    for _, piece in pile:GetChildren() do
        if piece:IsA("Model") then FoodPieces.SetVisible(piece, (piece:GetAttribute("Order") or 1) <= shown) end
    end
end

local function summonPigsToTrough(farmId, kind)
    if not activePigsRef then return end
    local station = stations[farmId]
    if not station then return end
    local lane = station[kind]
    if not lane then return end
    local now = os.clock()
    for _, pig in activePigsRef do
        if pig.FarmId == farmId and pig.Data and pig.Brain and pig.Brain.Model and pig.Brain.Model.Parent then
            if pig.Brain.ShowerReserved then continue end
            if Feeding.IsQueued(pig) then continue end -- กำลังเข้าคิวกินอาหาร
            -- Wake up resting pigs & invite them excitedly to the trough!
            if not tickets[pig] then
                local stat = Config[kind].Stat
                if (pig.Data[stat] or 100) < 98 then
                    AI.WakeForCare(pig.Brain, now)
                    retry[pig] = nil
                    local entry = { Pig = pig, Lane = lane, Kind = kind }
                    tickets[pig] = entry
                    table.insert(lane.Queue, entry)
                    pig.Brain.Model:SetAttribute("CareState", "Waiting" .. kind)
                end
            end
        end
    end
end

local function grantPourBonusToFarmPigs(farmId, tier)
    if not activePigsRef or not tier then return end
    -- [FoodHappiness 2026-12-14] nil-safe เมื่อ tier เป็นอาหาร FoodMenu (ไม่มี WeightBonus/GrowthBoost) — ฟังก์ชันนี้ไม่ถูกเรียกแล้ว (ความสุขจากอาหารอยู่ที่ FeedingManager.serve)
    local instantBonus = math.round(((tier.WeightBonus or 0) * 0.35) * 10) / 10
    for _, pig in activePigsRef do
        if pig.FarmId == farmId and pig.Data and pig.Brain and pig.Brain.Model and pig.Brain.Model.Parent then
            pig.Data.Happiness = normalized((pig.Data.Happiness or 80) + math.ceil((tier.Happiness or 0) * 0.5))
            -- Slightly nudge appetite if full so the player sees pigs joyfully trot over to munch the fresh meal!
            if (pig.Data.Hunger or 100) >= 95 then
                pig.Data.Hunger = 88
            end
            if instantBonus > 0 then
                Progression.AddFeedWeightBonus(pig.Data, pig.Brain.Model, instantBonus, math.floor((tier.GrowthBoost or 0) * 0.35))
            end
            publish(pig)
        end
    end
    summonPigsToTrough(farmId, "Food")
end

local function refill(player,id,kind,feedTierId)
    if type(id)~="number" or id%1~=0 or (kind~="Food" and kind~="Water" and kind~="Both") then return false,"Invalid" end
    local station=stations[id]
    if not station or not Farms.CanEdit(player,id) then return false,"OwnerOnly" end
    local root=player.Character and player.Character.PrimaryPart
    local humanoid=player.Character and player.Character:FindFirstChildOfClass("Humanoid")
    local anchorPart = station.Base or station.Food.Part
    if not root or not humanoid or humanoid.Health<=0 or (root.Position-anchorPart.Position).Magnitude>Config.InteractionDistance+8 then return false,"TooFar" end
    local now=os.clock()
    if now-(lastRefill[player] or -math.huge)<.35 then return false,"Wait" end
    lastRefill[player]=now

    local wantFood = (kind == "Food" or kind == "Both")
    local wantWater = (kind == "Water" or kind == "Both")

    -- [Feeding 2026-12-08] อาหาร: ส่งต่อให้ FeedingManager (หักถุง N ถุง, ล็อกราง, หมูเข้าคิวกินทีละตัว)
    -- (ระบบเดิมที่จ่ายเหรียญ/ConsumeFeed I001 + โบนัสเทอาหาร grantPourBonusToFarmPigs ไม่ถูกเรียกจากทางนี้แล้ว)
    local foodId = tostring(feedTierId or "RiceBran")
    local food = if wantFood then Feeding.ResolveFood(foodId) else nil
    local foodOk, foodReason = false, nil
    if wantFood then
        foodOk, foodReason = Feeding.FeedTrough(player, station.Model, foodId)
    end

    -- น้ำ: ทำงานเหมือนเดิม
    local didWater = false
    if wantWater then
        local oldWater = amount(station, "Water")
        local waterNeed = math.min(Config.Water.Capacity - oldWater, Config.Water.Refill)
        if waterNeed > 0 then
            showAmount(station, "Water", math.min(Config.Water.Capacity, oldWater + waterNeed))
            summonPigsToTrough(id, "Water")
            didWater = true
        end
    end

    local didFood = foodOk == true
    if (didFood or didWater) and pourFx then
        local fxKind = if didFood and didWater then "Both" elseif didFood then "Food" else "Water"
        pourFx:FireAllClients(id, fxKind, if food then food.Id else nil)
    end
    if not wantFood then
        return didWater, if didWater then "WaterRefilled" else "WaterFull"
    end
    if not wantWater then
        return didFood, foodReason
    end
    if didFood and didWater then return true, "BothRefilled:" .. food.Id end
    if didFood then return true, foodReason end
    if didWater then return true, "WaterOnly|" .. tostring(foodReason) end
    return false, foodReason
end

function Care.Start()
    local remote=Instance.new("RemoteFunction")
    remote.Name="PigCareStation"
    remote.OnServerInvoke=refill
    remote.Parent=Replicated.Remotes
    feedback=Instance.new("RemoteEvent")
    feedback.Name="PigCareFeedback"
    feedback.Parent=Replicated.Remotes
    pourFx=Instance.new("RemoteEvent")
    pourFx.Name="PigTroughPourFX"
    pourFx.Parent=Replicated.Remotes
    openUiEvent=Instance.new("RemoteEvent")
    openUiEvent.Name="PigTroughOpenUI"
    openUiEvent.Parent=Replicated.Remotes
    Players.PlayerRemoving:Connect(function(player) lastRefill[player]=nil end)
    -- [Feeding 2026-12-08] ผูก FeedingManager เข้ากับรางของ PigCareService
    Feeding.Bind({
        GetStation=function(farmId) return stations[farmId] end,
        FarmIdOf=function(troughModel)
            for fid,st in stations do
                if st.Model==troughModel or st.Base==troughModel then return fid end
            end
            return nil
        end,
        ShowFood=function(farmId,remaining,total,foodId)
            local st=stations[farmId]
            if not st then return end
            if remaining>0 and foodId then applyFeedTierVisual(st,foodId) end
            local amt=if remaining>0 and total>0 then math.max(Config.Food.Units,math.ceil(remaining/total*Config.Food.Capacity)) else 0
            showAmount(st,"Food",math.min(Config.Food.Capacity,amt))
            updateFoodPile(st,foodId,remaining,total)
        end,
        Publish=publish,
        Notify=function(player,ok,reason,farmId)
            if feedback then feedback:FireClient(player,ok,reason,farmId) end
        end,
    })
    for id=1,FarmConfig.MaxFarms do
        local farm=assert(Registry.Get(id)).FarmModel
        local model=assert(farm.FarmObstacles:FindFirstChild("FoodAndWaterStation"))
        local base=assert(model:FindFirstChild("CradledBase",true))
        local station={Model=model,Farm=farm,Base=base}
        local floorY=base.Position.Y+base.Size.Y*.5
        stations[id]=station
        for _,kind in compartments do
            local part=assert(model:FindFirstChild(Config[kind].Part,true))
            local lane={Part=part,Size=part.Size,Frame=part.CFrame,Transparency=part.Transparency,FloorY=floorY,Pellets={},Queue={},Slots={}}
            station[kind]=lane
            -- [Feeding] รางอาหารเริ่มว่าง (อาหารจะขึ้นเมื่อผู้เล่นเทถุงอาหาร) / น้ำเต็มเหมือนเดิม
            showAmount(station,kind,if kind=="Food" then 0 else Config[kind].Capacity)
        end
        -- Unified prompt on the left stone trough: opens the Glossy Feed-Type & Water Selector UI!
        local bothMarker = base:FindFirstChild("RefillBothPoint")
        if not bothMarker then
            local a = Instance.new("Attachment")
            a.Name = "RefillBothPoint"
            a.Position = V(0, 2.0, 0)
            a.Parent = base
            bothMarker = a
        end
        local openPrompt = Instance.new("ProximityPrompt")
        openPrompt.Name = "OpenTroughUI"
        openPrompt:SetAttribute("FarmId", id)
        openPrompt.ActionText = "ให้อาหาร / เติมน้ำ"
        openPrompt.ObjectText = "รางอาหารและน้ำ"
        openPrompt.MaxActivationDistance = Config.InteractionDistance + 4
        openPrompt.RequiresLineOfSight = false
        openPrompt.KeyboardKeyCode = Enum.KeyCode.E
        openPrompt.GamepadKeyCode = Enum.KeyCode.ButtonX
        openPrompt.ClickablePrompt = true
        openPrompt.Parent = bothMarker
        openPrompt.Triggered:Connect(function(player)
            if Farms.CanEdit(player, id) then
                openUiEvent:FireClient(player, id, Feeding.GetRequiredFoodCount(player))
            else
                feedback:FireClient(player, false, "OwnerOnly", id)
            end
        end)
        for _,part in model:GetDescendants() do
            if part:IsA("BasePart") and part.Name=="FeedPellets" then
                table.insert(station.Food.Pellets,{Part=part,Position=part.Position,Transparency=part.Transparency})
            end
        end
        applyFeedTierVisual(station, "Standard")
        Feeding.EnsureSpots(station) -- สร้าง EatingSpot/QueueSpot ถ้ายังไม่มี
    end
end

function Care.ReleaseFarm(player)
    Feeding.CancelForPlayer(player) -- ผู้เล่นออก: ยกเลิกรอบให้อาหาร ปลดล็อกราง
    for _,station in stations do
        if station.Farm:GetAttribute("OwnerUserId")==player.UserId then
            station.Model:SetAttribute("StudioCareAccelerated",nil)
            for _,kind in compartments do showAmount(station,kind,if kind=="Food" then 0 else Config[kind].Capacity) end
            return
        end
    end
end

local function slotPosition(part,side,gap,slotIndex)
    local lateral=part.CFrame.RightVector*(SLOT_OFFSETS[slotIndex] or 0)
    return part.Position+lateral+side*(part.Size.Z/2+gap+.22),part.Position+lateral
end

local function freeSlotIndex(lane,brain)
    local part=lane.Part
    local side=part.CFrame.LookVector
    if (brain.Pen.Position-part.Position):Dot(side)<0 then side=-side end
    local pigPos=brain.Root.Position
    local bestSlot,bestDist=nil,math.huge
    for idx=1,#SLOT_OFFSETS do
        if lane.Slots[idx]==nil then
            local pos=slotPosition(part,side,2.0,idx)
            local d=(pos-pigPos).Magnitude
            if d<bestDist then
                bestSlot,bestDist=idx,d
            end
        end
    end
    return bestSlot
end

local function goalFor(pig,lane,slotIndex)
    local brain,part=pig.Brain,lane.Part
    local snout=brain.Model:FindFirstChild("Head",true)
    local scale=brain.Model:GetScale()
    local reach=if snout and snout:IsA("Bone") then math.abs(brain.Root.CFrame:PointToObjectSpace(snout.WorldPosition).Z) else 1.25*scale
    local gap=math.max(1.42*scale,reach+.70*scale)
    local side=part.CFrame.LookVector
    if (brain.Pen.Position-part.Position):Dot(side)<0 then side=-side end
    local goal,face=slotPosition(part,side,gap,slotIndex or 2)
    local localGoal=brain.Pen:PointToObjectSpace(goal)
    local clamped=V(math.clamp(localGoal.X,-brain.Extent.X,brain.Extent.X),localGoal.Y,math.clamp(localGoal.Z,-brain.Extent.Y,brain.Extent.Y))
    return brain.Pen:PointToWorldSpace(clamped),face
end

local function prioritize(pig,station)
    local h,w=pig.Data.Hunger,pig.Data.Thirst
    -- [Feeding 2026-12-08] หมูไม่เดินไปกินรางเองแล้ว อาหารให้ผ่านรอบ FeedingManager เท่านั้น
    local food=false
    local water=w<=Config.Threshold.Thirst and amount(station,"Water")>=Config.Water.Units
    if food and (not water or h<=w) then return "Food" end
    if water then return "Water" end
    return nil
end

function Care.Step(active,now)
    activePigsRef = active
    Feeding.Step(active,now)
    local decay=now>=nextDecay
    if decay then nextDecay=now+Config.DecayInterval end
    for _,pig in active do
        local brain=pig.Brain
        local station=stations[pig.FarmId]
        if not station then continue end
        if decay then
            local elapsed=pig.CareTime and now-pig.CareTime or 0
            pig.CareTime=now
            local multiplier=if Studio and station.Model:GetAttribute("StudioCareAccelerated") then Config.StudioMultiplier else 1
            for key,rate in Config.Decay do
                if key~="Cleanliness" or not pig.Data.IsBathing then
                    pig.Data[key]=normalized(pig.Data[key]-rate*elapsed*multiplier/60)
                end
            end
            publish(pig)
        end
        if Feeding.IsQueued(pig) then
            -- อยู่ในคิวให้อาหาร: ปล่อย ticket น้ำเดิม (ไม่ CancelCare เพราะ FeedingManager คุมการเดินอยู่)
            local t=tickets[pig]
            if t then
                tickets[pig]=nil
                if t.SlotIndex and t.Lane.Slots[t.SlotIndex]==t then t.Lane.Slots[t.SlotIndex]=nil end
                if t.Lane.Active==t then t.Lane.Active=nil end
            end
            continue
        end
        local ticket=tickets[pig]
        if brain.ShowerReserved then detach(pig,now); continue end
        if ticket and ticket.SlotIndex and ticket.Lane.Slots[ticket.SlotIndex]==ticket then
            local rules=Config[ticket.Kind]
            if brain.Action==rules.Action then
                if not ticket.Started then
                    ticket.Started=now
                    brain.Model:SetAttribute("CareState",rules.Action)
                end
                if not ticket.Consumed and brain.ActionUntil-now<=.75 and now-ticket.Started>=.8 then
                    local remaining=amount(station,ticket.Kind)
                    if remaining>=rules.Units then
                        showAmount(station,ticket.Kind,remaining-rules.Units)
                        pig.Data[rules.Stat]=normalized(pig.Data[rules.Stat]+rules.Gain)
                        if ticket.Kind=="Water" then farmExp(pig.Owner,nil,"Water",pig.Data.Id) end -- [FarmLevel 2026-12-15]
                        if ticket.Kind=="Food" then
                            local tierId = tostring(station.Model:GetAttribute("FeedTier") or "Standard")
                            local tier = Config.FeedTiers[tierId] or Config.FeedTiers.Standard
                            -- [FoodHappiness 2026-12-14] nil-safe (ทางเก่า ไม่ถูกใช้แล้วเพราะ prioritize() ไม่คืน "Food")
                            pig.Data.Happiness = normalized((pig.Data.Happiness or 80) + (tier.Happiness or 0))
                            Progression.AddFeedWeightBonus(pig.Data, brain.Model, tier.WeightBonus or 0, tier.GrowthBoost or 0)
                        end
                        publish(pig)
                        ticket.Consumed=true
                    else
                        detach(pig,now)
                    end
                end
            elseif ticket.Consumed then
                detach(pig,now)
                AI.StepAway(brain,station.Base.Position,now)
            elseif not brain.CareRoute or now>=ticket.Deadline then
                detach(pig,now)
                retry[pig]=now+CARE_RETRY_DELAY
            end
        elseif not ticket and now>=(retry[pig] or 0) then
            local kind=prioritize(pig,station)
            if not kind or amount(station,kind)<Config[kind].Units then continue end
            if pig.Data[Config[kind].Stat]<=Config.Critical then AI.WakeForCare(brain,now) end
            local lane=station[kind]
            local entry={Pig=pig,Lane=lane,Kind=kind}
            tickets[pig]=entry
            table.insert(lane.Queue,entry)
            brain.Model:SetAttribute("CareState","Waiting"..kind)
        end
    end

    for _,station in stations do
        for _,kind in compartments do
            local lane=station[kind]
            if #lane.Queue==0 then continue end
            local available=amount(station,kind)>=Config[kind].Units
            for index=#lane.Queue,1,-1 do
                local q=lane.Queue[index]
                if tickets[q.Pig]~=q or not available then
                    table.remove(lane.Queue,index)
                    if tickets[q.Pig]==q then detach(q.Pig,now) end
                end
            end
            while #lane.Queue>0 do
                local pickIdx=nil
                for idx,q in lane.Queue do
                    local b=q.Pig.Brain
                    if b.State=="Sleeping" or b.State=="LyingDown" then
                        AI.WakeForCare(b,now)
                    end
                    if not b.Action and not b.PendingAction and b.State~="Sleeping" and b.State~="LyingDown" and b.State~="WakingUp" then
                        pickIdx=idx
                        break
                    end
                end
                if not pickIdx then break end
                local front=lane.Queue[pickIdx]
                local pig=front.Pig
                local brain=pig.Brain
                local slotIdx=freeSlotIndex(lane,brain)
                if not slotIdx then break end
                table.remove(lane.Queue,pickIdx)
                local goal,face=goalFor(pig,lane,slotIdx)
                if AI.SeekCare(brain,Config[kind].Action,goal,face,now) then
                    front.SlotIndex=slotIdx
                    lane.Slots[slotIdx]=front
                    front.Deadline=now+Config.QueueTimeout
                    brain.Model:SetAttribute("CareState","Seeking"..kind)
                else
                    detach(pig,now)
                    retry[pig]=now+CARE_RETRY_DELAY
                end
            end
        end
    end
end

function Care.GetIndividualFood(player, pig)
    if pig.Data.Hunger >= 50 then return false, "FeedTooFull" end
    if Feeding.IsQueued(pig) or pig.Brain.ShowerReserved then return false, "CareBusy" end
    local counts = {}
    for _, foodId in Config.FoodOrder do
        counts[Config.FoodMenu[foodId].ItemId] = Feeding.GetOwnedFoodCount(player, Config.FoodMenu[foodId])
    end
    return true, counts
end

function Care.FeedOne(player, pig, foodId)
    return Feeding.FeedOne(player, pig, foodId)
end

function Care.Pet(pig,now)
    if pig.Brain.ShowerReserved then return false,"CareBusy" end
    if Feeding.IsQueued(pig) then return false,"CareBusy" end -- [Feeding fix 2026-12-09] ไม่ให้ลูบ/โชว์ระหว่างเข้าคิวกิน
    local petBreedId = pig.Data.BreedId or pig.Brain.Model:GetAttribute("BreedId")
    local isAero = (petBreedId == "LM001" or petBreedId == "LM003")
    local canReward = now-(petted[pig] or -math.huge) >= Config.PetCooldown
    if not isAero and not canReward then return false,"PetCooldown" end
    if not isAero and (pig.Brain.State=="Sleeping" or pig.Brain.State=="LyingDown" or pig.Brain.State=="WakingUp") then
        AI.WakeForCare(pig.Brain,now)
        return false,"Waking"
    end

    detach(pig,now)
    local accepted, queued
    if isAero then
        accepted, queued = AI.RequestAeroPet(pig.Brain,now)
    else
        accepted = AI.RequestAction(pig.Brain,"Happy",nil,now)
    end
    if not accepted then return false,"CareBusy" end
    if canReward then
        petted[pig]=now
        pig.Data.Happiness=normalized(pig.Data.Happiness+Config.PetGain)
        publish(pig)
        farmExp(pig.Owner,nil,"Pet",pig.Data.Id) -- [FarmLevel 2026-12-15]
    end
    pig.Brain.Model:SetAttribute("PetReactionAt",workspace:GetServerTimeNow())
    return true, if petBreedId == "LM003" then (if queued then "TigerShowQueued" else "TigerShowStarted") elseif isAero then (if queued then "AeroJetQueued" else "AeroJetStarted") else "PetSuccess"
end

function Care.Developer(farm,command,value,pig,now)
    if not Studio then return false,"Studio only" end
    local station=stations[farm]
    if not station then return false,"Unknown farm" end
    if command=="Accelerate" then
        local enabled=not station.Model:GetAttribute("StudioCareAccelerated")
        station.Model:SetAttribute("StudioCareAccelerated",enabled)
        return true,if enabled then "Decay accelerated" else "Normal decay"
    end
    for _,kind in compartments do
        if command=="Empty"..kind or command=="Refill"..kind then
            local target=if command=="Empty"..kind then 0 else Config[kind].Capacity
            showAmount(station,kind,target)
            return true,kind.." "..tostring(target)
        end
    end
    if not pig or not pig.Brain.Model:GetAttribute("StudioTestPig") then return false,"Spawn a temporary pig first" end
    if command=="State" then return true,(pig.Brain.Model:GetAttribute("CareState") or pig.Brain.State).." / "..(pig.Brain.Action or "—") end
    if command=="Sleep" then detach(pig,now); return AI.ForceSleep(pig.Brain,now),"Sleep requested" end
    if command=="ResetStats" then
        detach(pig,now)
        for key in fields do pig.Data[key]=100 end
        publish(pig)
        return true,"Stats reset"
    end
    if fields[command] and command~="Health" and type(value)=="number" and value==value and value>=0 and value<=100 then
        pig.Data[command]=value
        publish(pig)
        return true,fields[command].." "..math.round(value)
    end
    return false,"Invalid care command"
end

return Care
