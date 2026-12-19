-- Luau fixtures in memory. No Roblox DataModel, account or network.
local count = 0
local function check(ok, name)
    assert(ok, name)
    count += 1
end

local function setup(rolls)
    local calls = 0
    local s = Rebirth.new({
        ownerId = 7, sickHealth = 25,
        isPhoenix = function(p) return p.phoenix == true end,
        canTarget = function(p) return not p.blocked end,
        random = function()
            calls += 1
            return assert(rolls[calls], "Unexpected RNG draw")
        end,
    })
    local farm = {
        { Id="p", OwnerUserId=7, phoenix=true, GrowthState={ Stage="Adult", IsMature=true } },
        { Id="z", Health=80, IsPoisoned=true, IsSick=true, ExpRestUntil=900 },
        { Id="a", Health=87, ExpRestUntil=800 },
        { Id="b", ExpRestUntil=1000 },
        { Id="c", ExpRestUntil=700 },
    }
    s:step(0, farm)
    return s, farm, function() return calls end
end

local s,p,calls = setup({0.1})
check(#s:step(599.99,p)==0, "early")
check(s:step(600,p)[1].kind=="Cast" and calls()==0, "cast even on miss")
check(#s:step(601.32,p)==0, "before release")
check(s:step(602,p)[1].kind=="Miss" and calls()==1, "no bounce roll on miss")
check(p[2].IsPoisoned and p[3].ExpRestUntil==800, "miss has no effects")
check(#s:step(1199.99,p)==0 and s:step(1200,p)[1].kind=="Cast", "repeat after 600s")

s,p,calls = setup({0.09999,0.05})
s:step(600,p)
local wave=s:step(600+32/24,p)[1]
check(wave.kind=="Wave" and wave.target=="z" and wave.hitAt==600+40/24, "prioritize illness")
check(p[2].Health==80, "no change until impact")
local hits=s:step(600+40/24,p)
check(#hits==1 and hits[1].kind=="Heal" and calls()==2, "5% exclusive edge")
check(not p[2].IsSick and not p[2].IsPoisoned and p[2].Health==100 and p[2].ExpRestUntil==900, "heal only")
check(#s:step(604,p)==0 and p[3].ExpRestUntil==800, "single complete")

s,p=setup({0,0.049999})
p[4].Health=25
s:step(600,p)
local chain=s:step(603,p)
check(#chain==6 and chain[2].target=="b" and chain[4].target=="z", "two heals first")
check(chain[3].from=="b" and chain[5].from=="z" and chain[6].target=="a", "chain origin")
check(chain[6].kind=="ResetRest" and p[3].ExpRestUntil==nil and p[3].Health==87, "clear only rest")
check(p[5].ExpRestUntil==700 and p[4].ExpRestUntil==1000, "3 unique targets max")
check(chain[2].at==600+40/24 and chain[4].at==602 and chain[6].at==600+56/24, "impact timing")

s,p=setup({0,0})
p[2].IsSick,p[2].IsPoisoned=false,false
s:step(600,p)
chain=s:step(603,p)
check(#chain==6 and chain[2].kind=="ResetRest" and chain[6].kind=="ResetRest", "rest only chain")
s,p=setup({0,0})
p[2].InStorage=true
p[3].ExpeditionId="travel"
p[4].IsTutorialLocked=true
p[5].OwnerUserId=21
p[1].IsPoisoned=true
table.insert(p, {Id="d", State="Expedition", IsSick=true})
table.insert(p, {Id="e", blocked=true, IsSick=true})
table.insert(p, {Id="f", ExpRestUntil=601})
s:step(600,p)
check(s:step(602,p)[1].kind=="NoTarget" and p[1].IsPoisoned, "eligibility, expiry and self exclusion")
s,p=setup({0,0})
s:step(600,p)
s:step(601.4,p)
p[2].InStorage=true
hits=s:step(602,p)
check(#hits==1 and hits[1].kind=="Skipped" and p[2].IsPoisoned, "revalidate target")
s,p=setup({0,0})
p[1].GrowthState.IsMature=false
check(#s:step(600,p)==0, "immature")
p[1].GrowthState.IsMature=true
p[1].GrowthState.Stage="Baby"
check(#s:step(1200,p)==0, "not adult")
p[1].GrowthState.Stage="Adult"
check(#s:step(1800,p)==0 and s:step(2400,p)[1].kind=="Cast", "maturity timer")
p[1].InStorage=true
check(#s:step(2402,p)==0, "cancel inactive cast")
s,p=setup({0,0})
p[3],p[4],p[5]=nil,nil,nil
s:step(600,p)
chain=s:step(603,p)
check(#chain==3 and chain[2].kind=="Heal" and chain[3].kind=="NoTarget", "one available")
s,p=setup({0,0})
table.insert(p,{Id="q",phoenix=true,Stage="Adult",GrowthState={IsMature=true}})
s:step(20,p)
check(#s:step(600,p)==1 and #s:step(603,p)==6 and s:step(620,p)[1].source=="q", "independent timers")
local outcomes={ [0]=0,[1]=0,[3]=0 }
for a=0,99 do
    for b=0,99 do
        local test,farm,draws=setup({a/100,b/100})
        assert(test:step(600,farm)[1].kind=="Cast")
        local events=test:step(603,farm)
        local n=0
        for _,event in ipairs(events) do
            if event.kind=="Heal" or event.kind=="ResetRest" then n+=1 end
        end
        assert(draws()==(if a<10 then 2 else 1))
        outcomes[n]+=1
    end
end
check(outcomes[0]==9000 and outcomes[1]==950 and outcomes[3]==50, "probability grid")
print("PASS",count,"checks. 10000 casts on exact 100 x 100 grid. Miss",outcomes[0],"Single",outcomes[1],"Chain",outcomes[3])
return true
