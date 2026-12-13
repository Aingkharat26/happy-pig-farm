# NewSystems 2026-12-13 — patches in big scripts that are not exported in full

These scripts in Studio are large and are not kept in full in this repo (or the repo copy is older than Studio),
so only the added blocks are recorded here. Every block is tagged `[NewSystems 2026-12-13]` in Studio
(search with script_grep `NewSystems 2026`). Originals are in `ServerStorage.Backups.NewSystems_2026-12-13`.

## ServerScriptService.Data.PigDataStore

In the load normalisation, after `economy.SantaQuota=...`:

```lua
    -- [NewSystems 2026-12-13] login streak / weekly leaderboard stats / NPC orders (old saves start empty)
    economy.LoginStreak=if type(economy.LoginStreak)=="table" then economy.LoginStreak else {}
    economy.Weekly=if type(economy.Weekly)=="table" and type(economy.Weekly.Week)=="number" then economy.Weekly else {}
    economy.WeeklyRewardWeek=if type(economy.WeeklyRewardWeek)=="number" then economy.WeeklyRewardWeek else nil
    economy.NPCOrders=if type(economy.NPCOrders)=="table" then economy.NPCOrders else {}
```

After `function Store.Economy(player)`:

```lua
-- [NewSystems 2026-12-13] day = 00:00 Thailand time (UTC+7), week starts Monday 00:00 Thailand time.
-- Store.TestTimeOffset shifts the clock in Studio only (for testing day/week changes).
Store.TestTimeOffset = 0
function Store.Now(): number
    return os.time() + (if studio then (tonumber(Store.TestTimeOffset) or 0) else 0)
end
function Store.DayKey(t: number?): number
    return math.floor(((t or Store.Now()) + 25200) / 86400)
end
function Store.WeekKey(t: number?): number
    return math.floor((Store.DayKey(t) + 3) / 7)
end

-- [NewSystems 2026-12-13] weekly counters for the weekly leaderboards (reset every Monday, Thailand time)
function Store.Weekly(player)
    local session=ready(player)
    local economy=session and session.Economy
    if not economy then return nil end
    local wk=Store.WeekKey()
    local w=economy.Weekly
    if type(w)~="table" or w.Week~=wk then
        w={Week=wk,FactoryCoins=0,FactoryPigs=0,Likes=0}
        economy.Weekly=w
    end
    w.FactoryCoins=tonumber(w.FactoryCoins) or 0
    w.FactoryPigs=tonumber(w.FactoryPigs) or 0
    w.Likes=tonumber(w.Likes) or 0
    return w
end
```

`Store.Daily` now uses `local day=Store.DayKey()` (Thailand midnight) instead of the UTC day.

## ServerScriptService.Services.PigService

Added before `PigService.AddPig`:

```lua
-- [NewSystems 2026-12-13] grant an ADULT pig (login Day 7 reward). Goes to the farm if there is room, otherwise to storage.
function PigService.GrantAdultPig(player: Player, breedId: string, method: string): (string?, string?)
    local breed=BreedRegistry.ById[breedId]
    local records=Store.List(player)
    if not breed or not records then return nil,"Unavailable" end
    local data=Store.Create(player.UserId,breed.Species,breed.DisplayName)
    data.AcquisitionMethod=method
    local growth=data.GrowthState
    if growth then
        local d=Progression.Durations(data)
        growth.Stage="Adult"
        growth.IsMature=true
        growth.TargetAdultSeconds=d.AdultSeconds
        growth.EffectiveGrowthSeconds=d.AdultSeconds
        growth.Progress=1
        data.Stage="Adult"
        pcall(Progression.UpdateWeight,data)
        data.State=PigStats.ComputeState(data)
    end
    local farmId=player:GetAttribute("FarmId")
    if type(farmId)=="number" and Breeding.Available(player)>=1 then
        local model=spawn(player,farmId,1,data)
        if model then
            if Store.Insert(player,data) then
                syncCounts(player)
                return data.Id,"Farm"
            end
            PigService.DespawnOwnedPig(player,data.Id)
        end
    end
    data.InStorage=true
    data.StoredAt=os.time()
    if Store.Insert(player,data) then
        syncCounts(player)
        return data.Id,"Storage"
    end
    return nil,"Unavailable"
end
```

## ServerScriptService.Services.FarmService

In the farm-like handler, after `econ.FarmLikes = nextCount`:

```lua
                    -- [NewSystems 2026-12-13] weekly likes for the weekly leaderboard
                    local wk = PigDataStore.Weekly(ownerPlayer)
                    if wk then
                        wk.Likes += 1
                    end
```

## ServerScriptService.Services.FarmUpgradeAndFactoryService

In `settleFactoryJobs`, after `EconomyService.AddCoins(player, job.Payout)` (payout formula NOT changed):

