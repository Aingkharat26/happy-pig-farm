local TweenService = game:GetService("TweenService")

local KeyframeTrack = {}
KeyframeTrack.__index = KeyframeTrack

local function sample(a, b, alpha)
    if a.style == Enum.PoseEasingStyle.Constant then
        return if alpha < 1 then a.pose else b.pose
    end
    if a.style ~= Enum.PoseEasingStyle.Linear then
        local style = if a.style.Name == "CubicV2" then Enum.EasingStyle.Cubic else Enum.EasingStyle[a.style.Name]
        alpha = TweenService:GetValue(alpha, style, Enum.EasingDirection[a.direction.Name])
    end
    return a.pose:Lerp(b.pose, alpha)
end

function KeyframeTrack.new(sequence, bones, visual)
    local self = setmetatable({
        Name = sequence.Name, Looped = sequence.Loop, Length = 0,
        IsPlaying = false, TimePosition = 0, speed = 1,
        sequence = sequence, bones = bones, visual = visual,
    }, KeyframeTrack)
    for _, frame in sequence:GetKeyframes() do
        self.Length = math.max(self.Length, frame.Time)
    end
    return self
end

function KeyframeTrack:Play(fade)
    if not self.channels then
        self.channels = {}
        local frames = self.sequence:GetKeyframes()
        table.sort(frames, function(a, b) return a.Time < b.Time end)
        for _, frame in frames do
            for _, pose in frame:GetDescendants() do
                local bone = if pose:IsA("Pose") then self.bones[pose.Name] else nil
                if bone then
                    local keys = self.channels[bone]
                    if not keys then
                        keys = {}
                        self.channels[bone] = keys
                    end
                    table.insert(keys, {
                        time = frame.Time, pose = CFrame.identity:Lerp(pose.CFrame, pose.Weight),
                        style = pose.EasingStyle, direction = pose.EasingDirection,
                    })
                end
            end
        end
    end
    self.from = {}
    self.indices = {}
    for _, bone in self.bones do
        self.from[bone] = bone.Transform
    end
    self.TimePosition, self.fade, self.elapsed = 0, fade, 0
    self.IsPlaying = self.Length > 0
end

function KeyframeTrack:Stop()
    self.IsPlaying = false
end

function KeyframeTrack:AdjustSpeed(speed)
    self.speed = speed
end

function KeyframeTrack:Step(dt)
    if not self.IsPlaying then return end
    self.elapsed += dt
    local position = self.TimePosition + dt * self.speed
    local ended = not self.Looped and position >= self.Length
    self.TimePosition = if self.Looped then position % self.Length else math.min(position, self.Length)
    local time = self.TimePosition
    local blend = if self.fade > 0 then math.min(self.elapsed / self.fade, 1) else 1
    local scale = self.visual:GetScale()
    for _, bone in self.bones do
        local keys = self.channels[bone]
        local target = CFrame.identity
        if keys then
            local index = self.indices[bone] or 1
            if keys[index].time > time then index = 1 end
            while index < #keys and keys[index + 1].time <= time do
                index += 1
            end
            self.indices[bone] = index
            local a, b = keys[index], keys[index + 1]
            target = if b and time > a.time then sample(a, b, (time - a.time) / (b.time - a.time)) else a.pose
            target = CFrame.new(target.Position * scale) * target.Rotation
        end
        bone.Transform = if blend < 1 then self.from[bone]:Lerp(target, blend) else target
    end
    if ended then self.IsPlaying = false end
end

return KeyframeTrack
