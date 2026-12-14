--!strict
local Workspace=game:GetService("Workspace")
local V=Vector3.new
local function horizontal(a: Vector3,b: Vector3): Vector3
    return V(b.X-a.X,0,b.Z-a.Z)
end
local Route={}
function Route.Clear(a: Vector3,b: Vector3,params: RaycastParams, scale: number?): boolean
    local factor=scale or 1
    local delta=horizontal(a,b)
    return delta.Magnitude<0.01 or Workspace:Spherecast(a+V(0,1.42*factor,0),1.22*factor,delta,params)==nil
end
-- [Unstuck 2026-12-14] เช็กทุกช่วงของเส้นทางด้วยขนาดหมูจริง (เดิมช่วงกลางเช็กแค่ขนาด 1 → หมูโต 1.5–2.8 เดินชนมุมบ้าน/โรงงาน/รางแล้วค้าง)
-- ช่วงสุดท้ายที่เข้าเป้าหมาย (approach studs สุดท้าย) ใช้ approachScale ให้ตรงกับ PigAI.Move (castScale ช่วงท้ายของ care route)
local function edgeClear(a: Vector3,b: Vector3,params: RaycastParams,scale: number?,goal: Vector3,approach: number?,approachScale: number?): boolean
    if b~=goal or not approach or not approachScale then return Route.Clear(a,b,params,scale) end
    local delta=horizontal(a,b)
    local length=delta.Magnitude
    if length<=approach then return Route.Clear(a,b,params,approachScale) end
    local split=b-delta.Unit*approach
    return Route.Clear(a,split,params,scale) and Route.Clear(split,b,params,approachScale)
end
local function search(frame: CFrame,extent: Vector2,from: Vector3,to: Vector3,params: RaycastParams,scale: number?,approach: number?,approachScale: number?): {Vector3}?
    if edgeClear(from,to,params,scale,to,approach,approachScale) then return {to} end
    local nodes={from,to}
    for _, x in {-0.88,-0.42,0,0.42,0.88} do
        for _, z in {-0.88,-0.42,0,0.42,0.88} do
            table.insert(nodes,frame:PointToWorldSpace(V(x*extent.X,0,z*extent.Y)))
        end
    end
    local distance,previous,visited={[1]=0},{},{}
    while true do
        local current,best=nil,math.huge
        for i,d in distance do
            if not visited[i] and d<best then current,best=i,d end
        end
        if not current then return nil end
        if current==2 then
            local result={}
            repeat
                table.insert(result,1,nodes[current])
                current=previous[current]
            until current==1
            return result
        end
        visited[current]=true
        for i,point in nodes do
            if not visited[i] then
                local nextDistance=best+horizontal(nodes[current],point).Magnitude
                if nextDistance<(distance[i] or math.huge) and edgeClear(nodes[current],point,params,scale,to,approach,approachScale) then
                    distance[i],previous[i]=nextDistance,current
                end
            end
        end
    end
end
function Route.Find(frame: CFrame,extent: Vector2,from: Vector3,to: Vector3,params: RaycastParams, scale: number?, approach: number?, approachScale: number?): {Vector3}?
    local route=search(frame,extent,from,to,params,scale,approach,approachScale)
    if route or not scale or scale<=1 then return route end
    -- ไม่มีทางที่กว้างพอสำหรับตัวหมู → ใช้เส้นทางแบบเดิม (ขนาด 1) แล้วให้ระบบกันติดใน PigAI.Move ช่วย
    return search(frame,extent,from,to,params,nil,nil,nil)
end
return Route