```lua
                -- [NewSystems 2026-12-13] weekly factory coins for the weekly leaderboard (payout formula unchanged)
                local wk = PigDataStore.Weekly(player)
                if wk then
                    wk.FactoryCoins += job.Payout
                    wk.FactoryPigs += 1
                end
```

## StarterPlayer.StarterPlayerScripts.UI.GameHUD (Studio copy, ~7.5k lines)

1. In `openLeaderboard`, right after the monthly season label text (`seaLbl.Text = ...`), before `fitText(seaLbl, 12, 16)`:

```lua
    -- [NewSystems 2026-12-13] weekly boards: reset Monday 00:00 Thailand time, rewards by mail
    if (catSpec :: any).Weekly then
        seaLbl.Text = if isEn
            then ("Weekly (from %s)  •  Resets Monday in %d day(s)  •  #1 20,000 / #2-3 10,000 / #4-10 5,000 / #11-50 1,500"):format(season.Label or "", season.DaysLeft or 1)
            else ("รายสัปดาห์ (เริ่ม %s)  •  รีเซ็ตวันจันทร์ในอีก %d วัน  •  ที่1 20,000 / 2-3 10,000 / 4-10 5,000 / 11-50 1,500"):format(season.Label or "", season.DaysLeft or 1)
    end
```

2. After the 4 category tabs loop (`for idx, spec in ipairs(LeaderboardConfig.Categories) do ... end`), before `-- 3. Leaderboard Entries`:

```lua
    -- [NewSystems 2026-12-13] 2b. Weekly tabs row (Farm Value / Factory Coins / Farm Likes)
    if LeaderboardConfig.WeeklyCategories then
        local wWrap = Instance.new("Frame")
        wWrap.Name = "WeeklyLeaderboardTabs"
        wWrap.Size = UDim2.new(1, 0, 0, 50)
        wWrap.BackgroundColor3 = Color3.fromRGB(226, 236, 214)
        wWrap.BorderSizePixel = 0
        wWrap.Parent = modalBody
        corner(wWrap, 12)
        local wPad = Instance.new("UIPadding")
        wPad.PaddingTop = UDim.new(0, 4); wPad.PaddingBottom = UDim.new(0, 4)
        wPad.PaddingLeft = UDim.new(0, 4); wPad.PaddingRight = UDim.new(0, 4)
        wPad.Parent = wWrap
        local wLay = Instance.new("UIListLayout")
        wLay.FillDirection = Enum.FillDirection.Horizontal
        wLay.SortOrder = Enum.SortOrder.LayoutOrder
        wLay.Padding = UDim.new(0, 6)
        wLay.Parent = wWrap
        for idx, spec in ipairs(LeaderboardConfig.WeeklyCategories) do
            local isSel = (spec.Id == lbCategory)
            local tBtn = makeBtn(wWrap, "Tab_" .. spec.Id, UDim2.new(1 / 3, -4, 1, 0),
                if isSel then Color3.fromRGB(255, 208, 72) else Color3.fromRGB(240, 246, 228), 16)
            tBtn.LayoutOrder = idx
            tBtn.TextColor3 = Color3.fromRGB(68, 34, 16)
            do local ts = tBtn:FindFirstChild("TextOutline") :: UIStroke?; if ts then ts.Color = Color3.new(1, 1, 1); ts.Thickness = 1.4 end end
            attachBtnIcon(tBtn, spec.Icon, 20, 6)
            tBtn.Text = ("   %s %s"):format(if isEn then "Weekly" else "รายสัปดาห์", if isEn then spec.TitleEN else spec.TitleTH)
            fitText(tBtn, 11, 16)
            tBtn.Activated:Connect(function()
                if lbCategory ~= spec.Id then
                    openLeaderboard(spec.Id, false)
                end
            end)
        end
    end
```

3. Next to `navButtons.Leaderboard.Activated:Connect(...)`:

```lua
-- [NewSystems 2026-12-13] plaza weekly board prompt opens the weekly tab
game:GetService("ProximityPromptService").PromptTriggered:Connect(function(prompt: ProximityPrompt)
    if prompt.Name == "WeeklyBoardPrompt" then
        openLeaderboard("WeeklyFarmValue", false)
    end
end)
```

## Workspace (CommunityPlaza)

- `World.FarmWorld.HappyPigValley.CommunityPlaza.WeeklyLeaderboardBoard` at (-17, 3.46, -12), facing the plaza centre.
  SurfaceGui `Board` → `Title`, `Col_WeeklyFarmValue` / `Col_WeeklyFactory` / `Col_WeeklyLikes` (`Header`, `Row1`..`Row10`), `Footer`;
  ProximityPrompt `WeeklyBoardPrompt`. Filled by `LeaderboardService.UpdatePlazaBoard` every 60 s.
- `World.FarmWorld.HappyPigValley.CommunityPlaza.NPCOrderBoard` at (12, 3.46, 3), next to Lily. ProximityPrompt `NPCOrderBoardPrompt`.
