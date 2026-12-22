-- LeonidaSDK Canvas v2
-- Settings v1 io.github.michaelpopi1.gta6-rpc
-- Leonida SDK Community License 1.0 | Copyright (c) 2026 LeonidaSDK rights holders.
-- Keep this notice. Anyone may use and share included SDK code free of charge as part of this mod.
-- No paid mods, commercial use or separate SDK redistribution. Keep .grant files private.
-- The mod author's own rights and mandatory rights under applicable law remain unchanged.
local factories = {
["main.lua"]=function(require)
-- GTA VI Discord Rich Presence — PS5 Beta Plugin (Leonida SDK Symbols v1)
-- Copyright (C) 2026 michaelpopi1 — SPDX-License-Identifier: GPL-3.0-only
--
-- Reads live GTA VI story-mode state via Leonida SDK (Leonida Menu v0.7.1 + Lua4u v13)
-- and atomically saves compact JSON telemetry to private storage ("state") so the
-- PC bridge (gta6_rpc.py --ps5 <PS5_IP>) can read it over etaHEN FTP and update Discord.

local L = require("@leonida/sdk")

local CHANGE_MIN_INTERVAL_MS = 2500
local HEARTBEAT_INTERVAL_MS = 6000
local ERROR_BACKOFF_MS = 5000

local pendingTask = nil
local lastSentAt = -999999
local backoffUntil = 0
local seq = 0
local lastSig = ""
local lastX, lastY, lastZ = 0, 0, 0
local lastSpeedBucket = -1
local loggedWriteError = false

local function isFinite(n)
    return type(n) == "number" and n == n and n ~= math.huge and n ~= -math.huge
end

local function round1(n)
    if not isFinite(n) then return 0 end
    if n >= 0 then
        return math.floor(n * 10 + 0.5) / 10
    end
    return math.ceil(n * 10 - 0.5) / 10
end

local function roundInt(n)
    if not isFinite(n) then return 0 end
    if n >= 0 then
        return math.floor(n + 0.5)
    end
    return math.ceil(n - 0.5)
end

local function fmtNum(n)
    if not isFinite(n) then return "0" end
    local s = string.format("%.1f", n)
    if s == "-0.0" then return "0.0" end
    return s
end

local function buildPayload(nowMs, state)
    return string.format(
        '{"__gta6rpc__":1,"v":"0.1.0","seq":%d,"ms":%d,"online":%s,"x":%s,"y":%s,"z":%s,"in_veh":%s,"seat":%d,"drv":%s,"spd":%s,"stars":%d,"alive":%s,"hp":%d,"mhp":%d,"rag":%s,"hr":%d,"min":%d,"wp":%s}',
        seq,
        roundInt(nowMs),
        state.online and "true" or "false",
        fmtNum(state.x),
        fmtNum(state.y),
        fmtNum(state.z),
        state.in_veh and "true" or "false",
        state.seat,
        state.drv and "true" or "false",
        fmtNum(state.spd),
        state.stars,
        state.alive and "true" or "false",
        state.hp,
        state.mhp,
        state.rag and "true" or "false",
        state.hr,
        state.min,
        state.wp and "true" or "false"
    )
end

local function sampleState()
    local s = {
        online = false,
        x = 0.0,
        y = 0.0,
        z = 0.0,
        in_veh = false,
        seat = -1,
        drv = false,
        spd = 0.0,
        stars = 0,
        alive = true,
        hp = 0,
        mhp = 0,
        rag = false,
        hr = 0,
        min = 0,
        wp = false,
    }

    if not L.SDK.has("player.read") then
        return s
    end

    local ped, pedErr = nil, nil
    if L.SDK.supports("Player.ped") then
        ped, pedErr = L.Player.ped()
        if pedErr or not ped then
            return s
        end
    end

    if L.SDK.supports("Player.position") then
        local pos, posErr = L.Player.position()
        if not posErr and pos and isFinite(pos.x) and isFinite(pos.y) then
            s.x = round1(pos.x)
            s.y = round1(pos.y)
            s.z = round1(pos.z or 0)
            s.online = true
        end
    end

    if not s.online and ped then
        s.online = true
    end

    if L.SDK.supports("Player.vehicle") then
        local veh, vehErr = L.Player.vehicle()
        if not vehErr and veh then
            s.in_veh = true
            s.seat = 0
            if L.SDK.supports("Player.seat") then
                local seat, seatErr = L.Player.seat()
                if not seatErr and type(seat) == "number" then
                    s.seat = roundInt(seat)
                end
            end
            if L.SDK.has("vehicle.read") then
                if L.SDK.supports("Vehicle.speed") then
                    local spd, spdErr = L.Vehicle.speed(veh)
                    if not spdErr and isFinite(spd) and spd >= 0 then
                        s.spd = round1(spd)
                    end
                end
                if L.SDK.supports("Vehicle.driver") then
                    local drv, drvErr = L.Vehicle.driver(veh)
                    if not drvErr then
                        s.drv = (drv ~= nil) or (s.seat == 0)
                    else
                        s.drv = (s.seat == 0)
                    end
                else
                    s.drv = (s.seat == 0)
                end
            else
                s.drv = (s.seat == 0)
            end
        end
    end

    if L.SDK.supports("Player.pursuit") then
        local pursuit, pErr = L.Player.pursuit()
        if not pErr and pursuit and type(pursuit.level) == "number" then
            s.stars = roundInt(L.Math.clamp(pursuit.level, 0, 6))
        end
    end

    if L.SDK.supports("Player.vitals") then
        local vitals, vErr = L.Player.vitals()
        if not vErr and vitals then
            if type(vitals.health) == "number" then s.hp = roundInt(vitals.health) end
            if type(vitals.maxHealth) == "number" then s.mhp = roundInt(vitals.maxHealth) end
            if type(vitals.alive) == "boolean" then
                s.alive = vitals.alive
            elseif s.mhp > 0 then
                s.alive = s.hp > 0
            end
        end
    end

    if ped and L.SDK.has("ped.read") and L.SDK.supports("Ped.isRagdoll") then
        local rag, rErr = L.Ped.isRagdoll(ped)
        if not rErr and type(rag) == "boolean" then
            s.rag = rag
        end
    end

    if L.SDK.has("world.read") then
        if L.SDK.supports("World.clock") then
            local clk, cErr = L.World.clock()
            if not cErr and clk and type(clk.hour) == "number" and type(clk.minute) == "number" then
                s.hr = roundInt(clk.hour) % 24
                s.min = roundInt(clk.minute) % 60
            end
        end
        if L.SDK.supports("World.waypoint") then
            local wp, wErr = L.World.waypoint()
            if not wErr and wp ~= nil then
                s.wp = true
            end
        end
    end

    return s
end

L.Events.onStart(function()
    if L.SDK.supports("Storage.set") and L.SDK.has("storage.write") then
        L.Debug.log("GTA VI Rich Presence (PS5 Beta v0.1.0) ready")
    else
        L.Debug.warn("GTA VI Rich Presence: storage.write grant missing")
    end
end)

L.Events.onTick(function(tick)
    if not L.SDK.supports("Storage.set") or not L.SDK.has("storage.write") then
        return
    end

    local nowMs = (tick and isFinite(tick.time)) and tick.time or 0

    -- Consume any completed write task before submitting another
    if pendingTask ~= nil then
        local st, stErr = L.Task.status(pendingTask)
        if stErr or st ~= "pending" then
            local _, resErr = L.Task.result(pendingTask)
            pendingTask = nil
            if resErr then
                backoffUntil = nowMs + ERROR_BACKOFF_MS
                if not loggedWriteError then
                    loggedWriteError = true
                    L.Debug.warn("GTA VI RPC storage write error: " .. tostring(resErr.code))
                end
            else
                loggedWriteError = false
            end
        else
            return
        end
    end

    if nowMs < backoffUntil then
        return
    end

    local elapsed = nowMs - lastSentAt
    if elapsed < CHANGE_MIN_INTERVAL_MS then
        return
    end

    local s = sampleState()
    local dx = s.x - lastX
    local dy = s.y - lastY
    local dz = s.z - lastZ
    local moved = (dx * dx + dy * dy + dz * dz) >= 144.0 -- >= 12 metres
    local speedBucket = s.in_veh and math.floor(s.spd / 3.0) or -1
    local sig = string.format(
        "%s|%s|%d|%s|%d|%s|%s|%d|%s",
        s.online and "1" or "0",
        s.in_veh and "1" or "0",
        s.seat,
        s.drv and "1" or "0",
        s.stars,
        s.alive and "1" or "0",
        s.rag and "1" or "0",
        s.hr,
        s.wp and "1" or "0"
    )

    local changed = (sig ~= lastSig) or moved or (speedBucket ~= lastSpeedBucket)
    if not changed and elapsed < HEARTBEAT_INTERVAL_MS then
        return
    end

    seq = seq + 1
    local payload = buildPayload(nowMs, s)
    local task, err = L.Storage.set("state", payload)
    if err then
        backoffUntil = nowMs + ERROR_BACKOFF_MS
        if not loggedWriteError then
            loggedWriteError = true
            L.Debug.warn("GTA VI RPC storage submit error: " .. tostring(err.code))
        end
        return
    end

    pendingTask = task
    lastSentAt = nowMs
    lastSig = sig
    lastX, lastY, lastZ = s.x, s.y, s.z
    lastSpeedBucket = speedBucket
end)

L.Events.onStop(function()
    if pendingTask ~= nil then
        L.Task.cancel(pendingTask)
        pendingTask = nil
    end
end)

end,
}
local entry=(function() -- modules.lua
-- One startup-only cache per package generation. No filesystem access.
return function(R,factories)
    local cache,loading={},{}
    local function run(path)
        if cache[path]~=nil then return cache[path] end
        assert(not loading[path],"circular import: "..path)
        local fn=assert(factories[path],"unknown local module: "..path)
        loading[path]=true
        local result=fn(function(name)
            assert(R.phase=="start","imports are restricted to startup")
            if name=="@leonida/sdk" then return R.L end
            assert(type(name)=="string" and name:sub(1,2)=="./","expected a relative module")
            assert(#name<=512,"invalid module path")
            local file=name:sub(3)
            -- Validate components without Lua patterns. Resolve against the importing file.
            local first=true
            for i=1,#file do
                local c=file:byte(i)
                if c==47 then
                    assert(not first and file:byte(i-1)~=46,"invalid module path")
                    first=true
                else
                    assert(c==45 or c==95 or (c==46 and not first) or (c>=48 and c<=57)
                        or (c>=65 and c<=90) or (c>=97 and c<=122),"invalid module path")
                    first=false
                end
            end
            assert(not first and file:byte(-1)~=46,"invalid module path")
            local slash=#path
            while slash>0 and path:byte(slash)~=47 do slash=slash-1 end
            local dest=path:sub(1,slash)..file.."."..R.config.language
            assert(dest:sub(1,8)=="scripts/","modules must be in scripts/")
            return run(dest)
        end)
        loading[path]=nil
        if path~=R.config.manifest.entry then assert(result~=nil,"module must return a value: "..path) end
        cache[path]=result
        return result
    end
    return function() run(R.config.manifest.entry) end
end

end)()
local create=(function() -- core.lua
-- Leonida contract runtime. Portable Lua 5.4 / Luau. Hosts provide isolation and clocks.
-- A restricted host can remove protected calls and catch faults at its VM boundary.
-- Such a host must discard the whole generation on error, including external resources.
local protected = pcall or function(fn,...) return true,fn(...) end
local function hasMeta(v) return getmetatable and getmetatable(v)~=nil end
local function set(values)
    local result = {}
    for _,v in ipairs(values or {}) do result[v] = true end
    return result
end
local function sortedKeys(t)
    local list = {}
    for k in pairs(t) do list[#list+1] = k end
    table.sort(list)
    return list
end
local function finite(v)
    return type(v)=="number" and v==v and math.abs(v)<math.huge
end
local function text(v)
    if type(v)~="string" or utf8.len(v)==nil then return false end
    for i=1,#v do if string.byte(v,i)==0 then return false end end
    return true
end
local function dense(t)
    local i=0
    for k in pairs(t) do
        if type(k)~="number" or k<1 or k%1~=0 then return false end
        i=i+1
    end
    return i==#t
end
local function jsonStringBytes(s)
    local _,slashes = s:gsub('["\\\b\f\n\r\t]',"")
    local _,other = s:gsub('[%z\1-\7\11\14-\31]',"")
    return #s+2+slashes+5*other
end
local function sizeOf(v,depth,seen,handles,limit,stringBytes)
    if type(v)=="boolean" then return v and 4 or 5 end
    if finite(v) then return #tostring(v) end
    if type(v)=="string" then
        if stringBytes then
            if not utf8.len(v) then return nil end
            return stringBytes(v)
        end
        if text(v) then return jsonStringBytes(v) end
        return nil
    end
    if type(v)~="table" or depth<1 or seen[v] or handles[v] or hasMeta(v) then return nil end
    local bytes,list,first=2,dense(v),true
    seen[v]=true
    for k,x in pairs(v) do
        if not list then
            if type(k)~="string" then return nil end
            local keySize=sizeOf(k,0,seen,handles,limit,stringBytes)
            if not keySize then return nil end
            bytes=bytes+keySize+1
        end
        local n=sizeOf(x,depth-1,seen,handles,limit,stringBytes)
        if not n then return nil end
        bytes=bytes+n+(first and 0 or 1)
        if bytes>limit then return bytes end
        first=false
    end
    seen[v]=nil
    return bytes
end

-- Shared by generations created from this factory. Independent Lua states
-- also need a distinct public catalogGeneration supplied by the host.
local catalogInstance=0
return function(config,installers)
    local limits=config.limits.script
    local R={L={},config=config,phase="start",state="ready",time=0,sequence=0,snapshot={},
             events={},commands={},grants={},finite=finite,supported={}}
    config.owners=config.owners or {}
    config.store=config.store or {}
    config.assets=config.assets or {}
    local registry=config.registry
    local allowed=set(config.manifest and config.manifest.permissions or config.grants)
    local weakHandles=config.weakHandles or (setmetatable and setmetatable({},{__mode="k"}))
    local handles=weakHandles or {}
    local handleMeta={__metatable="opaque"}
    local operation="SDK"
    local hooks={}
    local dispatching=false
    local function inGrants(name)
        for _,k in ipairs(registry[name].permissions) do
            if not R.grants[k] then return false end
        end
        return true
    end
    local function grant(list)
        R.grants={}
        for _,k in ipairs(list or {}) do
            if allowed[k] then R.grants[k]=true end
        end
    end
    grant(config.grants)
    function R.handle(kind,data)
        local token=setmetatable and setmetatable({},handleMeta) or {}
        handles[token]={kind=kind,data=data}
        return token
    end
    function R.get(token,kind)
        local h=handles[token]
        if h and not h.revoked and h.kind==kind then return h.data end
    end
    function R.invalidate(token)
        local h=handles[token]
        if h then h.revoked=true h.data=nil end
        if not weakHandles then handles[token]=nil end
    end
    local function copy(v,seen)
        if type(v)~="table" or handles[v] then return v end
        if seen[v] then return seen[v] end
        local result={}
        seen[v]=result
        for k,x in pairs(v) do result[k]=copy(x,seen) end
        return result
    end
    function R.copy(v) return copy(v,{}) end
    function R.error(code,message,name)
        return {code=code,message=message or code,operation=name or operation,
                retryable=code=="BUSY" or code=="NOT_READY"}
    end
    function R.fail(code,message) return nil,R.error(code,message) end
    function R.emit(kind,data)
        local event={kind=kind,sequence=R.sequence,time=R.time,data=R.copy(data or {})}
        if config.emit then config.emit(event) else R.events[#R.events+1]=event end
    end
    function R.hook(name,fn)
        local list=hooks[name] or {}
        hooks[name]=list
        list[#list+1]=fn
    end
    local function fire(name,...)
        for _,fn in ipairs(hooks[name] or {}) do fn(...) end
    end
    -- Each color, position and rectangle is checked on every draw. Resolve
    -- their scalar fields directly while still rejecting unknown keys below.
    local function channel(v)
        return type(v)=="number" and v>=0 and v<=255 and v%1==0
    end
    local function check(t,v)
        if t=="number" then return finite(v) end
        if t:byte(-1)==63 then
            if v==nil then return true end
            return check(t:sub(1,-2),v)
        end
        if t=="string" then return text(v) end
        if t=="integer" then return finite(v) and v%1==0 and v>=-9007199254740991 and v<=9007199254740991 end
        if t=="boolean" then return type(v)=="boolean" end
        if t=="Json" then
            return sizeOf(v,config.limits.storage.maxDepth,{},handles,config.limits.storage.valueBytes,
                          config.stringBytes)~=nil
        end
        if t=="Task<T>" then t="Task" end
        if t:sub(-2)=="[]" then
            if type(v)~="table" or hasMeta(v) or not dense(v) then return false end
            for i=1,#v do
                local valid,reason=check(t:sub(1,-3),v[i])
                if not valid then return false,reason end
            end
            return true
        end
        local info=config.types[t]
        if not info then return false end
        if info.kind=="callback" then return type(v)=="function" end
        if info.kind=="enum" then
            for _,member in ipairs(info.values) do if v==member then return true end end
            return false
        end
        if info.kind=="handle" then
            if R.get(v,t) then return true end
            if t=="Lease" and type(v)=="table" and rawequal then
                -- Owners are shared between instances of the same host. An
                -- unknown table alone is never evidence of another owner.
                for _,token in pairs(config.owners) do
                    if rawequal(token,v) then return false,"NOT_OWNED" end
                end
            end
            return false,"STALE_HANDLE"
        end
        if info.kind~="record" or type(v)~="table" or hasMeta(v) then return false end
        for k in pairs(v) do if not info.fields[k] then return false end end
        if t=="Rect" then
            return finite(v.x) and finite(v.y) and finite(v.width) and finite(v.height)
                and v.width>=0 and v.height>=0
        end
        if t=="Vec2" then return finite(v.x) and finite(v.y) end
        if t=="Color" then return channel(v.r) and channel(v.g) and channel(v.b) and channel(v.a) end
        if t=="BlipStyle" and v.sprite~=nil then
            local id=v.sprite
            if type(id)~="string" or #id~=9 or id:sub(1,5)~="blip."
                or id<"blip.0001" or id>"blip.1609" then return false end
            for i=6,9 do
                local c=id:byte(i)
                if c<48 or c>57 then return false end
            end
        end
        for field,fieldType in pairs(info.fields) do
            local ok,reason=check(fieldType,v[field])
            if not ok then return false,reason end
        end
        return true
    end
    function R.define(name,fn)
        if config.restricted and not registry[name] then return end
        local meta=assert(registry[name],"undeclared operation "..name)
        local dot=1
        while dot<=#name and name:byte(dot)~=46 do dot=dot+1 end
        assert(dot>1 and dot<#name,"invalid operation name")
        local module,key=name:sub(1,dot-1),name:sub(dot+1)
        local api=R.L[module] or {}
        R.L[module]=api
        assert(not api[key],"duplicate operation "..name)
        local phases=set(meta.phases)
        R.supported[name]=true
        -- Reuse the validator across callbacks. Allocate it once per operation.
        local function apply(...)
            if not dispatching or not phases[R.phase] then return R.fail("WRONG_PHASE") end
            if not inGrants(name) then return R.fail("DENIED") end
            -- Lua expands the final expression into all its returns, including the optional nil error.
            for i=#meta.params+1,select("#",...) do
                if select(i,...)~=nil then return R.fail("INVALID_ARGUMENT","Too many arguments") end
            end
            for i,t in ipairs(meta.params) do
                if name=="Entity.exists" and i==1 then
                    local h=handles[select(1,...)]
                    if h and h.kind=="EntityRef" and h.revoked then return false end
                end
                local valid,reason=check(t,(select(i,...)))
                if not valid then return R.fail(reason or "INVALID_ARGUMENT","Expected "..t.." at argument "..i) end
            end
            return fn(...)
        end
        api[key]=function(...)
            local before=operation
            operation=name
            local value,err=apply(...)
            operation=before
            return value,err
        end
    end

    local activeLeases={}
    local function remove(list,token)
        for i,v in ipairs(list) do
            if v==token then table.remove(list,i) return end
        end
    end
    function R.lease(key,cleanup)
        if config.owners[key] then return R.fail("CONFLICT") end
        if #activeLeases>=limits.leases then return R.fail("LIMIT") end
        local data={key=key,cleanup=cleanup,origin=operation,active=true}
        local token=R.handle("Lease",data)
        config.owners[key]=token
        activeLeases[#activeLeases+1]=token
        return token
    end
    function R.active(token)
        local d=R.get(token,"Lease")
        return d~=nil and d.active and config.owners[d.key]==token
    end
    function R.release(token)
        local d=R.get(token,"Lease")
        if not d or not d.active then return false end
        d.active=false
        remove(activeLeases,token)
        if config.owners[d.key]~=token then return false end
        if d.cleanup then
            local ok=protected(d.cleanup)
            if not ok then
                R.emit("cleanupError",{operation=d.origin})
                return R.fail("INTERNAL","Could not restore a lease")
            end
        end
        config.owners[d.key]=nil
        return true
    end
    -- Only public calls may request an issuer check. Internal cleanup must
    -- always be able to release any owned lease on stop or revocation.
    local function forIssuer(action)
        return function(token,issuer)
            if issuer~=nil then
                local d=R.get(token,"Lease")
                if not d or #issuer>=#d.origin or d.origin:sub(1,#issuer+1)~=issuer.."." then
                    return R.fail("INVALID_ARGUMENT","Lease issued by a different module")
                end
            end
            return action(token)
        end
    end
    R.define("Lease.active",forIssuer(R.active))
    R.define("Lease.release",forIssuer(R.release))

    local pending,terminal={},{}
    local submitted=0
    function R.task(poll,cancel,timeoutMs)
        if #pending>=limits.activeTasks or submitted>=limits.commandsPerTick then return R.fail("LIMIT") end
        local token=R.handle("Task",{origin=operation,poll=poll,cancel=cancel,state="pending",
                             deadline=R.time+(timeoutMs or 10000),sequence=R.sequence})
        pending[#pending+1]=token
        submitted=submitted+1
        R.emit("request",{operation=operation})
        return token
    end
    local function evict(token)
        local task=R.get(token,"Task")
        if not task then return end
        if R.get(task.value,"Lease") then R.release(task.value) end
        if handles[task.value] then fire("evict",task.value) end
        R.invalidate(token)
    end
    local function finish(token,d,value,err)
        if d.state~="pending" then return end
        remove(pending,token)
        if err and d.cancel then
            if not protected(d.cancel) then R.emit("cleanupError",{operation=d.origin}) end
        end
        d.state=not err and "succeeded" or err.code=="CANCELLED" and "cancelled" or "failed"
        d.value,d.err,d.poll,d.cancel=value,err,nil,nil
        terminal[#terminal+1]=token
        R.emit("completion",{operation=d.origin,state=d.state,code=err and err.code})
        if #terminal>limits.terminalTasks then evict(table.remove(terminal,1)) end
    end
    local function cancel(token,code)
        local d=R.get(token,"Task")
        if d and d.state=="pending" then
            finish(token,d,nil,R.error(code or "CANCELLED",nil,d.origin))
            return true
        end
        return false
    end
    R.define("Task.cancel",cancel)
    R.define("Task.status",function(token) return R.get(token,"Task").state end)
    R.define("Task.result",function(token)
        local d=R.get(token,"Task")
        if d.state=="pending" then return R.fail("NOT_READY") end
        remove(terminal,token)
        R.invalidate(token)
        return d.value,d.err
    end)
    local function settle()
        for _,token in ipairs(R.copy(pending)) do
            local d=R.get(token,"Task")
            if d and d.state=="pending" and d.sequence<R.sequence then
                operation=d.origin
                if not inGrants(d.origin) then cancel(token,"DENIED")
                elseif R.time>=d.deadline then cancel(token,"TIMEOUT")
                else
                    local value,err=d.poll()
                    if value~=nil or err then finish(token,d,value,err) end
                end
                operation="SDK"
            end
        end
    end
    local function revoke(all)
        for _,token in ipairs(R.copy(pending)) do
            local d=R.get(token,"Task")
            if all or not inGrants(d.origin) then cancel(token,all and "CANCELLED" or "DENIED") end
        end
        for i=#activeLeases,1,-1 do
            local token=activeLeases[i]
            local d=R.get(token,"Lease")
            if d and (all or not inGrants(d.origin)) then R.release(token) end
        end
        R.commands={}
    end

    local handlers={start={},tick={},draw={},stop={}}
    local registrations,timers,serial,activeMs=0,0,0,0
    local timerList={}
    local evaluating=true
    local function subscribe(kind,fn,delay,period)
        if kind=="start" and not evaluating then return R.fail("CONFLICT") end
        if registrations>=limits.subscriptions or (delay and timers>=limits.timers) then return R.fail("LIMIT") end
        serial=serial+1
        local d={fn=fn,active=true,order=serial,period=period}
        local token=R.handle("Subscription",d)
        registrations=registrations+1
        if delay then
            d.due=activeMs+delay
            timers=timers+1
            timerList[#timerList+1]=token
        else
            local list=handlers[kind]
            list[#list+1]=token
        end
        return token
    end
    local function off(token)
        local d=R.get(token,"Subscription")
        if not d or not d.active then return false end
        d.active=false
        registrations=registrations-1
        if d.due then timers=timers-1 remove(timerList,token) end
        return true
    end
    R.define("Events.off",off)
    for name,kind in pairs({onStart="start",onTick="tick",onDraw="draw",onStop="stop"}) do
        R.define("Events."..name,function(fn) return subscribe(kind,fn) end)
    end
    R.define("Timer.now",function() return R.time end)
    R.define("Timer.after",function(ms,fn)
        if ms<0 or ms>86400000 then return R.fail("INVALID_ARGUMENT") end
        return subscribe("timer",fn,ms)
    end)
    R.define("Timer.every",function(ms,fn)
        if ms<1 or ms>86400000 then return R.fail("INVALID_ARGUMENT") end
        return subscribe("timer",fn,ms,ms)
    end)
    local function due(tick)
        local queue=R.copy(timerList)
        table.sort(queue,function(a,b)
            local x,y=R.get(a,"Subscription"),R.get(b,"Subscription")
            if x.due==y.due then return x.order<y.order end
            return x.due<y.due
        end)
        for _,token in ipairs(queue) do
            local d=R.get(token,"Subscription")
            if d.active and d.due<=activeMs then
                if d.period then d.due=d.due+(math.floor((activeMs-d.due)/d.period)+1)*d.period
                else off(token) end
                d.fn(R.copy(tick))
            end
        end
    end
    R.define("SDK.version",function() return config.version or "0.1.0" end)
    R.define("SDK.language",function() return config.language end)
    R.define("SDK.modId",function() return config.id end)
    R.define("SDK.has",function(cap) return R.grants[cap]==true end)
    R.define("SDK.supports",function(name) return R.supported[name]==true end)
    local logTimes={}
    for _,kind in ipairs({"log","warn"}) do
        R.define("Debug."..kind,function(message)
            while logTimes[1] and logTimes[1]<=R.time-1000 do table.remove(logTimes,1) end
            if #message>limits.logBytes or #logTimes>=limits.logsPerSecond then return R.fail("LIMIT") end
            logTimes[#logTimes+1]=R.time
            R.emit(kind,{message=message})
        end)
    end
    R.define("Math.vec2",function(x,y) return {x=x,y=y} end)
    R.define("Math.vec3",function(x,y,z) return {x=x,y=y,z=z} end)
    R.define("Math.rect",function(x,y,w,h)
        if w<0 or h<0 then return R.fail("INVALID_ARGUMENT") end
        return {x=x,y=y,width=w,height=h}
    end)
    R.define("Math.clamp",function(v,lo,hi)
        if lo>hi then return R.fail("INVALID_ARGUMENT") end
        return math.max(lo,math.min(hi,v))
    end)
    local function number(n)
        if finite(n) then return n end
        return R.fail("INVALID_ARGUMENT","Non-finite result")
    end
    R.define("Math.lerp",function(a,b,t) return number(a+(b-a)*t) end)
    local function dot(a,b) return a.x*b.x+a.y*b.y+a.z*b.z end
    R.define("Math.dot",function(a,b) return number(dot(a,b)) end)
    R.define("Math.distance",function(a,b)
        return number(math.sqrt((a.x-b.x)^2+(a.y-b.y)^2+(a.z-b.z)^2))
    end)
    R.define("Math.normalize",function(v)
        local length=math.sqrt(dot(v,v))
        if length==0 or not finite(length) then return R.fail("INVALID_ARGUMENT") end
        return {x=v.x/length,y=v.y/length,z=v.z/length}
    end)
    catalogInstance=catalogInstance+1
    local generation=config.catalogGeneration or 0
    assert(finite(generation) and generation>=0 and generation%1==0 and generation<=9007199254740991,
           "invalid catalog generation")
    local scope=string.format("page:%.0f:%.0f:",generation,catalogInstance)
    local cursors,cursorSerial={},0
    -- Installers can add entries before start. Freeze each kind on first use,
    -- retaining only the fields of AssetInfo, including a private copy of tags.
    local directory={}
    local function assets(kind)
        if directory[kind] then return directory[kind] end
        local group={ids={},byId={}}
        for _,asset in ipairs(config.catalog or {}) do
            if type(asset)=="table" and asset.kind==kind and text(asset.id) and #asset.id>0
                and text(asset.label) and not group.byId[asset.id] and check("string[]",asset.tags) then
                local tags={}
                for i,tag in ipairs(asset.tags) do tags[i]=tag end
                group.byId[asset.id]={kind=kind,id=asset.id,label=asset.label,tags=tags}
                group.ids[#group.ids+1]=asset.id
            end
        end
        table.sort(group.ids)
        directory[kind]=group
        return group
    end
    R.define("Catalog.find",function(kind,id)
        return R.copy(assets(kind).byId[id])
    end)
    R.define("Catalog.browse",function(kind,prefix,cursor)
        prefix=prefix or ""
        if #prefix>64 then return R.fail("INVALID_ARGUMENT") end
        local index=1
        if cursor then
            local d=cursors[cursor]
            if not d or d.kind~=kind or d.prefix~=prefix then return R.fail("STALE_HANDLE") end
            index=d.index
        end
        local group,page=assets(kind),{items={}}
        for i=index,#group.ids do
            local id=group.ids[i]
            if id:sub(1,#prefix)==prefix then
                if #page.items==32 then
                    cursorSerial=cursorSerial+1
                    page.nextCursor=scope..cursorSerial
                    cursors[page.nextCursor]={kind=kind,prefix=prefix,index=i}
                    if cursorSerial>128 then cursors[scope..(cursorSerial-128)]=nil end
                    break
                end
                page.items[#page.items+1]=R.copy(group.byId[id])
            end
        end
        return page
    end)
    -- The allowlist is scoped to the selected registry. Discovery never changes grants.
    local published={}
    for alias,info in pairs(config.aliases or {}) do
        local entry=type(info)=="table" and registry[info.operation]
        if text(alias) and #alias>0 and entry and info.name==alias
            and text(info.operation) and text(info.since) and #info.since>0
            and #entry.permissions<=1 and entry.permissions[1]==info.capability then
            published[alias]={name=alias,operation=info.operation,since=info.since,capability=info.capability}
        end
    end
    R.define("Native.describe",function(name) return R.copy(published[name]) end)
    R.define("Native.aliases",function(name)
        local result={}
        for alias,info in pairs(published) do
            if info.operation==name then result[#result+1]=alias end
        end
        table.sort(result)
        return result
    end)

    local storage=config.limits.storage
    local writes={}
    local function keyValid(key)
        if #key==0 or #key>storage.keyBytes then return false end
        for i=1,#key do
            local c=key:byte(i)
            if not ((c>=65 and c<=90) or (c>=97 and c<=122) or (c>=48 and c<=57)
                    or c==45 or c==46 or c==95) then return false end
        end
        return true
    end
    local persist,codec=config.persistence,config.codec
    local lastCommit
    R.define("Storage.keys",function()
        if not persist then return sortedKeys(config.store) end
        local keys,err=persist("keys")
        if err then return R.fail(err) end
        return keys
    end)
    R.define("Storage.get",function(key)
        if not keyValid(key) then return R.fail("INVALID_ARGUMENT") end
        if persist then
            local blob,err=persist("get",key)
            if err then return R.fail(err) end
            if blob==nil then return nil end
            local value=codec.decode(blob,config.stringBytes)
            if value==nil then return R.fail("IO") end
            return value
        end
        return R.copy(config.store[key])
    end)
    local function write(key,value)
        if not keyValid(key) then return R.fail("INVALID_ARGUMENT") end
        if writes[key] then return R.fail("BUSY") end
        local function bytes(x) return sizeOf(x,storage.maxDepth,{},handles,storage.valueBytes,config.stringBytes) end
        local blob,size
        if value~=nil then
            if codec then
                blob,size=codec.encode(value,config.stringBytes)
                if not blob or #blob>131072 then return R.fail("LIMIT") end
            else
                size=bytes(value)
            end
            if not size then return R.fail("INVALID_ARGUMENT") end
            if size>storage.valueBytes then return R.fail("LIMIT") end
            -- The encoded snapshot is immutable, even when the caller edits its table.
            if persist then value=nil else value=R.copy(value) end
        end
        local function clear() writes[key]=nil end
        local token,err=R.task(function()
            -- Bound snapshot replacements. Other keys stay queued in request
            -- order and can be cancelled or revoked before their turn.
            if codec then
                if lastCommit==R.sequence then return nil end
                lastCommit=R.sequence
            end
            if persist then
                local result,reason=persist("commit",key,blob,size)
                if reason then return R.fail(reason) end
                clear()
                return result
            end
            local existed=config.store[key]~=nil
            local total,count,encoded=2,0,0
            for k,v in pairs(config.store) do
                if k~=key then
                    local cost
                    if codec then
                        local stored,n=codec.encode(v)
                        if not stored then return R.fail("IO") end
                        cost=n
                        encoded=encoded+#stored
                    else
                        cost=bytes(v)
                    end
                    total=total+jsonStringBytes(k)+1+cost+(count>0 and 1 or 0)
                    count=count+1
                end
            end
            if value~=nil then
                total=total+jsonStringBytes(key)+1+size+(count>0 and 1 or 0)
                count=count+1
                encoded=encoded+(blob and #blob or 0)
            end
            if codec and (count>1024 or encoded>2097152) then return R.fail("LIMIT") end
            if total>storage.totalBytes then return R.fail("LIMIT") end
            if config.commit and not config.commit(key,R.copy(value)) then return R.fail("IO") end
            config.store[key]=value
            clear()
            return value~=nil or existed
        end,clear)
        if token then writes[key]=true end
        return token,err
    end
    R.define("Storage.set",write)
    R.define("Storage.remove",write)

    local lastTick,lastFrame
    local function time(t)
        assert(finite(t) and t>=R.time,"non-monotonic clock")
        R.time=t
    end
    local function dispatch(phase,fn)
        assert(not dispatching,"nested dispatch")
        dispatching=true
        R.phase=phase
        local ok,cause=protected(fn)
        dispatching=false
        if not ok then
            R.emit("fault",{phase=phase,message=tostring(cause):sub(1,512)})
            R.state="faulted"
            R.stop("fault")
            return nil,tostring(cause)
        end
        return true
    end
    local function callbacks(kind,payload)
        for _,token in ipairs(handlers[kind]) do
            local d=R.get(token,"Subscription")
            if d and d.active then
                if kind=="draw" then fire("drawHandler",payload) end
                if payload==nil then d.fn() else d.fn(R.copy(payload)) end
            end
        end
    end
    function R.start(entry,now)
        assert(R.state=="ready","start requires a fresh runtime")
        time(now or 0)
        R.state="starting"
        local success,err=dispatch("start",function()
            fire("start")
            entry(R.L)
            evaluating=false
            callbacks("start")
        end)
        if success then R.state="running" R.emit("started",{id=config.id}) end
        return success,err
    end
    function R.tick(now,snapshot)
        time(now)
        if R.state~="running" then return false end
        local delta=lastTick and now-lastTick or 0
        activeMs=activeMs+delta
        lastTick=now
        R.snapshot=config.ownedSnapshot and (snapshot or {}) or R.copy(snapshot or {})
        R.sequence=R.sequence+1
        submitted=0
        local info={time=now,delta=delta/1000,sequence=R.sequence}
        return dispatch("tick",function()
            fire("beforeTick",info)
            settle()
            fire("tick",info)
            due(info)
            callbacks("tick",info)
        end)
    end
    function R.draw(now,width,height)
        time(now)
        R.commands={}
        if R.state~="running" then return R.commands end
        width,height=width or 1920,height or 1080
        assert(finite(width) and finite(height) and width>0 and height>0,"invalid viewport")
        local frame={time=now,delta=lastFrame and (now-lastFrame)/1000 or 0,
                     width=math.floor(width*1080/height+0.5),height=1080}
        lastFrame=now
        dispatch("draw",function()
            fire("beforeDraw",frame)
            callbacks("draw",frame)
            fire("afterDraw",frame)
        end)
        return R.commands
    end
    function R.suspend()
        if R.state~="running" then return false end
        R.state="suspended"
        revoke(true)
        R.snapshot={}
        fire("suspend")
        R.emit("suspended")
        return true
    end
    function R.resume()
        if R.state~="suspended" then return false end
        R.state="running"
        lastTick,lastFrame=nil,nil
        fire("resume")
        R.emit("resumed")
        return true
    end
    function R.setGrants(list)
        grant(list)
        revoke(false)
        fire("grants")
        R.emit("grants",{permissions=sortedKeys(R.grants)})
    end
    function R.stop(reason)
        if R.state=="stopped" or R.state=="stopping" then return false end
        reason=reason or "stopped"
        R.state="stopping"
        R.phase="stop"
        dispatching=true
        for i=#handlers.stop,1,-1 do
            local d=R.get(handlers.stop[i],"Subscription")
            if d and d.active and not protected(d.fn,reason) then R.emit("cleanupError",{phase="stop"}) end
        end
        dispatching=false
        revoke(true)
        for _,token in ipairs(terminal) do evict(token) end
        fire("stop",reason)
        for token in pairs(handles) do R.invalidate(token) end
        R.snapshot={}
        R.state="stopped"
        R.emit("stopped",{reason=reason})
        return true
    end
    for _,install in ipairs(installers or {}) do install(R) end
    return R
end

end)()
local graphics=(function() -- graphics.lua
-- Portable display-list recorder for the offline Leonida simulator.
-- Text uses deterministic cell advances. No platform font or image decoder is required.
local min, max, floor = math.min, math.max, math.floor
local function rect(x, y, w, h)
    return {x=x, y=y, width=w, height=h}
end
local function vec(x, y)
    return {x=x, y=y}
end
local function rgba(r, g, b, a)
    return {r=r, g=g, b=b, a=a or 255}
end
local function intersect(a, b)
    local x, y = max(a.x,b.x), max(a.y,b.y)
    local right = min(a.x+1.0*a.width, b.x+1.0*b.width)
    local bottom = min(a.y+1.0*a.height, b.y+1.0*b.height)
    if right > x and bottom > y then return rect(x, y, right-x, bottom-y) end
end

-- Every turn must have the same strict sign. Count crossings of the two
-- horizontal rays in edge direction space: exactly one revolution is allowed.
-- A star can pass the local turn test but winds more than once.
local function convex(points)
    local sign,changes=nil,0
    for i, a in ipairs(points) do
        local j = i % #points + 1
        local b,c = points[j],points[j%#points+1]
        local dx,dy = 1.0*b.x-a.x,1.0*b.y-a.y
        local u,v = 1.0*c.x-b.x,1.0*c.y-b.y
        local cross = dx*v-dy*u
        if cross==0 or cross~=cross or math.abs(cross)==math.huge then return false end
        if sign==nil then sign=cross>0 end
        if sign~=(cross>0) then return false end
        if (dy>0 or (dy==0 and dx>0)) ~= (v>0 or (v==0 and u>0)) then changes=changes+1 end
    end
    return changes==2
end

-- Group common combining marks, variation selectors and ZWJ sequences with
-- the preceding base. This deliberately does not attempt full Unicode shaping.
local function cells(line)
    local result, first, join = {}, nil, false
    for pos, code in utf8.codes(line) do
        local attached = (code >= 0x300 and code <= 0x36F)
            or (code >= 0xFE00 and code <= 0xFE0F)
            or (code >= 0x1F3FB and code <= 0x1F3FF) or code == 0x200D
        if not first then
            first = pos
        elseif not join and not attached then
            result[#result+1] = string.sub(line, first, pos-1)
            first = pos
        end
        join = code == 0x200D
    end
    if first then result[#result+1] = string.sub(line, first) end
    return result
end

-- A shared layout path keeps the measured and recorded text in agreement.
local function layoutText(text, style, wholeCells)
    local advance = style.size * 0.6
    local maxWidth = style.maxWidth or math.huge
    local capacity = floor(maxWidth / advance)
    local lines, truncated = {}, false
    local function append(chars, first, last)
        if #lines >= style.maxLines then return false end
        local count = last-first+1
        local crop = count > capacity
        if crop then count = wholeCells and capacity or min(count, math.ceil(maxWidth / advance)) end
        lines[#lines+1] = {
            text=table.concat(chars, "", first, first+count-1),
            glyphs=count, width=min(maxWidth, count*advance), crop=crop
        }
        return true
    end

    local more = false
    if #text > 0 then
        local start = 1
        while start <= #text+1 do
            local finish = start
            while finish <= #text and text:byte(finish) ~= 10 do finish = finish+1 end
            local raw = text:sub(start,finish-1)
            start = finish+1
            local chars = cells(raw)
            local first = 1
            if style.overflow == "wrap" then
                local fit = max(1, capacity)
                while #chars-first+1 > fit do
                    local boundary = first + fit
                    local gap = boundary
                    while gap > first and chars[gap] ~= " " do gap = gap-1 end
                    if gap > first then boundary = gap end
                    if not append(chars, first, boundary-1) then more = true break end
                    first = boundary
                    if chars[first] == " " then first = first+1 end
                end
            end
            if more or (first <= max(1, #chars) and not append(chars, first, #chars)) then
                more = true
                break
            end
        end
    end

    local width, glyphs = 0, 0
    for i, line in ipairs(lines) do
        if line.crop or (i == #lines and more) then
            truncated = true
            if style.overflow == "ellipsis" then
                local chars = cells(line.text)
                if capacity == 0 then
                    line.text, line.glyphs = "", 0
                else
                    local keep = min(capacity-1, #chars)
                    line.text, line.glyphs = table.concat(chars, "", 1, keep) .. "…", keep+1
                end
                line.width = line.glyphs * advance
            end
        end
        line.crop = nil
        line.x = style.align == "right" and -line.width or style.align == "center" and -line.width/2 or 0
        line.y = (i-1)*style.lineHeight
        width, glyphs = max(width, line.width), glyphs+line.glyphs
    end
    return {
        width=width, height=#lines*style.lineHeight, lines=#lines, glyphs=glyphs,
        baseline=#lines > 0 and (style.lineHeight*0.5 + style.size*0.35) or 0, truncated=truncated
    }, lines
end

-- The core validates argument counts, declared shapes, finite values, enum
-- members and opaque references. Domain ranges are checked here.
local function installPure(R)
    local function byte(n) return n >= 0 and n <= 255 end
    R.define("Color.rgba", function(r,g,b,a)
        if not (byte(r) and byte(g) and byte(b) and byte(a or 255)) then
            return R.fail("INVALID_ARGUMENT", "Expected RGBA bytes")
        end
        return rgba(r,g,b,a)
    end)
    R.define("Color.hex", function(value)
        if (#value ~= 7 and #value ~= 9) or value:byte(1)~=35 then
            return R.fail("INVALID_ARGUMENT", "Expected #RRGGBB or #RRGGBBAA")
        end
        local bytes={}
        for i=2,#value do
            local c=value:byte(i)
            if c>=48 and c<=57 then c=c-48
            elseif c>=65 and c<=70 then c=c-55
            elseif c>=97 and c<=102 then c=c-87
            else return R.fail("INVALID_ARGUMENT","Expected hexadecimal digits") end
            local k=floor(i/2)
            bytes[k]=(bytes[k] or 0)*16+c
        end
        return rgba(bytes[1],bytes[2],bytes[3],bytes[4])
    end)
    R.define("Color.withAlpha", function(color,alpha)
        if not byte(alpha) then return R.fail("INVALID_ARGUMENT", "Expected an alpha byte") end
        return rgba(color.r,color.g,color.b,alpha)
    end)
    R.define("Color.lerp", function(a,b,t)
        if t < 0 or t > 1 then return R.fail("INVALID_ARGUMENT", "Expected t in 0..1") end
        local function mix(x,y) return floor(x+(y-x)*t+0.5) end
        return rgba(mix(a.r,b.r), mix(a.g,b.g), mix(a.b,b.b), mix(a.a,b.a))
    end)
    -- Lua integer addition can wrap where Luau uses floating point.
    local function bounded(b)
        return R.finite(b.x+1.0*b.width) and R.finite(b.y+1.0*b.height)
    end
    R.define("Layout.inset", function(bounds,h,v)
        if not bounded(bounds) then return R.fail("INVALID_ARGUMENT") end
        v = v or h
        if h < 0 or v < 0 then return R.fail("INVALID_ARGUMENT", "Insets must be nonnegative") end
        h, v = min(h,bounds.width/2), min(v,bounds.height/2)
        return rect(bounds.x+1.0*h, bounds.y+1.0*v, bounds.width-2.0*h, bounds.height-2.0*v)
    end)
    R.define("Layout.point", function(bounds,u,v)
        if not bounded(bounds) or u < 0 or u > 1 or v < 0 or v > 1 then
            return R.fail("INVALID_ARGUMENT", "Expected fractions in 0..1")
        end
        return vec(bounds.x+1.0*u*bounds.width, bounds.y+1.0*v*bounds.height)
    end)
    R.define("Layout.contains", function(b,p)
        if not bounded(b) then return R.fail("INVALID_ARGUMENT") end
        return p.x >= b.x and p.y >= b.y and p.x < b.x+1.0*b.width and p.y < b.y+1.0*b.height
    end)
    R.define("Layout.intersect", function(a,b)
        if not bounded(a) or not bounded(b) then return R.fail("INVALID_ARGUMENT") end
        return intersect(a,b)
    end)
    R.define("Layout.fit", function(b,aspect)
        if not bounded(b) or aspect <= 0 then return R.fail("INVALID_ARGUMENT") end
        local w,h = min(b.width,1.0*b.height*aspect), min(b.height,b.width/aspect)
        return rect(b.x+(b.width-w)/2, b.y+(b.height-h)/2, w, h)
    end)
end

local function installAssets(R, limits)
    local pending, assets = 0, {}
    local function validPath(path, suffix)
        if #path > 160 or path:sub(1,7) ~= "assets/" or path:sub(-4) ~= suffix then return false end
        local count, first = 0, 1
        for i=1,#path+1 do
            local c=path:byte(i)
            if not c or c==47 then
                count=count+1
                if count>8 or i==first or i-first>64 or path:byte(first)==46 or path:byte(i-1)==46 then return false end
                first=i+1
            elseif not (c==45 or c==46 or c==95 or (c>=48 and c<=57) or (c>=65 and c<=90)
                or (c>=97 and c<=122)) then return false end
        end
        return true
    end
    local function load(path, kind, suffix)
        if not validPath(path, suffix) then
            return R.fail("INVALID_ARGUMENT","Expected a package path under assets/")
        end
        if pending >= limits.assetTasks then return R.fail("LIMIT","Too many asset tasks") end
        local function done() pending = pending-1 end
        local function resolve()
            local info = (R.config.assets or {})[path]
            if not info then return R.fail("NOT_FOUND","Asset missing from package") end
            if info.kind ~= suffix:sub(2) or not R.finite(info.bytes) or info.bytes < 1 then
                return R.fail("UNSUPPORTED","Expected validated asset metadata")
            end
            local textures, bytes, fonts = 0, 0, 0
            for _, item in pairs(assets) do
                if item.kind == "TextureRef" then
                    textures,bytes = textures+1,bytes+item.width*item.height*4
                else
                    fonts = fonts+1
                end
            end
            local asset = {path=path,kind=kind}
            if kind == "TextureRef" then
                local w,h = info.width,info.height
                if not R.finite(w) or not R.finite(h) or w%1 ~= 0 or h%1 ~= 0 or w < 1 or h < 1 then
                    return R.fail("UNSUPPORTED","Invalid image dimensions")
                end
                if w > limits.textureEdge or h > limits.textureEdge or textures >= limits.textures
                    or info.bytes > R.config.limits.package.assetFileBytes or bytes+4*w*h > limits.textureBytes then
                    return R.fail("LIMIT","Image exceeds texture budget")
                end
                asset.width,asset.height = w,h
            elseif fonts >= limits.fonts or info.bytes > limits.fontFileBytes then
                return R.fail("LIMIT","Font exceeds typeface budget")
            end
            local handle = R.handle(kind, asset)
            assets[handle] = asset
            done()
            return handle
        end
        local task, err = R.task(resolve,done)
        if task then pending = pending+1 end
        return task, err
    end
    local function release(handle)
        local asset = assets[handle]
        if not asset or asset.closed then return R.fail("STALE_HANDLE","Resource is no longer live") end
        R.invalidate(handle)
        asset.closed = true
        if not asset.retained then assets[handle] = nil end
    end
    R.define("Texture.load",function(path) return load(path,"TextureRef",".png") end)
    R.define("Font.load",function(path) return load(path,"FontRef",".ttf") end)
    R.define("Texture.size",function(handle)
        local asset = assets[handle]
        return {width=asset.width,height=asset.height}
    end)
    R.define("Texture.release",release)
    R.define("Font.release",release)
    R.hook("evict",function(handle)
        if assets[handle] then release(handle) end
    end)
    local function retire()
        for handle,asset in pairs(assets) do
            asset.retained = false
            if asset.closed then assets[handle] = nil end
        end
    end
    -- No asset tasks settle during draw. Retire the preceding list just
    -- before recording its replacement, then pin only accepted references.
    R.hook("beforeDraw",retire)
    R.hook("suspend",retire)
    R.hook("grants",function()
        -- A grant change discards the entire published display list.
        retire()
        if not R.grants["graphics.assets"] then
            for handle in pairs(assets) do R.invalidate(handle) end
            assets = {}
        end
    end)
    R.hook("stop",function() assets = {} end)
end

local function installGraphics(R, limits)
    local view, state, stack, used, measures
    local function invalid(message) return R.fail("INVALID_ARGUMENT",message) end
    local function viewport()
        if not view then return R.fail("NOT_READY","Waiting for first frame") end
        return R.copy(view)
    end
    R.define("Graphics.viewport",viewport)
    R.define("Graphics.safeArea",function()
        local box = R.snapshot.safeArea
        if not box then return viewport() end
        if not view then return R.fail("NOT_READY","Waiting for first frame") end
        if type(box) ~= "table" or not R.finite(box.x) or not R.finite(box.y)
            or not R.finite(box.width) or not R.finite(box.height) then return viewport() end
        return intersect(view,box) or rect(0,0,0,0)
    end)
    R.define("Graphics.project",function(p)
        local m = R.snapshot.viewProjection
        if type(m) ~= "table" then return R.fail("NOT_READY","No camera projection in the snapshot") end
        for i=1,16 do
            if not R.finite(m[i]) then return R.fail("NOT_READY","Invalid camera matrix") end
        end
        local function row(i)
            return m[i]*p.x + m[i+1]*p.y + m[i+2]*p.z + m[i+3]
        end
        local x,y,z,w = row(1),row(5),row(9),row(13)
        if not (R.finite(x) and R.finite(y) and R.finite(z) and R.finite(w)) then
            return invalid("Projection overflow")
        end
        if w <= 0 or math.abs(x)>w or math.abs(y)>w or math.abs(z)>w then return nil end
        return vec((1+x/w)*view.width/2, (1-y/w)*view.height/2)
    end)
    R.hook("beforeTick",function() measures = 0 end)
    R.hook("beforeDraw",function(frame)
        view = rect(0,0,frame.width,frame.height)
        measures = 0
        used = {commands=0, glyphs=0, points=0}
    end)
    local function reset()
        state = {
            layer=0, opacity=1, transform={a=1,b=0,c=0,d=1,tx=0,ty=0},
            scale=1, clip=R.copy(view)
        }
        stack = {}
    end
    R.hook("drawHandler",reset)
    R.hook("afterDraw",function()
        if R.drawStats then
            local stats=R.drawStats
            stats.charged,stats.glyphs,stats.points=used.commands,used.glyphs,used.points
            stats.measurements=measures
            stats.culled=used.commands-#R.commands
        end
        table.sort(R.commands,function(a,b)
            if a.layer == b.layer then return a.order < b.order end
            return a.layer < b.layer
        end)
    end)
    R.define("Graphics.usage",function()
        local counts = R.copy(used)
        counts.depth, counts.measurements = #stack, measures
        return counts
    end)

    local function fits(count,points)
        return used.commands+count<=limits.commands and used.points+points<=limits.geometryPoints
    end
    -- One failed batch can account for several commands. The simulator owns
    -- this optional record. It is separate from the public Graphics.usage().
    local function reject(count,points,glyphs)
        local _,err=R.fail("LIMIT","Display list budget exceeded")
        local stats=R.drawStats
        if stats then
            stats.rejectedCalls=stats.rejectedCalls+1
            stats.rejectedCommands=stats.rejectedCommands+count
            if not stats.firstReject then
                local reason=used.commands+count>limits.commands and "commands"
                    or used.points+points>limits.geometryPoints and "points" or "glyphs"
                stats.firstReject={operation=err.operation,resource=reason,charged=used.commands,
                    commands=count,points=points,glyphs=glyphs or 0}
            end
        end
        return nil,err
    end
    -- The panel profile shares a rectangle/label renderer with the compact host.
    -- Resolve the clip in screen space before submitting to either renderer.
    local identity = {a=1,b=0,c=0,d=1,tx=0,ty=0}
    local function panelVisible(data,lineWidth,screen)
        local c,t,s=state.clip,state.transform,state.scale
        if screen then t,s=identity,1 end
        if c.width<=0 or c.height<=0 then return false end
        local b=data.rect or data.bounds or data.position
        local x,y=b.x*s+t.tx,b.y*s+t.ty
        local w,h=(b.width or lineWidth)*s,(b.height or data.style.lineHeight)*s
        if w<=0 or h<=0 then return false end
        if x>=c.x and y>=c.y and x+w<=c.x+c.width and y+h<=c.y+c.height then
            return true
        end
        -- There is no partial glyph or curved-corner representation on this host.
        if not data.rect or data.radius~=0 then return false end
        local cut=intersect(c,rect(x,y,w,h))
        if not cut then return false end
        data.rect=rect((cut.x-t.tx)/s,(cut.y-t.ty)/s,cut.width/s,cut.height/s)
        return true
    end
    local function record(op,data,points,glyphs,asset,lineWidth,screen)
        if not fits(1,points)
            or used.glyphs+(glyphs or 0) > limits.glyphs then
            return reject(1,points,glyphs)
        end
        used.commands, used.points = used.commands+1,used.points+points
        used.glyphs = used.glyphs+(glyphs or 0)
        -- Charge before culling so a clipped batch still has a bounded cost.
        local symbol=op=="button" or op=="blip"
        if (state.panel or symbol) and not data.points and not panelVisible(data,lineWidth,screen) then return end
        data.op, data.order, data.layer, data.opacity = op,#R.commands+1,state.layer,state.opacity
        if R.config.compactHud then
            -- Snapshot mutable arguments immediately for the compact renderer.
            local c = data.color or data.tint
            data.color = rgba(c.r,c.g,c.b,c.a)
            if screen then
                -- Rotation already produced a private list of screen-space vertices or a circle.
            elseif op=="text" then
                local s,t=state.scale,state.transform
                data.position = vec(data.position.x*s+t.tx,data.position.y*s+t.ty)
                data.style.size = data.style.size*s
                if data.boxWidth then data.boxWidth=data.boxWidth*s end
            elseif op=="rect" or op=="image" or symbol then
                local b = data.rect or data.bounds
                local s,t=state.scale,state.transform
                data.rect = rect(b.x*s+t.tx,b.y*s+t.ty,b.width*s,b.height*s)
                if not symbol then data.radius = (data.radius or 0)*s end
            elseif R.config.paths and data.points then
                local s,t=state.scale,state.transform
                for i,p in ipairs(data.points) do data.points[i]=vec(p.x*s+t.tx,p.y*s+t.ty) end
                if data.width then data.width=data.width*s end
            else
                return R.fail("UNSUPPORTED")
            end
            R.commands[#R.commands+1] = data
        else
            data.transform, data.clip = screen and identity or state.transform,state.panel and view or state.clip
            R.commands[#R.commands+1] = R.copy(data)
        end
        if asset then asset.retained = true end
    end
    R.define("Draw.push",function()
        if #stack >= limits.stackDepth then return R.fail("LIMIT","Drawing state stack full") end
        stack[#stack+1] = R.copy(state)
    end)
    R.define("Draw.pop",function()
        if #stack == 0 then return invalid("Drawing state stack empty") end
        state = table.remove(stack)
    end)
    R.define("Draw.layer",function(index)
        if index < -128 or index > 127 then return invalid("Layer outside -128..127") end
        state.layer = index
    end)
    R.define("Draw.opacity",function(value)
        if value < 0 or value > 1 then return invalid("Opacity outside 0..1") end
        state.opacity = value
    end)
    local function transformPoint(t,x,y)
        return t.a*x+t.c*y+t.tx, t.b*x+t.d*y+t.ty
    end
    R.define("Draw.translate",function(offset)
        local t = state.transform
        local x,y = transformPoint(t,offset.x,offset.y)
        if not R.finite(x) or not R.finite(y) then return invalid("Transform too large") end
        t.tx,t.ty = x,y
    end)
    local function rotateScale(c,s,pivot,factor,angle)
        local t = state.transform
        local a,b = t.a*c+t.c*s, t.b*c+t.d*s
        if angle then a,b=c*state.scale,s*state.scale end
        local x,y = t.tx,t.ty
        if pivot then
            x = x+(t.a-a)*pivot.x+(t.c+b)*pivot.y
            y = y+(t.b-b)*pivot.x+(t.d-a)*pivot.y
        end
        if not R.finite(x) or not R.finite(y) then return invalid("Transform too large") end
        state.transform = {a=a,b=b,c=-b,d=a,tx=x,ty=y}
        state.scale = state.scale*factor
        if angle then state.rotation = angle~=0 and angle or nil end
    end
    R.define("Draw.scale",function(factor,pivot)
        local scale = state.scale*factor
        if scale < 1/64 or scale > 64 then return invalid("Cumulative scale outside 1/64..64") end
        return rotateScale(factor,0,pivot,factor)
    end)
    R.define("Draw.rotate",function(degrees,pivot)
        if R.config.rotation then
            -- Recompute from the accumulated angle to avoid drift across full turns.
            local angle=((state.rotation or 0)+degrees%360)%360
            local snapped=floor(angle/90+0.5)*90
            if math.abs(angle-snapped)<1e-10 then angle=snapped%360 end
            local c,s
            if angle==0 then c,s=1,0
            elseif angle==90 then c,s=0,1
            elseif angle==180 then c,s=-1,0
            elseif angle==270 then c,s=0,-1
            else
                local radians=math.rad(angle)
                c,s=math.cos(radians),math.sin(radians)
            end
            return rotateScale(c,s,pivot,1,angle)
        end
        local radians = math.rad(degrees%360)
        return rotateScale(math.cos(radians),math.sin(radians),pivot,1)
    end)
    R.define("Draw.clip",function(bounds)
        local t = state.transform
        if (state.rotation and state.rotation%90~=0) or (math.abs(t.a)>1e-10 and math.abs(t.b)>1e-10) then
            return R.fail("UNSUPPORTED","Set the clip before rotating the content")
        end
        local x,y = transformPoint(t,bounds.x,bounds.y)
        local u,v = transformPoint(t,bounds.x+1.0*bounds.width,bounds.y+1.0*bounds.height)
        local w,h = math.abs(u-x), math.abs(v-y)
        if not R.finite(w) or not R.finite(h) then return invalid("Clip too large") end
        state.clip = intersect(state.clip,rect(min(x,u),min(y,v),w,h)) or rect(0,0,0,0)
        state.panel=R.config.panelClip
    end)

    -- Check the entire shape before expanding it. A failed operation emits no partial border or strip.
    local function inRange(x,y,w,h)
        local t,s=state.transform,state.scale
        return math.abs(x*s+t.tx)<=16384 and math.abs(y*s+t.ty)<=16384
            and w*s<=3840 and h*s<=2160
    end
    local path
    local function corners(x,y,w,h)
        return {vec(x,y),vec(x+w,y),vec(x+w,y+h),vec(x,y+h)}
    end
    local function rotatedFill(box,color,r)
        local x,y,w,h=box.x,box.y,box.width,box.height
        if w*state.scale>3840 or h*state.scale>2160 then return invalid("Shape outside canvas range") end
        if w==0 or h==0 then return end
        if r==0 then return path(corners(x,y,w,h),color) end
        local points={}
        local function corner(cx,cy,dx,dy,skipFirst,skipLast)
            for step=skipFirst and 1 or 0,skipLast and 3 or 4 do
                local a=step*math.pi/8
                local c,s=step==4 and 0 or math.cos(a),step==4 and 1 or math.sin(a)
                points[#points+1]=vec(cx+r*(dx*c-dy*s),cy+r*(dx*s+dy*c))
            end
        end
        -- Skip shared arc endpoints on a capsule, including the closing edge.
        corner(x+r,y+r,-1,0)
        corner(x+w-r,y+r,0,-1,w==2*r)
        corner(x+w-r,y+h-r,1,0,h==2*r)
        corner(x+r,y+h-r,0,1,w==2*r,h==2*r)
        return path(points,color)
    end
    local function fill(box,color,radius)
        if state.rotation then return rotatedFill(box,color,radius) end
        if R.config.canvas and not inRange(box.x,box.y,box.width,box.height) then
            return invalid("Shape outside canvas range")
        end
        return record("rect",{rect=box,color=color,radius=radius},4)
    end
    local function piece(x,y,w,h,color)
        if state.rotation then
            local points=corners(x,y,w,h)
            for i,p in ipairs(points) do points[i]=vec(transformPoint(state.transform,p.x,p.y)) end
            return record("polygon",{points=points,color=color},4,nil,nil,nil,true)
        end
        record("rect",{rect=rect(x,y,w,h),color=color,radius=0},4)
    end
    local function batch(box,n)
        if not fits(n,4*n) then return reject(n,4*n) end
        if state.rotation then
            local c=state.clip
            if box.width*state.scale>3840 or box.height*state.scale>2160 then
                return invalid("Shape outside canvas range")
            end
            local clipped=box.width==0 or box.height==0
            for _,p in ipairs(corners(box.x,box.y,box.width,box.height)) do
                local x,y=transformPoint(state.transform,p.x,p.y)
                if not (math.abs(x)<=16384 and math.abs(y)<=16384) then return invalid("Shape outside canvas range") end
                if state.panel and (x<c.x or y<c.y or x>c.x+c.width or y>c.y+c.height) then clipped=true end
            end
            if clipped then
                used.commands,used.points=used.commands+n,used.points+4*n
                return
            end
            return true
        end
        if not inRange(box.x,box.y,box.width,box.height)
            or not inRange(box.x+box.width,box.y+box.height,0,0) then
            return invalid("Shape outside canvas range")
        end
        return true
    end
    R.define("Draw.rect",function(box,color,radius)
        radius = radius or 0
        if radius < 0 or radius > min(box.width,box.height)/2 then return invalid("Corner radius outside bounds") end
        return fill(box,color,radius)
    end)
    R.define("Draw.outline",function(box,color,width,radius)
        width,radius = width or 1,radius or 0
        local half = min(box.width,box.height)/2
        if radius < 0 or radius > half or width <= 0 or width > half then
            return invalid("Border thickness or corner radius outside bounds")
        end
        if R.config.canvas then
            if radius~=0 then return R.fail("UNSUPPORTED","Rounded outlines unavailable") end
            local x,y,w,h=box.x,box.y,box.width,box.height
            local middle=h-2*width
            local ok,err=batch(box,middle>0 and 4 or 2)
            if not ok then return nil,err end
            piece(x,y,w,width,color)
            piece(x,y+h-width,w,width,color)
            if middle>0 then
                piece(x,y+width,width,middle,color)
                piece(x+w-width,y+width,width,middle,color)
            end
            return
        end
        return record("outline",{rect=box,color=color,width=width,radius=radius},4)
    end)
    R.define("Draw.gradient",function(box,first,last,axis)
        if R.config.canvas then
            local ok,err=batch(box,8)
            if not ok then return nil,err end
            local horizontal=axis=="horizontal"
            local w,h=box.width,box.height
            local function mix(a,b,i) return floor((a*(7-i)+b*i)/7+0.5) end
            for i=0,7 do
                local c=rgba(mix(first.r,last.r,i),mix(first.g,last.g,i),
                    mix(first.b,last.b,i),mix(first.a,last.a,i))
                if horizontal then piece(box.x+i*w/8,box.y,w/8,h,c)
                else piece(box.x,box.y+i*h/8,w,h/8,c) end
            end
            return
        end
        return record("gradient",{rect=box,first=first,last=last,axis=axis or "vertical"},4)
    end)
    -- One list entry carries up to ten points. Adjacent stroke batches share
    -- one endpoint. A triangle fan also shares its first vertex between batches.
    path=function(points,color,width,closed)
        local polygon=width==nil
        local n=#points
        local last=n+(closed and 1 or 0)
        local count=polygon and math.ceil((n-2)/8) or math.ceil((last-1)/9)
        local charge=last+(count-1)*(polygon and 2 or 1)
        local scale,t,c=state.scale,state.transform,state.clip
        local radius=(width or 0)*scale/2
        if width and (radius<=0 or radius>128) then return invalid("Stroke outside 0..256") end
        local clipped=false
        local screen=state.rotation and {}
        for i,p in ipairs(points) do
            local x,y=1.0*p.x*scale+t.tx,1.0*p.y*scale+t.ty
            if screen then
                x,y=transformPoint(t,p.x,p.y)
                screen[i]=vec(x,y)
            end
            if not (math.abs(x)<=16384 and math.abs(y)<=16384) then return invalid("Path outside canvas range") end
            if state.panel and (x-radius<c.x or y-radius<c.y or x+radius>c.x+c.width or y+radius>c.y+c.height) then
                clipped=true
            end
            if not polygon and (i<n or closed) then
                local nextPoint=points[i%n+1]
                if p.x==nextPoint.x and p.y==nextPoint.y then return invalid("Zero-length edge") end
            end
        end
        if polygon and not convex(points) then return invalid("Expected strictly convex boundary") end
        if not fits(count,charge) then return reject(count,charge) end
        if clipped then
            used.commands,used.points=used.commands+count,used.points+charge
            return
        end
        if screen then
            points=screen
            if width then width=width*scale end
        end
        local first=polygon and 2 or 1
        while first<last do
            local batchPoints=polygon and {points[1]} or {}
            local stop=min(first+(polygon and 8 or 9),last)
            for i=first,stop do batchPoints[#batchPoints+1]=points[i>n and 1 or i] end
            local data={points=batchPoints,color=color,width=width}
            if not polygon then data.closed=false end
            record(polygon and "polygon" or "polyline",data,#batchPoints,nil,nil,nil,screen~=nil)
            first=stop
        end
    end
    R.define("Draw.line",function(a,b,color,width)
        width = width or 1
        if width <= 0 then return invalid("Line width must be positive") end
        if R.config.canvas then
            if state.rotation then return path({a,b},color,width,false) end
            if a.x==b.x then return fill(rect(a.x-width/2,min(a.y,b.y),width,math.abs(a.y-b.y)),color,0) end
            if a.y==b.y then return fill(rect(min(a.x,b.x),a.y-width/2,math.abs(a.x-b.x),width),color,0) end
            if R.config.paths then return path({a,b},color,width,false) end
            return R.fail("UNSUPPORTED","Canvas lines must be horizontal or vertical")
        end
        return record("line",{a=a,b=b,color=color,width=width},2)
    end)
    R.define("Draw.polyline",function(points,color,width,closed)
        width = width or 1
        if width <= 0 or #points < (closed and 3 or 2) or #points > 256 then
            return invalid("Invalid polyline width or vertex count")
        end
        if R.config.layout then
            local count = closed and #points or #points-1
            if state.rotation then return path(points,color,width,closed) end
            if R.config.paths then
                for i=1,count do
                    local a,b=points[i],points[i%#points+1]
                    if a.x~=b.x and a.y~=b.y then return path(points,color,width,closed) end
                end
            end
            if not fits(count,4*count) then return reject(count,4*count) end
            -- Validate the closing segment and all transformed bounds before writing anything.
            local edges = {}
            for i=1,count do
                local a,b = points[i],points[i%#points+1]
                local box
                if a.x==b.x and a.y~=b.y then
                    box = rect(a.x-width/2,min(a.y,b.y),width,math.abs(a.y-b.y))
                elseif a.y==b.y and a.x~=b.x then
                    box = rect(min(a.x,b.x),a.y-width/2,math.abs(a.x-b.x),width)
                else
                    return invalid("Expected nonzero horizontal or vertical edges")
                end
                if not inRange(box.x,box.y,box.width,box.height) then return invalid("Edge outside canvas range") end
                edges[i] = box
            end
            for _,edge in ipairs(edges) do fill(edge,color,0) end
            return
        end
        return record("polyline",{points=points,color=color,width=width,closed=closed or false},#points)
    end)
    R.define("Draw.polygon",function(points,color)
        if #points < 3 or #points > 256 then return invalid("Expected 3..256 vertices") end
        if R.config.paths then return path(points,color) end
        if not convex(points) then
            return invalid("Expected 3..256 strictly convex vertices in boundary order")
        end
        return record("polygon",{points=points,color=color},#points)
    end)
    R.define("Draw.circle",function(center,radius,color)
        if radius <= 0 then return invalid("Circle radius must be positive") end
        if state.rotation then
            local x,y=transformPoint(state.transform,center.x,center.y)
            local r=radius*state.scale
            if not (r<=1080 and math.abs(x)+r<=16384 and math.abs(y)+r<=16384) then
                return invalid("Circle outside canvas range")
            end
            return record("rect",{rect=rect(x-r,y-r,2*r,2*r),color=color,radius=r},4,nil,nil,nil,true)
        end
        if R.config.layout then
            return fill(rect(center.x-radius,center.y-radius,radius*2,radius*2),color,radius)
        end
        return record("circle",{center=center,radius=radius,color=color},1)
    end)
    R.define("Draw.arc",function(center,radius,start,sweep,color,width)
        width = width or 1
        if radius <= 0 or width <= 0 or width > 2.0*radius or sweep < -360 or sweep > 360 then
            return invalid("Invalid arc radius, sweep or thickness")
        end
        if R.config.paths then
            if sweep==0 then return end
            local segments=math.ceil(math.abs(sweep)/10)
            local vertices={}
            for i=0,segments do
                local theta=(start%360+sweep*i/segments)*math.pi/180
                vertices[i+1]=vec(center.x+radius*math.cos(theta),center.y+radius*math.sin(theta))
            end
            if math.abs(sweep)==360 then vertices[#vertices]=vertices[1] end
            return path(vertices,color,width,false)
        end
        return record("arc",{center=center,radius=radius,startDegrees=start,
            sweepDegrees=sweep,color=color,width=width},1)
    end)
    local function drawSymbol(op,name,center,size)
        if size<8 or size>256 or size*state.scale<8 or size*state.scale>256 then
            return invalid("Symbol size must be 8..256 before and after scaling")
        end
        local t=state.transform
        if state.rotation or t.a<=0 or math.abs(t.b)>1e-10 then
            return R.fail("UNSUPPORTED","Restore the unrotated transform before drawing symbols")
        end
        local x,y=center.x-size/2,center.y-size/2
        if not inRange(x,y,size,size) then return invalid("Symbol outside canvas range") end
        -- No radius field: a symbol must fit whole, even when it uses a square bounds record.
        return record(op,{name=name,rect=rect(x,y,size,size),color=rgba(255,255,255)},4)
    end
    R.define("Draw.button",function(button,center,size)
        return drawSymbol("button",button,center,size)
    end)
    R.define("Draw.blip",function(sprite,center,size)
        if #sprite~=9 or sprite:sub(1,5)~="blip." then return invalid("Invalid blip ID") end
        local index=0
        for i=6,9 do
            local digit=sprite:byte(i)-48
            if digit<0 or digit>9 then return invalid("Invalid blip ID") end
            index=index*10+digit
        end
        if index<1 or index>1609 then return invalid("Blip ID outside 0001..1609") end
        local kinds=R.config.blipKinds
        if (R.config.gameSymbols or kinds) and
            (type(kinds)~="string" or #kinds~=1609 or kinds:byte(index)~=49) then
            return R.fail("UNSUPPORTED","Only static blips can be drawn")
        end
        return drawSymbol("blip",sprite,center,size)
    end)
    R.define("Draw.image",function(texture,bounds,tint,source)
        local asset = R.get(texture,"TextureRef")
        if not asset then return R.fail("STALE_HANDLE","Texture is no longer live") end
        if R.config.textures then
            if bounds.width<=0 or bounds.height<=0 or bounds.width*state.scale>3840 or bounds.height*state.scale>2160 then
                return invalid("Invalid image size")
            end
            if state.rotation or (tint and (tint.r~=255 or tint.g~=255 or tint.b~=255))
                or (source and (source.x~=0 or source.y~=0 or source.width~=asset.width or source.height~=asset.height)) then
                return R.fail("UNSUPPORTED","Use an unrotated whole image with white tint")
            end
        end
        source = source or rect(0,0,asset.width,asset.height)
        if source.x%1 ~= 0 or source.y%1 ~= 0 or source.width%1 ~= 0 or source.height%1 ~= 0
            or source.x < 0 or source.y < 0 or source.width <= 0 or source.height <= 0
            or source.width > asset.width-source.x or source.height > asset.height-source.y then
            return invalid("Expected a positive whole-pixel crop within the image")
        end
        return record("image",{texture=asset.path,bounds=bounds,
            tint=tint or rgba(255,255,255),source=source},4,0,asset)
    end)
    local function prepareText(text,options)
        if R.config.layout then
            if #text>512 then return R.fail("LIMIT","Text exceeds 512 bytes") end
            if options and options.font then return R.fail("UNSUPPORTED") end
        end
        if #text > 2048 then return R.fail("LIMIT","Text exceeds 2048 bytes") end
        local start, parts = 1, {}
        for i=1,#text do
            local b = text:byte(i)
            if b==13 and text:byte(i+1)==10 then
                parts[#parts+1] = text:sub(start,i-1)
                start = i+1
            elseif (b<32 and b~=10) or b==127 or (b>=128 and b<160 and text:byte(i-1)==194) then
                return invalid("Unsupported control character")
            end
        end
        if start>1 then text = table.concat(parts)..text:sub(start) end
        if R.config.singleLine then
            if #text>79 then return R.fail("LIMIT","Text exceeds 79 bytes") end
            for i=1,#text do if text:byte(i)==10 then return R.fail("UNSUPPORTED") end end
            if options then
                for k in pairs(options) do if k~="size" then return R.fail("UNSUPPORTED") end end
            end
        end
        local style = R.copy(options or {})
        style.size = style.size or 24
        style.lineHeight = style.lineHeight or 1.25*style.size
        style.align,style.overflow = style.align or "left",style.overflow or "clip"
        local maxLines = R.config.layout and 8 or 32
        style.maxLines = style.maxLines or maxLines
        if style.size < 4 or style.size > 256 or style.maxLines < 1 or style.maxLines > maxLines
            or style.lineHeight < style.size or style.lineHeight > 4*style.size
            or (style.maxWidth and style.maxWidth <= 0) then
            return invalid("Invalid text size, line height or limits")
        end
        local asset
        if style.font then
            asset = R.get(style.font,"FontRef")
            if not asset then return R.fail("STALE_HANDLE","Font is no longer live") end
            style.font = asset.path
        end
        if R.config.compactHud and not R.config.layout then
            return {text=text,style=style,metrics={glyphs=utf8.len(text)}}
        end
        local metrics,lines = layoutText(text,style,R.config.layout)
        if R.config.layout then
            for _,line in ipairs(lines) do
                if #line.text>79 then return R.fail("LIMIT","Line exceeds 79 UTF-8 bytes") end
            end
        end
        return {text=text,style=style,metrics=metrics,lines=lines},nil,asset
    end
    R.define("Font.measure",function(text,style)
        if measures >= limits.measurements then return R.fail("LIMIT","Measurement budget exceeded") end
        local layout,err = prepareText(text,style)
        if err then return nil,err end
        measures = measures+1
        return layout.metrics
    end)
    -- One layout may occupy several shared slots. Check every line before the
    -- first submission and emit the same left-anchored labels on both hosts.
    local function labels(layout,position,color)
        local count,style=0,layout.style
        for _,line in ipairs(layout.lines) do
            if line.glyphs>0 then
                if not inRange(position.x+line.x,position.y+line.y,0,0) then
                    return invalid("Line outside canvas range")
                end
                count=count+1
            end
        end
        if not fits(count,0) or used.glyphs+layout.metrics.glyphs>limits.glyphs then
            return reject(count,0,layout.metrics.glyphs)
        end
        for _,line in ipairs(layout.lines) do
            if line.glyphs>0 then
                local item={text=line.text,color=color,position=vec(position.x+line.x,position.y+line.y),
                    style={size=style.size,align=style.align,overflow="clip",maxLines=1,lineHeight=style.lineHeight}}
                if R.config.compactHud and style.align~="left" then
                    item.boxWidth=line.width
                    item.anchor=style.align=="center" and 1 or 2
                end
                if not R.config.compactHud then
                    item.metrics={width=line.width,height=style.lineHeight,baseline=layout.metrics.baseline,
                        lines=1,glyphs=line.glyphs,truncated=false}
                    item.lines={{text=line.text,x=0,y=0,width=line.width,glyphs=line.glyphs}}
                end
                record("text",item,0,line.glyphs,nil,line.width)
            end
        end
    end
    R.define("Draw.text",function(text,position,color,style)
        if state.rotation then return R.fail("UNSUPPORTED","Restore the unrotated transform before drawing text") end
        local layout,err,asset = prepareText(text,style)
        if err then return nil,err end
        if R.config.canvas then
            local size=layout.style.size*state.scale
            if size<4 or size>256 or not inRange(position.x,position.y,0,0) then
                return invalid("Transformed text outside canvas range")
            end
        end
        if R.config.layout then return labels(layout,position,color) end
        layout.position,layout.color = position,color
        return record("text",layout,0,layout.metrics.glyphs,asset)
    end)
    if R.config.noticeDraw then R.config.noticeDraw(R,reset,cells) end
end

local labels = {
    cross="Cross", circle="Circle", square="Square", triangle="Triangle",
    dpadUp="D-pad Up",dpadRight="D-pad Right",dpadDown="D-pad Down",dpadLeft="D-pad Left",
    l1="L1",r1="R1",l2="L2",r2="R2",l3="L3",r3="R3",touchpad="Touchpad"
}
-- Simulated instances sharing the same owners table dispatch one tick each
-- per sample. Keep the route stable even if a callback releases it early.
local groups=setmetatable and setmetatable({},{__mode="k"})
local function simulatedFocus(R)
    local owners=R.config.owners
    local group=groups[owners]
    if not group then group={} groups[owners]=group end
    local id={}
    R.hook("beforeTick",function()
        if R.time~=group.time or group.seen[id] then
            group.time,group.seen,group.route=R.time,{},group.owner
        end
        group.seen[id]=true
        R.snapshot.focusTaken=group.route~=nil and group.route~=id
    end)
    return function(mode)
        if mode==1 and not group.owner and (not group.route or group.route==id) then
            group.owner=id
            return true
        elseif mode==2 then return group.owner==id and group.route==id
        elseif mode==0 and group.owner==id then group.owner=nil return true end
        return false
    end
end
local function installInput(R)
    local route=R.config.focusRoute
    if not route and R.config.simulated and groups then route=simulatedFocus(R) end
    local routed, focus, lease = false,false,nil
    -- Fixed menu clicks only. No sound names or free-running playback.
    local clicks={dpadUp=3,dpadDown=3,cross=4,circle=5,dpadLeft=6,dpadRight=6}
    local sounds,lastClick=false,nil
    local function feedback(button,hit)
        if hit and focus and sounds and clicks[button] and lastClick~=R.time then
            lastClick=R.time
            route(clicks[button])
        end
        return hit
    end
    local samples, sticks, triggers = {},{},{}
    local function disconnect()
        if lease then R.release(lease) end
        routed,focus,samples = false,false,{}
    end
    local function controller()
        local input = R.snapshot.input
        if type(input) == "table" then return input end
        return {}
    end
    local function connected()
        return R.grants["input.read"] and controller().available ~= false
    end
    R.hook("grants",function()
        if not R.grants["input.read"] then disconnect()
        elseif not R.grants["input.focus"] and lease then R.release(lease) end
    end)
    R.hook("suspend",disconnect)
    R.hook("stop",disconnect)
    R.hook("beforeTick",function()
        if R.snapshot.inputReset or not connected() or (lease and route and not route(2)) then
            disconnect()
        end
    end)
    local function axis(value)
        if not R.finite(value) then return 0 end
        return min(1,max(-1,value))
    end
    R.hook("tick",function()
        local input = controller()
        focus = lease ~= nil and R.active(lease)
        local taken = R.snapshot.focusTaken or R.config.owners["input.focus"]
        if not connected() or (taken and not focus) then
            routed,samples = false,{}
            return
        end
        local buttons = type(input.buttons) == "table" and input.buttons or {}
        for _, name in ipairs({"left","right"}) do
            local raw = type(input[name]) == "table" and input[name] or {}
            sticks[name] = vec(axis(raw.x),axis(raw.y))
        end
        for name in pairs(labels) do
            local previous = samples[name] or {}
            local raw = buttons[name] == true
            if name == "l2" or name == "r2" then
                local value = input[name]
                if value == nil then value = raw and 1 or 0 end
                triggers[name] = max(0,axis(value))
                raw = triggers[name] >= 0.55 or (previous.raw == true and triggers[name] > 0.45)
            end
            -- Suppress a physically held button at first connection or reroute.
            local blocked = raw and (not routed or previous.blocked == true)
            local held = raw and not blocked
            local started = held and previous.held and previous.started or R.time
            previous.pressed = held and not previous.held
            previous.released = not held and previous.held == true
            previous.last,previous.elapsed = previous.elapsed or 0,floor(R.time-started)
            previous.raw,previous.blocked,previous.held,previous.started = raw,blocked,held,started
            samples[name] = previous
        end
        routed = true
    end)
    R.define("Input.available",function() return routed end)
    R.define("Input.label",function(button) return labels[button] end)
    for _,field in ipairs({"held","pressed","released"}) do
        R.define("Input."..field,function(button,whileUp)
            -- A held button is suppressed on first routing. It is still physically down.
            if field=="released" and whileUp then return routed and not samples[button].raw end
            local hit=routed and samples[button][field] or false
            if field=="pressed" then return feedback(button,hit) end
            return hit
        end)
    end
    R.define("Input.heldMs",function(button)
        return routed and samples[button].elapsed or 0
    end)
    R.define("Input.repeatPressed",function(button,delay,interval)
        delay,interval = delay or 350,interval or 90
        if delay < 100 or delay > 2000 or interval < 33 or interval > 1000 then
            return R.fail("INVALID_ARGUMENT","Invalid repeat delay or interval")
        end
        if not routed then return false end
        local s = samples[button]
        return feedback(button,s.pressed or (s.held and s.elapsed >= delay
            and floor((s.elapsed-delay)/interval) > floor((s.last-delay)/interval)))
    end)
    R.define("Input.stick",function(stick,deadZone)
        deadZone = deadZone or 0.15
        if deadZone < 0 or deadZone > 0.95 then return R.fail("INVALID_ARGUMENT","Dead zone outside 0..0.95") end
        if not routed then return vec(0,0) end
        local s = sticks[stick]
        local length = math.sqrt(s.x*s.x+s.y*s.y)
        if length <= deadZone then return vec(0,0) end
        local scale = (min(length,1)-deadZone)/((1-deadZone)*length)
        return vec(s.x*scale,s.y*scale)
    end)
    R.define("Input.trigger",function(trigger) return routed and triggers[trigger] or 0 end)
    R.define("Input.focused",function() return focus and lease~=nil and R.active(lease) end)
    R.define("Input.focus",function(options)
        if not connected() and not R.snapshot.focusTaken then return R.fail("NOT_READY","Controller unavailable") end
        -- Reserve now, confirm on the next sample. A losing request never
        -- releases a winner, even if both requests came from the same mod.
        local play=options and options.sounds==true or false
        local capture=options and options.capture==true or false
        local reserved=route and route(1,capture,play)
        local function drop()
            if reserved then route(0) reserved=false end
        end
        local task,err=R.task(function()
            if not reserved then return R.fail("CONFLICT") end
            if R.snapshot.inputReset then return R.fail("CANCELLED") end
            if not connected() then return R.fail("NOT_READY","Controller unavailable") end
            if not route(2) then return R.fail("CANCELLED") end
            local granted,err = R.lease("input.focus",function() lease=nil sounds=false drop() end)
            if granted then lease = granted sounds=play end
            return granted,err
        end,drop)
        if not task then drop() end
        return task,err
    end)
end

return function(R)
    installPure(R)
    installAssets(R,R.config.limits.draw)
    installGraphics(R,R.config.limits.draw)
    installInput(R)
end

end)()
local installStory=(function() -- story.lua
-- Story profile for an external host. Install before gameplay.lua, in place of sim_world.
-- The host owns the action queue, confirmation, cross-mod arbitration and final rollback.
-- Only the public dispatcher sees the read functions and prepared job closures.
return function(R)
    local host=R.config.story
    if R.config.simulated or type(host)~="table" then return end
    local reads,commands={},{}
    local registry=R.config.registry
    local function read(name,fn)
        if registry[name] then reads[name]=fn end
    end
    local function whole(n)
        return R.finite(n) and n>=0 and n<=9007199254740991 and n%1==0
    end
    local function positive(n) return whole(n) and n>0 end
    local function absent() return R.fail("NOT_READY") end
    local function stale() return R.fail("STALE_HANDLE") end
    local function alive()
        local s=R.snapshot
        return positive(s.ped) and R.finite(s.health) and s.health>0
    end
    local function marker()
        local s=R.snapshot
        if s.waypointX==nil and s.waypointY==nil then return nil end
        if not R.finite(s.waypointX) or not R.finite(s.waypointY) then return absent() end
        return {x=s.waypointX,y=s.waypointY,z=0}
    end

    local ped,vehicle,pedId,vehicleId
    local held={}
    local function observe()
        local s=R.snapshot
        local nextPed=positive(s.ped) and s.ped or nil
        local nextVehicle=nextPed and positive(s.vehicle) and s.vehicle or nil
        if pedId~=nextPed or not alive() then
            for i=#held,1,-1 do R.release(held[i]) end
        end
        -- A seat reference cannot survive a character replacement, an exit or a gap
        -- in observation, even if a later snapshot reuses the same host number.
        if pedId~=nextPed or vehicleId~=nextVehicle then
            if vehicle then R.invalidate(vehicle) end
            vehicleId=nextVehicle
            vehicle=vehicleId and R.handle("VehicleRef",{}) or nil
        end
        if pedId~=nextPed then
            if ped then R.invalidate(ped) end
            pedId=nextPed
            ped=pedId and R.handle("PedRef",{}) or nil
        end
    end
    R.hook("beforeTick",observe)
    R.hook("suspend",observe) -- the core clears its snapshot before this hook

    read("Player.ped",function() return ped end)
    if R.config.motion then
        read("Animation.current",function(h,layer)
            if h~=ped then return stale() end
            if not alive() or R.snapshot.vehicle~=0 then return nil end
            return R.config.motion(R.snapshot.animation,layer)
        end)
    end
    read("Player.vehicle",function() return vehicle end)
    read("Player.position",function()
        if not ped then return nil end
        local s=R.snapshot
        if not (R.finite(s.x) and R.finite(s.y) and R.finite(s.z)) then return absent() end
        return {x=s.x,y=s.y,z=s.z}
    end)
    read("Vehicle.speed",function(h)
        if h~=vehicle then return stale() end
        local value=R.snapshot.speed
        if not R.finite(value) or value<0 then return absent() end
        return value
    end)
    read("World.waypoint",marker)
    read("World.clock",function()
        local s=R.snapshot
        if not (whole(s.hour) and s.hour<24 and whole(s.minute) and s.minute<60 and whole(s.second) and s.second<60) then
            return absent()
        end
        return {hour=s.hour,minute=s.minute,second=s.second}
    end)

    -- Only public errors cross the boundary. Never relay an arbitrary host diagnostic.
    local codes={
        INVALID_ARGUMENT=true,WRONG_PHASE=true,UNSUPPORTED=true,DENIED=true,NOT_READY=true,
        STALE_HANDLE=true,NOT_FOUND=true,NOT_OWNED=true,LIMIT=true,BUSY=true,
        CANCELLED=true,TIMEOUT=true,CONFLICT=true,IO=true,INTERNAL=true
    }
    local function failed(code)
        return R.fail(codes[code] and code or "INTERNAL")
    end
    -- Map hosts reserve capacity on submission. Only confirmed markers get leases.
    -- The seat reference expires on exit, while an accepted track follows the car.
    if type(host.map)=="function" then
        local map=host.map
        local markers={}
        local entity,seat
        local function observeMap()
            local ready=alive()
            if entity and (not ready or seat~=vehicle) then
                R.invalidate(entity)
                entity,seat=nil,nil
            end
            for token,item in pairs(markers) do
                if not ready or item.actor~=ped or not map("alive",item.id) then R.release(token) end
            end
        end
        R.hook("beforeTick",observeMap)
        R.hook("suspend",observeMap)
        read("Vehicle.entity",function(h)
            if h~=vehicle then return stale() end
            if not alive() then return absent() end
            if not entity then entity,seat=R.handle("EntityRef",{}),vehicle end
            return entity
        end)

        local function own(id,tracked)
            local token,err
            local item={id=id,actor=ped,tracked=tracked}
            token,err=R.lease("story.blip."..R.config.id.."."..id,function()
                -- A release can race an unconfirmed move or style change.
                if item.cancel then item.cancel() end
                markers[token]=nil
                map("release",id)
            end)
            if not token then
                map("release",id)
                return nil,err
            end
            markers[token]=item
            return token
        end

        local function styleError(style)
            if style.sprite and host.sprites==false then return "UNSUPPORTED" end
            local label,scale=style.label,style.scale or 1
            if #label==0 or utf8.len(label)>48 or scale<0.5 or scale>2 then return "INVALID_ARGUMENT" end
            local unsupported=style.nearbyOnly or style.color.a~=255
            for i=1,#label do
                local b=string.byte(label,i)
                if b<32 or b==127 or (b>=128 and b<160 and string.byte(label,i-1)==194) then
                    return "INVALID_ARGUMENT"
                end
                if b>=126 or b==60 or b==62 then unsupported=true end
            end
            if unsupported then return "UNSUPPORTED" end
        end
        local function prepare(op,args)
            if not alive() then return absent() end
            local target,point,style,item=0
            if op=="place" then
                point,style=args[1],args[2]
            elseif op=="track" then
                if not entity or args[1]~=entity then return stale() end
                target,style=vehicleId,args[2]
            else
                if not R.active(args[1]) then return stale() end
                item=markers[args[1]]
                if not item then return R.fail("INVALID_ARGUMENT") end
                if item.cancel then return R.fail("BUSY") end
                target=item.id
                if op=="move" then
                    if item.tracked then return R.fail("UNSUPPORTED") end
                    point=args[2]
                else
                    style=args[2]
                end
            end
            local x,y,z=0,0,0
            if point then
                x,y,z=point.x,point.y,point.z
                if x < -100000 or x>100000 or y < -100000 or y>100000 or z < -10000 or z>10000 then
                    return R.fail("INVALID_ARGUMENT")
                end
            end
            local id,err
            if style then
                local code=styleError(style)
                if code then return R.fail(code) end
                local c=style.color
                id,err=map(op,target,x,y,z,style.sprite or style.icon,style.label,c.r,c.g,c.b,style.scale or 1)
            else
                id,err=map(op,target,x,y,z)
            end
            if not positive(id) then return failed(err) end

            local actor,waiting=ped,true
            local function detach()
                waiting=false
                if item then item.cancel=nil end
            end
            local function cancel()
                if not waiting then return end
                detach()
                map("cancel",id)
            end
            if item then item.cancel=cancel end
            local function poll()
                if not waiting or actor~=ped then return stale() end
                if not alive() then return absent() end
                local done,reason=map("poll",id)
                if done==nil and reason==nil then return nil end
                detach() -- A terminal reply already committed or rolled back this change.
                if done~=true or reason~=nil then return failed(reason) end
                if item then return true end
                return own(id,op=="track")
            end
            return {poll=poll,cancel=cancel,timeoutMs=5000}
        end
        for _,op in ipairs({"place","track","move","restyle"}) do
            local name="Blip."..op
            if registry[name] then commands[name]=function(args) return prepare(op,args) end end
        end
    end

    local function grant(name,id)
        local token,err
        token,err=R.lease("story."..name,function()
            for i=#held,1,-1 do
                if held[i]==token then table.remove(held,i) break end
            end
            host.release(id)
        end)
        if not token then
            -- The host accepted the change, but this VM has no capacity to own it.
            host.release(id)
            return nil,err
        end
        held[#held+1]=token
        return token
    end
    local checkSeat=R.config.installStatus and registry["Player.seat"]
    local function driving(s)
        return s.driver==true and (not checkSeat or s.seat==0)
    end
    local function action(name,lease)
        if not registry[name] or type(host.submit)~="function" or type(host.poll)~="function"
            or type(host.cancel)~="function" or (lease and type(host.release)~="function") then return end
        local move=name=="Player.teleportToWaypoint"
        local repair=name=="Vehicle.repair"
        commands[name]=function(args)
            local number
            if name=="Player.heal" and args[1]~=nil then return R.fail("UNSUPPORTED") end
            if name=="World.slowMotion" then
                number=args[1]
                if number<0.05 or number>1 then return R.fail("INVALID_ARGUMENT") end
            elseif name=="World.advance" then
                number=args[1]
                if not positive(number) or number>86400 then return R.fail("INVALID_ARGUMENT") end
            end
            if not alive() then return absent() end
            if (repair or move) and not whole(R.snapshot.vehicle) then return absent() end
            if repair and args[1]~=vehicle then return stale() end
            if repair and not driving(R.snapshot) then return R.fail("NOT_OWNED") end
            if move and vehicle and not driving(R.snapshot) then return R.fail("DENIED") end
            local dest
            if move then
                local err
                dest,err=marker()
                if err then return nil,err end
                if not dest then return R.fail("NOT_FOUND") end
            end
            local actor,car=ped,vehicle
            local id
            local function cancel()
                if id then
                    local request=id
                    id=nil
                    host.cancel(request)
                end
            end
            local function poll()
                if actor~=ped then return stale() end
                if not alive() then return absent() end
                local s=R.snapshot
                if repair or move then
                    if not whole(s.vehicle) then return absent() end
                    if car~=vehicle then return stale() end
                    if car and not driving(s) then return R.fail(repair and "NOT_OWNED" or "CONFLICT") end
                end
                local missing=false
                if dest then
                    local current,err=marker()
                    if err then return nil,err end
                    if not current then
                        -- The map can clear the marker on arrival before the position
                        -- sample catches up. Only the host can confirm an accepted move.
                        if not id then return R.fail("CONFLICT") end
                        missing=true
                    elseif current.x~=dest.x or current.y~=dest.y then
                        return R.fail("CONFLICT")
                    end
                end
                if not id then
                    local request,err=host.submit(name,number)
                    if not positive(request) then return failed(err) end
                    id=request
                    return nil
                end
                local done,err=host.poll(id)
                if done==nil and err==nil then
                    if missing then return R.fail("CONFLICT") end
                    return nil
                end
                local request=id
                id=nil -- terminal host reply, never cancel or resubmit this request
                if done~=true or err~=nil then return failed(err) end
                if lease then return grant(name,request) end
                return true
            end
            return {poll=poll,cancel=cancel,timeoutMs=move and 2500 or 5000}
        end
    end
    action("Player.teleportToWaypoint",false)
    action("Vehicle.repair",false)
    action("Player.heal",false)
    action("Player.invincible",true)
    action("Player.suppressRagdoll",true)
    action("World.slowMotion",true)
    if R.config.advanceClock and host.advanceClock==true then action("World.advance",false) end
    if R.config.pursuit and type(host.pursuit)=="function" then
        host.pursuit(R,commands)
    end
    R.gameplay={reads=reads,commands=commands}
end


end)()
local gameplay=(function() -- gameplay.lua
-- Shared typed gameplay dispatch. A host installs a private R.gameplay adapter before this
-- chunk. No adapter means no advertised gameplay operations. All names still go through
-- R.define for contract validation, phase checks, support discovery and grant enforcement.
return function(R)
    local adapter = R.gameplay
    if not adapter then return end
    if R.config.installStatus then R.config.installStatus(R,adapter.reads) end
    if R.config.installNotices then R.config.installNotices(R,adapter.commands) end
    for name, observe in pairs(adapter.reads) do
        R.define(name, function(...)
            local value, err = observe(...)
            if err then return nil,err end
            return R.copy(value),nil
        end)
    end
    for name, prepare in pairs(adapter.commands) do
        R.define(name, function(...)
            -- prepare may inspect the stable snapshot and reserve capacity. Only poll can
            -- commit. On acceptance core owns cancellation, including timeout and stop.
            local job, err = prepare(R.copy({...}))
            if not job then return nil,err end
            local task, rejected = R.task(job.poll, job.cancel, job.timeoutMs)
            if not task then
                if job.cancel then job.cancel() end
                return nil,rejected
            end
            return task,nil
        end)
    end
end


end)()
local config={["registry"]={["Animation.current"]={["phases"]={"tick","draw"},["permissions"]={"animation.read"},["params"]={"PedRef","AnimationLayer"}},["Blip.move"]={["phases"]={"tick"},["permissions"]={"blip.write"},["params"]={"Lease","Vec3"}},["Blip.place"]={["phases"]={"tick"},["permissions"]={"blip.write"},["params"]={"Vec3","BlipStyle"}},["Blip.restyle"]={["phases"]={"tick"},["permissions"]={"blip.write"},["params"]={"Lease","BlipStyle"}},["Blip.track"]={["phases"]={"tick"},["permissions"]={"blip.write"},["params"]={"EntityRef","BlipStyle"}},["Catalog.browse"]={["phases"]={"start","tick"},["permissions"]={},["params"]={"AssetKind","string?","string?"}},["Catalog.find"]={["phases"]={"start","tick"},["permissions"]={},["params"]={"AssetKind","string"}},["Color.hex"]={["phases"]={"start","tick","draw","stop"},["permissions"]={},["params"]={"string"}},["Color.lerp"]={["phases"]={"start","tick","draw","stop"},["permissions"]={},["params"]={"Color","Color","number"}},["Color.rgba"]={["phases"]={"start","tick","draw","stop"},["permissions"]={},["params"]={"integer","integer","integer","integer?"}},["Color.withAlpha"]={["phases"]={"start","tick","draw","stop"},["permissions"]={},["params"]={"Color","integer"}},["Debug.log"]={["phases"]={"start","tick","draw","stop"},["permissions"]={},["params"]={"string"}},["Debug.warn"]={["phases"]={"start","tick","draw","stop"},["permissions"]={},["params"]={"string"}},["Draw.arc"]={["phases"]={"draw"},["permissions"]={"graphics.draw"},["params"]={"Vec2","number","number","number","Color","number?"}},["Draw.blip"]={["phases"]={"draw"},["permissions"]={"graphics.draw"},["params"]={"string","Vec2","number"}},["Draw.button"]={["phases"]={"draw"},["permissions"]={"graphics.draw"},["params"]={"PadButton","Vec2","number"}},["Draw.circle"]={["phases"]={"draw"},["permissions"]={"graphics.draw"},["params"]={"Vec2","number","Color"}},["Draw.clip"]={["phases"]={"draw"},["permissions"]={"graphics.draw"},["params"]={"Rect"}},["Draw.gradient"]={["phases"]={"draw"},["permissions"]={"graphics.draw"},["params"]={"Rect","Color","Color","GradientAxis?"}},["Draw.image"]={["phases"]={"draw"},["permissions"]={"graphics.draw"},["params"]={"TextureRef","Rect","Color?","Rect?"}},["Draw.layer"]={["phases"]={"draw"},["permissions"]={"graphics.draw"},["params"]={"integer"}},["Draw.line"]={["phases"]={"draw"},["permissions"]={"graphics.draw"},["params"]={"Vec2","Vec2","Color","number?"}},["Draw.opacity"]={["phases"]={"draw"},["permissions"]={"graphics.draw"},["params"]={"number"}},["Draw.outline"]={["phases"]={"draw"},["permissions"]={"graphics.draw"},["params"]={"Rect","Color","number?","number?"}},["Draw.polygon"]={["phases"]={"draw"},["permissions"]={"graphics.draw"},["params"]={"Vec2[]","Color"}},["Draw.polyline"]={["phases"]={"draw"},["permissions"]={"graphics.draw"},["params"]={"Vec2[]","Color","number?","boolean?"}},["Draw.pop"]={["phases"]={"draw"},["permissions"]={"graphics.draw"},["params"]={}},["Draw.push"]={["phases"]={"draw"},["permissions"]={"graphics.draw"},["params"]={}},["Draw.rect"]={["phases"]={"draw"},["permissions"]={"graphics.draw"},["params"]={"Rect","Color","number?"}},["Draw.rotate"]={["phases"]={"draw"},["permissions"]={"graphics.draw"},["params"]={"number","Vec2?"}},["Draw.scale"]={["phases"]={"draw"},["permissions"]={"graphics.draw"},["params"]={"number","Vec2?"}},["Draw.text"]={["phases"]={"draw"},["permissions"]={"graphics.draw"},["params"]={"string","Vec2","Color","TextStyle?"}},["Draw.translate"]={["phases"]={"draw"},["permissions"]={"graphics.draw"},["params"]={"Vec2"}},["Entity.asPed"]={["phases"]={"tick","draw"},["permissions"]={"entity.read"},["params"]={"EntityRef"}},["Entity.asVehicle"]={["phases"]={"tick","draw"},["permissions"]={"entity.read"},["params"]={"EntityRef"}},["Entity.exists"]={["phases"]={"tick","draw"},["permissions"]={"entity.read"},["params"]={"EntityRef"}},["Entity.kind"]={["phases"]={"tick","draw"},["permissions"]={"entity.read"},["params"]={"EntityRef"}},["Entity.same"]={["phases"]={"tick","draw"},["permissions"]={"entity.read"},["params"]={"EntityRef","EntityRef"}},["Events.off"]={["phases"]={"start","tick","stop"},["permissions"]={},["params"]={"Subscription"}},["Events.onDraw"]={["phases"]={"start"},["permissions"]={},["params"]={"DrawHandler"}},["Events.onStart"]={["phases"]={"start"},["permissions"]={},["params"]={"StartHandler"}},["Events.onStop"]={["phases"]={"start"},["permissions"]={},["params"]={"StopHandler"}},["Events.onTick"]={["phases"]={"start"},["permissions"]={},["params"]={"TickHandler"}},["Font.measure"]={["phases"]={"tick","draw"},["permissions"]={"graphics.draw"},["params"]={"string","TextStyle?"}},["Graphics.safeArea"]={["phases"]={"tick","draw"},["permissions"]={"graphics.draw"},["params"]={}},["Graphics.usage"]={["phases"]={"draw"},["permissions"]={"graphics.draw"},["params"]={}},["Graphics.viewport"]={["phases"]={"tick","draw"},["permissions"]={"graphics.draw"},["params"]={}},["HUD.notify"]={["phases"]={"tick"},["permissions"]={"hud.notify","graphics.draw"},["params"]={"string","NoticeTone?","integer?"}},["HUD.prompt"]={["phases"]={"tick"},["permissions"]={"hud.notify","graphics.draw"},["params"]={"string"}},["HUD.updatePrompt"]={["phases"]={"tick"},["permissions"]={"hud.notify","graphics.draw"},["params"]={"Lease","string"}},["Input.available"]={["phases"]={"tick"},["permissions"]={"input.read"},["params"]={}},["Input.focus"]={["phases"]={"tick"},["permissions"]={"input.focus","input.read"},["params"]={"FocusOptions?"}},["Input.focused"]={["phases"]={"tick"},["permissions"]={"input.focus"},["params"]={}},["Input.held"]={["phases"]={"tick"},["permissions"]={"input.read"},["params"]={"PadButton"}},["Input.heldMs"]={["phases"]={"tick"},["permissions"]={"input.read"},["params"]={"PadButton"}},["Input.label"]={["phases"]={"start","tick","draw"},["permissions"]={"input.read"},["params"]={"PadButton"}},["Input.pressed"]={["phases"]={"tick"},["permissions"]={"input.read"},["params"]={"PadButton"}},["Input.released"]={["phases"]={"tick"},["permissions"]={"input.read"},["params"]={"PadButton","boolean?"}},["Input.repeatPressed"]={["phases"]={"tick"},["permissions"]={"input.read"},["params"]={"PadButton","integer?","integer?"}},["Input.stick"]={["phases"]={"tick"},["permissions"]={"input.read"},["params"]={"PadStick","number?"}},["Input.trigger"]={["phases"]={"tick"},["permissions"]={"input.read"},["params"]={"PadTrigger"}},["Layout.contains"]={["phases"]={"start","tick","draw","stop"},["permissions"]={},["params"]={"Rect","Vec2"}},["Layout.fit"]={["phases"]={"start","tick","draw","stop"},["permissions"]={},["params"]={"Rect","number"}},["Layout.inset"]={["phases"]={"start","tick","draw","stop"},["permissions"]={},["params"]={"Rect","number","number?"}},["Layout.intersect"]={["phases"]={"start","tick","draw","stop"},["permissions"]={},["params"]={"Rect","Rect"}},["Layout.point"]={["phases"]={"start","tick","draw","stop"},["permissions"]={},["params"]={"Rect","number","number"}},["Lease.active"]={["phases"]={"tick","draw"},["permissions"]={},["params"]={"Lease","string?"}},["Lease.release"]={["phases"]={"tick","stop"},["permissions"]={},["params"]={"Lease","string?"}},["Math.clamp"]={["phases"]={"start","tick","draw"},["permissions"]={},["params"]={"number","number","number"}},["Math.distance"]={["phases"]={"start","tick","draw"},["permissions"]={},["params"]={"Vec3","Vec3"}},["Math.dot"]={["phases"]={"start","tick","draw"},["permissions"]={},["params"]={"Vec3","Vec3"}},["Math.lerp"]={["phases"]={"start","tick","draw"},["permissions"]={},["params"]={"number","number","number"}},["Math.normalize"]={["phases"]={"start","tick","draw"},["permissions"]={},["params"]={"Vec3"}},["Math.rect"]={["phases"]={"start","tick","draw"},["permissions"]={},["params"]={"number","number","number","number"}},["Math.vec2"]={["phases"]={"start","tick","draw"},["permissions"]={},["params"]={"number","number"}},["Math.vec3"]={["phases"]={"start","tick","draw"},["permissions"]={},["params"]={"number","number","number"}},["Native.aliases"]={["phases"]={"start","tick"},["permissions"]={},["params"]={"string"}},["Native.describe"]={["phases"]={"start","tick"},["permissions"]={},["params"]={"string"}},["Ped.entity"]={["phases"]={"tick","draw"},["permissions"]={"ped.read"},["params"]={"PedRef"}},["Ped.isRagdoll"]={["phases"]={"tick","draw"},["permissions"]={"ped.read"},["params"]={"PedRef"}},["Ped.seat"]={["phases"]={"tick","draw"},["permissions"]={"ped.read"},["params"]={"PedRef"}},["Ped.vehicle"]={["phases"]={"tick","draw"},["permissions"]={"ped.read"},["params"]={"PedRef"}},["Ped.vitals"]={["phases"]={"tick","draw"},["permissions"]={"ped.read"},["params"]={"PedRef"}},["Player.heal"]={["phases"]={"tick"},["permissions"]={"player.health"},["params"]={"integer?"}},["Player.invincible"]={["phases"]={"tick"},["permissions"]={"player.protect"},["params"]={}},["Player.ped"]={["phases"]={"tick","draw"},["permissions"]={"player.read"},["params"]={}},["Player.position"]={["phases"]={"tick","draw"},["permissions"]={"player.read"},["params"]={}},["Player.pursuit"]={["phases"]={"tick","draw"},["permissions"]={"player.read"},["params"]={}},["Player.seat"]={["phases"]={"tick","draw"},["permissions"]={"player.read"},["params"]={}},["Player.suppressRagdoll"]={["phases"]={"tick"},["permissions"]={"player.protect"},["params"]={}},["Player.teleportToWaypoint"]={["phases"]={"tick"},["permissions"]={"player.teleport"},["params"]={}},["Player.vehicle"]={["phases"]={"tick","draw"},["permissions"]={"player.read"},["params"]={}},["Player.vitals"]={["phases"]={"tick","draw"},["permissions"]={"player.read"},["params"]={}},["SDK.has"]={["phases"]={"start","tick","draw"},["permissions"]={},["params"]={"string"}},["SDK.language"]={["phases"]={"start","tick","draw"},["permissions"]={},["params"]={}},["SDK.modId"]={["phases"]={"start","tick","draw","stop"},["permissions"]={},["params"]={}},["SDK.supports"]={["phases"]={"start","tick","draw"},["permissions"]={},["params"]={"string"}},["SDK.version"]={["phases"]={"start","tick","draw","stop"},["permissions"]={},["params"]={}},["Storage.get"]={["phases"]={"start","tick"},["permissions"]={"storage.read"},["params"]={"string"}},["Storage.keys"]={["phases"]={"start","tick"},["permissions"]={"storage.read"},["params"]={}},["Storage.remove"]={["phases"]={"tick"},["permissions"]={"storage.write"},["params"]={"string"}},["Storage.set"]={["phases"]={"tick"},["permissions"]={"storage.write"},["params"]={"string","Json"}},["Task.cancel"]={["phases"]={"tick","stop"},["permissions"]={},["params"]={"Task<T>"}},["Task.result"]={["phases"]={"tick"},["permissions"]={},["params"]={"Task<T>"}},["Task.status"]={["phases"]={"tick"},["permissions"]={},["params"]={"Task<T>"}},["Texture.load"]={["phases"]={"start","tick"},["permissions"]={"graphics.assets"},["params"]={"string"}},["Texture.release"]={["phases"]={"start","tick","stop"},["permissions"]={"graphics.assets"},["params"]={"TextureRef"}},["Texture.size"]={["phases"]={"start","tick","draw"},["permissions"]={"graphics.assets"},["params"]={"TextureRef"}},["Timer.after"]={["phases"]={"start","tick"},["permissions"]={},["params"]={"integer","TimerHandler"}},["Timer.every"]={["phases"]={"start","tick"},["permissions"]={},["params"]={"integer","TimerHandler"}},["Timer.now"]={["phases"]={"start","tick","draw","stop"},["permissions"]={},["params"]={}},["Vehicle.driver"]={["phases"]={"tick","draw"},["permissions"]={"vehicle.read"},["params"]={"VehicleRef"}},["Vehicle.entity"]={["phases"]={"tick","draw"},["permissions"]={"vehicle.read"},["params"]={"VehicleRef"}},["Vehicle.repair"]={["phases"]={"tick"},["permissions"]={"vehicle.repair"},["params"]={"VehicleRef"}},["Vehicle.speed"]={["phases"]={"tick","draw"},["permissions"]={"vehicle.read"},["params"]={"VehicleRef"}},["World.advance"]={["phases"]={"tick"},["permissions"]={"world.time"},["params"]={"integer"}},["World.clock"]={["phases"]={"tick","draw"},["permissions"]={"world.read"},["params"]={}},["World.slowMotion"]={["phases"]={"tick"},["permissions"]={"world.time"},["params"]={"number"}},["World.waypoint"]={["phases"]={"tick","draw"},["permissions"]={"world.read"},["params"]={}}},["types"]={["VehicleRef"]={["kind"]="handle"},["TimerHandler"]={["kind"]="callback"},["TextureRef"]={["kind"]="handle"},["Task"]={["kind"]="handle"},["PedRef"]={["kind"]="handle"},["Vec3"]={["kind"]="record",["fields"]={["x"]="number",["y"]="number",["z"]="number"}},["Lease"]={["kind"]="handle"},["Rect"]={["kind"]="record",["fields"]={["x"]="number",["y"]="number",["width"]="number",["height"]="number"}},["Vec2"]={["kind"]="record",["fields"]={["x"]="number",["y"]="number"}},["PadTrigger"]={["kind"]="enum",["values"]={"l2","r2"}},["PadStick"]={["kind"]="enum",["values"]={"left","right"}},["PadButton"]={["kind"]="enum",["values"]={"cross","circle","square","triangle","dpadUp","dpadRight","dpadDown","dpadLeft","l1","r1","l2","r2","l3","r3","touchpad"}},["FocusOptions"]={["kind"]="record",["fields"]={["capture"]="boolean?",["sounds"]="boolean?"}},["NoticeTone"]={["kind"]="enum",["values"]={"info","success","warning"}},["TextStyle"]={["kind"]="record",["fields"]={["size"]="number?",["align"]="TextAlign?",["maxWidth"]="number?",["overflow"]="TextOverflow?",["maxLines"]="integer?",["lineHeight"]="number?"}},["TextOverflow"]={["kind"]="enum",["values"]={"clip","ellipsis","wrap"}},["TextAlign"]={["kind"]="enum",["values"]={"left","center","right"}},["TickHandler"]={["kind"]="callback"},["StopHandler"]={["kind"]="callback"},["StartHandler"]={["kind"]="callback"},["DrawHandler"]={["kind"]="callback"},["Subscription"]={["kind"]="handle"},["EntityRef"]={["kind"]="handle"},["Color"]={["kind"]="record",["fields"]={["r"]="integer",["g"]="integer",["b"]="integer",["a"]="integer"}},["GradientAxis"]={["kind"]="enum",["values"]={"horizontal","vertical"}},["AssetKind"]={["kind"]="enum",["values"]={"animation"}},["BlipStyle"]={["kind"]="record",["fields"]={["icon"]="BlipIcon",["sprite"]="string?",["label"]="string",["color"]="Color",["scale"]="number?",["nearbyOnly"]="boolean?"}},["BlipIcon"]={["kind"]="enum",["values"]={"pin","car","character","shop","flag","star","circle"}},["AnimationLayer"]={["kind"]="enum",["values"]={"fullBody"}}},["limits"]={["package"]={["manifestBytes"]=16384,["sourceFileBytes"]=131072,["sourceBytes"]=1048576,["assetFileBytes"]=4194304,["assetBytes"]=33554432,["files"]=256,["pathBytes"]=160,["segments"]=8},["script"]={["vmBytes"]=16777216,["activeTasks"]=32,["terminalTasks"]=64,["leases"]=64,["subscriptions"]=64,["timers"]=32,["commandsPerTick"]=32,["logsPerSecond"]=10,["logBytes"]=512,["tickMs"]=4,["drawMs"]=3,["startMs"]=50,["stopMs"]=10},["storage"]={["totalBytes"]=1048576,["valueBytes"]=65536,["keyBytes"]=64,["maxDepth"]=16,["keys"]=1024,["encodedValueBytes"]=131072,["encodedTotalBytes"]=2097152},["gameplay"]={["peds"]=12,["vehicles"]=8,["objects"]=48,["blips"]=24,["audioLoops"]=4,["audioOneShots"]=8,["particleLoops"]=8,["burstsPerSecond"]=8,["activeProbes"]=4,["activeSpawns"]=2,["nearbyResults"]=64,["inventoryEntries"]=128,["sharedBlips"]=48},["draw"]={["measurements"]=64,["commands"]=72,["glyphs"]=4096,["geometryPoints"]=4096,["stackDepth"]=16,["textures"]=4,["textureEdge"]=128,["textureBytes"]=16384,["fonts"]=4,["fontFileBytes"]=2097152,["assetTasks"]=4}},["blipKinds"]="1111101111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111011111111111111111111111111111111111111101111110111111111011111111111111111111110111111111111111111111111111111111111111111110111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111110111111111111111101111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111011111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111110111111111111111111111111111111111111111111111111111111111111111110011111111111111111111111111111111111111111111111111111110111111111111111111111111111111111111111111111111111111011111111111111111011111111111111111111111111111111111111101111111111011111111111110111111111111011111111111100111111110111111111111111111111111111111101111111111111111111111111111111111111111111111111111011110111111110111111100111111111111111111111111111111111111101111111111111101111111111111110111111111111111111111111111111101111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111111110111111101101111111111111111111110101111101111111111111111111111111111111111111111111111111111111111111111111111111111111111101111111111111111111111110111111111011111111111011111101111111111111111111111111011111011111111111111111111111111111110111111111111111111111011111111111111111111111111111111111111111111111111111111111111101101101111110111111111111111111101111111111111110111",["gameSymbols"]=true,["restricted"]=true,["singleLine"]=false,["hostProfile"]="symbols-v1",["textures"]=true,["layout"]=true,["canvas"]=true,["panelClip"]=true,["advanceClock"]=true,["rotation"]=true,["paths"]=true,["catalog"]={{["kind"]="animation",["id"]="dance.hands.a",["label"]="Hands up A",["tags"]={"dance","fullBody"}},{["kind"]="animation",["id"]="dance.hands.b",["label"]="Hands up B",["tags"]={"dance","fullBody"}},{["kind"]="animation",["id"]="dance.hands.fast.a",["label"]="Fast hands up A",["tags"]={"dance","fullBody"}},{["kind"]="animation",["id"]="dance.hands.fast.b",["label"]="Fast hands up B",["tags"]={"dance","fullBody"}},{["kind"]="animation",["id"]="dance.hiphop.a",["label"]="Hip hop A",["tags"]={"dance","fullBody"}},{["kind"]="animation",["id"]="dance.hiphop.b",["label"]="Hip hop B",["tags"]={"dance","fullBody"}},{["kind"]="animation",["id"]="dance.hiphop.chill.a",["label"]="Relaxed hip hop A",["tags"]={"dance","fullBody"}},{["kind"]="animation",["id"]="dance.hiphop.chill.b",["label"]="Relaxed hip hop B",["tags"]={"dance","fullBody"}},{["kind"]="animation",["id"]="dance.hiphop.comic",["label"]="Comic hip hop",["tags"]={"dance","fullBody"}},{["kind"]="animation",["id"]="dance.hiphop.slow.a",["label"]="Slow hip hop A",["tags"]={"dance","fullBody"}},{["kind"]="animation",["id"]="dance.hiphop.slow.b",["label"]="Slow hip hop B",["tags"]={"dance","fullBody"}},{["kind"]="animation",["id"]="dance.latin.a",["label"]="Latin A",["tags"]={"dance","fullBody"}},{["kind"]="animation",["id"]="dance.latin.b",["label"]="Latin B",["tags"]={"dance","fullBody"}},{["kind"]="animation",["id"]="dance.latin.chill.b",["label"]="Relaxed Latin B",["tags"]={"dance","fullBody"}},{["kind"]="animation",["id"]="dance.latin.slow.a",["label"]="Slow Latin A",["tags"]={"dance","fullBody"}},{["kind"]="animation",["id"]="dance.rock.a",["label"]="Rock A",["tags"]={"dance","fullBody"}},{["kind"]="animation",["id"]="dance.rock.b",["label"]="Rock B",["tags"]={"dance","fullBody"}},{["kind"]="animation",["id"]="dance.rock.chill.a",["label"]="Relaxed rock A",["tags"]={"dance","fullBody"}},{["kind"]="animation",["id"]="dance.rock.chill.b",["label"]="Relaxed rock B",["tags"]={"dance","fullBody"}},{["kind"]="animation",["id"]="dance.rock.fast.a",["label"]="Fast rock A",["tags"]={"dance","fullBody"}},{["kind"]="animation",["id"]="dance.rock.fast.b",["label"]="Fast rock B",["tags"]={"dance","fullBody"}},{["kind"]="animation",["id"]="dance.techno.a",["label"]="Techno A",["tags"]={"dance","fullBody"}},{["kind"]="animation",["id"]="dance.techno.b",["label"]="Techno B",["tags"]={"dance","fullBody"}},{["kind"]="animation",["id"]="dance.techno.fast.a",["label"]="Fast techno A",["tags"]={"dance","fullBody"}},{["kind"]="animation",["id"]="dance.techno.fast.b",["label"]="Fast techno B",["tags"]={"dance","fullBody"}},{["kind"]="animation",["id"]="dance.techno.rail",["label"]="Techno at the rail",["tags"]={"dance","fullBody"}},{["kind"]="animation",["id"]="dance.techno.slow.b",["label"]="Slow techno B",["tags"]={"dance","fullBody"}},{["kind"]="animation",["id"]="fitness.meditate",["label"]="Meditation",["tags"]={"fitness","fullBody"}},{["kind"]="animation",["id"]="fitness.pushups",["label"]="Push-ups",["tags"]={"fitness","fullBody"}},{["kind"]="animation",["id"]="fitness.situps",["label"]="Sit-ups",["tags"]={"fitness","fullBody"}},{["kind"]="animation",["id"]="fitness.yoga",["label"]="Yoga",["tags"]={"fitness","fullBody"}},{["kind"]="animation",["id"]="gesture.angry.a",["label"]="Angry A",["tags"]={"gesture","fullBody"}},{["kind"]="animation",["id"]="gesture.angry.b",["label"]="Angry B",["tags"]={"gesture","fullBody"}},{["kind"]="animation",["id"]="gesture.annoyed",["label"]="Annoyed",["tags"]={"gesture","fullBody"}},{["kind"]="animation",["id"]="gesture.cheer",["label"]="Cheer",["tags"]={"gesture","fullBody"}},{["kind"]="animation",["id"]="gesture.cheer.b",["label"]="Cheer B",["tags"]={"gesture","fullBody"}},{["kind"]="animation",["id"]="gesture.selfie",["label"]="Selfie",["tags"]={"gesture","fullBody"}},{["kind"]="animation",["id"]="gesture.shocked",["label"]="Shocked",["tags"]={"gesture","fullBody"}},{["kind"]="animation",["id"]="gesture.talk.a",["label"]="Talking A",["tags"]={"gesture","fullBody"}},{["kind"]="animation",["id"]="gesture.talk.b",["label"]="Talking B",["tags"]={"gesture","fullBody"}}},["aliases"]={["BLIP_ADD_FOR_COORDS"]={["name"]="BLIP_ADD_FOR_COORDS",["operation"]="Blip.place",["capability"]="blip.write",["since"]="0.1.0"},["BLIP_ADD_FOR_ENTITY"]={["name"]="BLIP_ADD_FOR_ENTITY",["operation"]="Blip.track",["capability"]="blip.write",["since"]="0.1.0"},["DOES_ENTITY_EXIST"]={["name"]="DOES_ENTITY_EXIST",["operation"]="Entity.exists",["capability"]="entity.read",["since"]="0.1.0"},["GET_CLOCK_HOURS"]={["name"]="GET_CLOCK_HOURS",["operation"]="World.clock",["capability"]="world.read",["since"]="0.1.0"},["GET_CLOCK_MINUTES"]={["name"]="GET_CLOCK_MINUTES",["operation"]="World.clock",["capability"]="world.read",["since"]="0.1.0"},["GET_CLOCK_SECONDS"]={["name"]="GET_CLOCK_SECONDS",["operation"]="World.clock",["capability"]="world.read",["since"]="0.1.0"},["GET_ENTITY_ANIM_CURRENT_TIME"]={["name"]="GET_ENTITY_ANIM_CURRENT_TIME",["operation"]="Animation.current",["capability"]="animation.read",["since"]="0.1.0"},["GET_ENTITY_COORDS"]={["name"]="GET_ENTITY_COORDS",["operation"]="Player.position",["capability"]="player.read",["since"]="0.1.0"},["GET_ENTITY_HEALTH"]={["name"]="GET_ENTITY_HEALTH",["operation"]="Player.vitals",["capability"]="player.read",["since"]="0.1.0"},["GET_ENTITY_MAX_HEALTH"]={["name"]="GET_ENTITY_MAX_HEALTH",["operation"]="Player.vitals",["capability"]="player.read",["since"]="0.1.0"},["GET_ENTITY_SPEED"]={["name"]="GET_ENTITY_SPEED",["operation"]="Vehicle.speed",["capability"]="vehicle.read",["since"]="0.1.0"},["GET_MAX_WANTED_LEVEL"]={["name"]="GET_MAX_WANTED_LEVEL",["operation"]="Player.pursuit",["capability"]="player.read",["since"]="0.1.0"},["GET_PLAYER_WANTED_LEVEL"]={["name"]="GET_PLAYER_WANTED_LEVEL",["operation"]="Player.pursuit",["capability"]="player.read",["since"]="0.1.0"},["GET_SEAT_PED_IS_USING"]={["name"]="GET_SEAT_PED_IS_USING",["operation"]="Ped.seat",["capability"]="ped.read",["since"]="0.1.0"},["GET_VEHICLE_PED_IS_USING"]={["name"]="GET_VEHICLE_PED_IS_USING",["operation"]="Player.vehicle",["capability"]="player.read",["since"]="0.1.0"},["IS_CONTROL_JUST_PRESSED"]={["name"]="IS_CONTROL_JUST_PRESSED",["operation"]="Input.pressed",["capability"]="input.read",["since"]="0.1.0"},["IS_CONTROL_JUST_RELEASED"]={["name"]="IS_CONTROL_JUST_RELEASED",["operation"]="Input.released",["capability"]="input.read",["since"]="0.1.0"},["IS_CONTROL_PRESSED"]={["name"]="IS_CONTROL_PRESSED",["operation"]="Input.held",["capability"]="input.read",["since"]="0.1.0"},["IS_ENTITY_A_PED"]={["name"]="IS_ENTITY_A_PED",["operation"]="Entity.asPed",["capability"]="entity.read",["since"]="0.1.0"},["IS_ENTITY_A_VEHICLE"]={["name"]="IS_ENTITY_A_VEHICLE",["operation"]="Entity.asVehicle",["capability"]="entity.read",["since"]="0.1.0"},["IS_ENTITY_PLAYING_ANIM"]={["name"]="IS_ENTITY_PLAYING_ANIM",["operation"]="Animation.current",["capability"]="animation.read",["since"]="0.1.0"},["IS_PED_IN_ANY_VEHICLE"]={["name"]="IS_PED_IN_ANY_VEHICLE",["operation"]="Player.vehicle",["capability"]="player.read",["since"]="0.1.0"},["IS_PED_RAGDOLL"]={["name"]="IS_PED_RAGDOLL",["operation"]="Ped.isRagdoll",["capability"]="ped.read",["since"]="0.1.0"},["IS_WAYPOINT_ACTIVE"]={["name"]="IS_WAYPOINT_ACTIVE",["operation"]="World.waypoint",["capability"]="world.read",["since"]="0.1.0"},["PLAYER_PED_ID"]={["name"]="PLAYER_PED_ID",["operation"]="Player.ped",["capability"]="player.read",["since"]="0.1.0"},["SET_BLIP_COORDS"]={["name"]="SET_BLIP_COORDS",["operation"]="Blip.move",["capability"]="blip.write",["since"]="0.1.0"},["SET_BLIP_SPRITE"]={["name"]="SET_BLIP_SPRITE",["operation"]="Blip.restyle",["capability"]="blip.write",["since"]="0.1.0"},["SET_PED_CAN_RAGDOLL"]={["name"]="SET_PED_CAN_RAGDOLL",["operation"]="Player.suppressRagdoll",["capability"]="player.protect",["since"]="0.1.0"},["SET_PLAYER_INVINCIBLE"]={["name"]="SET_PLAYER_INVINCIBLE",["operation"]="Player.invincible",["capability"]="player.protect",["since"]="0.1.0"},["SET_TIME_SCALE"]={["name"]="SET_TIME_SCALE",["operation"]="World.slowMotion",["capability"]="world.time",["since"]="0.1.0"},["SET_VEHICLE_FIXED"]={["name"]="SET_VEHICLE_FIXED",["operation"]="Vehicle.repair",["capability"]="vehicle.repair",["since"]="0.1.0"}},["assets"]={},["grants"]={"ped.read","player.read","storage.write","vehicle.read","world.read"},["manifest"]={["id"]="io.github.michaelpopi1.gta6-rpc",["name"]="GTA VI Rich Presence (PS5 Beta)",["author"]="michaelpopi1",["version"]="0.1.0",["sdk"]="0.1.0",["entry"]="main.lua",["permissions"]={"ped.read","player.read","storage.write","vehicle.read","world.read"},["description"]="Exports live GTA VI story-mode telemetry to private storage for the GTA VI Discord Rich Presence PC bridge.",["license"]="GPL-3.0-only"},["id"]="io.github.michaelpopi1.gta6-rpc",["language"]="lua",["version"]="0.1.0"}
config.motion=(function() -- motion.lua
-- Project one observation into the public catalog. Never extrapolate between ticks.
return function(catalog)
    local known={}
    for _,entry in ipairs(catalog) do
        if entry.kind=="animation" then known[entry.id]=true end
    end
    return function(sample,layer)
        if layer~="fullBody" or type(sample)~="table" or not known[sample.clip] then return nil end
        local progress,rate=sample.progress,sample.rate
        if type(progress)~="number" or not (progress>=0 and progress<=1) or
            type(rate)~="number" or not (rate>=0.25 and rate<=2) or type(sample.looping)~="boolean" then
            return nil
        end
        return {clip=sample.clip,progress=progress,rate=rate,looping=sample.looping}
    end
end

end)()(config.catalog)
config.installStatus=(function() -- status.lua
-- The host and the restricted simulator use the same local-only observations.
return function(R,reads)
    local getPed,getCar=reads["Player.ped"],reads["Player.vehicle"]
    local convert,seat=reads["Vehicle.entity"],reads["Vehicle.driver"]
    local ped,car,pedEntity,carEntity,vitals,pursuit,driver
    local rider=R.config.registry["Player.seat"]~=nil
    local seatIndex,ragdoll
    local function stale() return R.fail("STALE_HANDLE") end
    local function integer(v,limit)
        return R.finite(v) and v%1==0 and v>=0 and v<=limit
    end
    local function update(p,c,data)
        if p~=ped and pedEntity then
            R.invalidate(pedEntity)
            pedEntity=nil
        end
        if carEntity and (p~=ped or c~=car or not R.get(carEntity,"EntityRef")) then
            R.invalidate(carEntity)
            carEntity=nil
        end
        ped,car=p,c
        vitals,pursuit,driver=nil,nil,nil
        seatIndex,ragdoll=nil,nil
        if not ped then return end
        if car then
            if R.config.simulated then
                if seat(car)==ped then driver=ped end
            elseif data.driver==true then driver=ped end
        end
        if rider then
            if type(data)=="table" then
                if type(data.ragdoll)=="boolean" then ragdoll=data.ragdoll end
                if car and integer(data.seat,15) and (data.seat==0)==(driver~=nil) then
                    seatIndex=math.floor(data.seat)
                end
            end
            if seatIndex~=0 then driver=nil end
        end
        if type(data)~="table" then return end
        local h,m=data.health,data.maxHealth
        if integer(m,2147483647) and m>0 and integer(h,m) then
            vitals={health=h,maxHealth=m,alive=h>0}
        end
        if integer(data.wanted,6) and integer(data.maxWanted,6) then
            pursuit={level=data.wanted,maximum=data.maxWanted}
        end
    end
    R.hook("beforeTick",function()
        local data=R.snapshot
        if R.config.simulated then data=data.player end
        update(getPed(),getCar(),data)
    end)
    R.hook("suspend",function() update(nil,nil,nil) end)

    reads["Player.vitals"]=function() return vitals end
    if rider then
        reads["Player.seat"]=function() return seatIndex end
        reads["Ped.seat"]=function(h)
            if h~=ped then return stale() end
            return seatIndex
        end
        reads["Ped.isRagdoll"]=function(h)
            if h~=ped then return stale() end
            if ragdoll==nil then return R.fail("NOT_READY") end
            return ragdoll
        end
    end
    -- The pursuit simulator also tracks a reversible cap and committed clears.
    if not (R.config.simulated and R.config.pursuit) then
        reads["Player.pursuit"]=function() return pursuit end
    end
    reads["Ped.vitals"]=function(h)
        if h~=ped then return stale() end
        if not vitals then return R.fail("NOT_READY") end
        return vitals
    end
    reads["Ped.vehicle"]=function(h)
        if h~=ped then return stale() end
        return car
    end
    reads["Vehicle.driver"]=function(h)
        if h~=car then return stale() end
        return driver
    end
    reads["Ped.entity"]=function(h)
        if h~=ped then return stale() end
        if not pedEntity then pedEntity=R.handle("EntityRef",{}) end
        return pedEntity
    end
    -- Share the seat token with the map adapter so Blip.track still accepts it.
    reads["Vehicle.entity"]=function(h)
        if h~=car then return stale() end
        if not convert then return R.fail("NOT_READY") end
        local value,err=convert(h)
        if value then carEntity=value end
        return value,err
    end
    local function current(h) return h==pedEntity or h==carEntity end
    reads["Entity.exists"]=current
    reads["Entity.same"]=function(a,b)
        if not current(a) or not current(b) then return stale() end
        return a==b
    end
    reads["Entity.kind"]=function(h)
        if not current(h) then return stale() end
        return h==pedEntity and "ped" or "vehicle"
    end
    reads["Entity.asPed"]=function(h)
        if not current(h) then return stale() end
        if h==pedEntity then return ped end
        return nil
    end
    reads["Entity.asVehicle"]=function(h)
        if not current(h) then return stale() end
        if h==carEntity then return car end
        return nil
    end
end

end)()
config.installNotices=(function() -- notices.lua
-- Notices v1. One FIFO and one prompt per runtime, shared by both adapters.
-- Core already checks strings for valid UTF-8. Also reject unsafe controls,
-- formatting delimiters and messages made entirely of Unicode whitespace.
local function valid(message,limit)
    if #message>4*limit then return false end
    local count,visible=0,false
    for _,c in utf8.codes(message) do
        count=count+1
        if count>limit or c<32 or (c>=127 and c<=159) or c==126 or c==60 or c==62
            or (c>=0xD800 and c<=0xDFFF) or (c>=0x2028 and c<=0x202E)
            or (c>=0x2066 and c<=0x2069) then return false end
        if not (c==32 or c==0xA0 or c==0x1680 or (c>=0x2000 and c<=0x200F)
            or c==0x202F or c==0x205F or c==0x2060 or c==0x3000 or c==0xFEFF) then
            visible=true
        end
    end
    return visible
end

return function(R,commands)
    local queue,promptKey={},{}
    local prompt,lease
    local notices={limit=3,period=10000,pending=0}
    local updates={limit=4,period=1000,pending=0}
    local creation={limit=1,pending=0}
    local function allowed()
        return R.grants["hud.notify"] and R.grants["graphics.draw"]
    end
    local function clear()
        queue={}
        if lease then R.release(lease) end
        prompt,lease=nil,nil
    end
    R.hook("suspend",clear)
    R.hook("stop",clear)
    R.hook("grants",function() if not allowed() then clear() end end)

    -- Reserve at submission but charge only successful commits. The same
    -- cancel hook handles task allocation failure, timeout and explicit cancel.
    local function reserve(window,commit)
        if window.period then
            while window[1] and R.time-window[1]>=window.period do table.remove(window,1) end
        end
        if #window+window.pending>=window.limit then
            return R.fail(window==creation and "CONFLICT" or "LIMIT")
        end
        if window==notices and #queue+window.pending>=window.limit then return R.fail("BUSY") end
        local pending=true
        window.pending=window.pending+1
        local function cancel()
            if pending then window.pending=window.pending-1 end
            pending=false
        end
        local function poll()
            cancel()
            if not allowed() then return R.fail("DENIED") end
            local value,err=commit()
            if value and window.period then window[#window+1]=R.time end
            return value,err
        end
        return {poll=poll,cancel=cancel}
    end

    local function expire(now)
        local head=queue[1]
        if head and head.expiresAt and now>=head.expiresAt then table.remove(queue,1) end
    end
    function R.noticeSnapshot(now)
        expire(now)
        local head=queue[1]
        if head and not head.startedAt then
            -- A delayed first draw or a long gap must not consume unseen items.
            head.startedAt,head.expiresAt=now,now+head.durationMs
        end
        return head,lease and R.active(lease) and prompt or nil
    end

    commands["HUD.notify"]=function(a)
        if not allowed() then return R.fail("DENIED") end
        local duration=a[3] or 3000
        if not valid(a[1],160) or duration<1000 or duration>8000 then return R.fail("INVALID_ARGUMENT") end
        expire(R.time)
        return reserve(notices,function()
            queue[#queue+1]={message=a[1],tone=a[2] or "info",durationMs=duration}
            return true
        end)
    end
    commands["HUD.prompt"]=function(a)
        if not allowed() then return R.fail("DENIED") end
        if not valid(a[1],96) then return R.fail("INVALID_ARGUMENT") end
        if lease and R.active(lease) then return R.fail("CONFLICT") end
        return reserve(creation,function()
            local token,err=R.lease(promptKey,function() prompt,lease=nil,nil end)
            if not token then return nil,err end
            lease,prompt=token,{message=a[1]}
            return token
        end)
    end
    commands["HUD.updatePrompt"]=function(a)
        if not allowed() then return R.fail("DENIED") end
        if not valid(a[2],96) then return R.fail("INVALID_ARGUMENT") end
        if not R.active(a[1]) then return R.fail("STALE_HANDLE") end
        if a[1]~=lease then return R.fail("NOT_OWNED") end
        return reserve(updates,function()
            if a[1]~=lease or not R.active(a[1]) then return R.fail("STALE_HANDLE") end
            prompt.message=a[2]
            return true
        end)
    end
end

end)()
config.noticeDraw=(function() -- notice_draw.lua
-- Shared Canvas commands, before the author's draw callbacks.
return function(R,reset,cells)
    local D=R.L.Draw
    local box,text,layer,circle,line=D.rect,D.text,D.layer,D.circle,D.polyline
    local safe=R.L.Graphics.safeArea
    local function color(r,g,b,a) return {r=r,g=g,b=b,a=a or 255} end
    local ink=color(16,25,43,248)
    local white=color(248,250,255)
    local muted=color(169,185,208)
    local rail=color(60,77,102)
    local themes={
        info={title="INFO",symbol="i",tint=color(113,200,255)},
        success={title="SUCCESS",tint=color(89,229,178)},
        warning={title="WARNING",symbol="!",tint=color(255,185,94)},
        prompt={title="PROMPT",symbol="?",tint=color(193,170,255)}
    }
    local owner=tostring(R.config.id)
    if #owner>44 then owner=owner:sub(1,18).."..."..owner:sub(-23) end
    local anchor=R.config.manifest.noticeAnchor or "bottom-center"
    local atTop=anchor:sub(1,3)=="top"
    local atLeft,atRight=anchor:sub(-4)=="left",anchor:sub(-5)=="right"

    -- Split at a space when possible. Keep normal combining groups together.
    -- A single exceptionally long group must still fit a 79-byte label.
    local function wrap(message)
        local chunks={}
        for _,cell in ipairs(cells(message)) do
            if #cell<=79 then
                chunks[#chunks+1]=cell
            else
                for _,cp in utf8.codes(cell) do chunks[#chunks+1]=utf8.char(cp) end
            end
        end
        local result={}
        local i=1
        while i<=#chunks do
            local j,bytes,gap=i,0,nil
            while j<=#chunks and j-i<42 and bytes+#chunks[j]<=79 do
                bytes=bytes+#chunks[j]
                if chunks[j]==" " and j-i>=12 then gap=j end
                j=j+1
            end
            if j<=#chunks and gap and chunks[j]~=" " then j=gap end
            result[#result+1]=table.concat(chunks,"",i,j-1)
            i=j
            if chunks[i]==" " then i=i+1 end
        end
        return result
    end
    local function height(item)
        if not item then return 0 end
        if item.cachedText~=item.message then
            item.lines=wrap(item.message)
            item.cachedText=item.message
        end
        return 68+28*#item.lines
    end

    R.hook("beforeDraw",function(frame)
        if not R.noticeSnapshot or not R.grants["hud.notify"] or not R.grants["graphics.draw"] then return end
        local area=safe()
        if not area or area.width<360 or area.height<320 then return end
        local notice,prompt=R.noticeSnapshot(frame.time)
        if not notice and not prompt then return end
        reset()
        layer(127)
        local total=height(prompt)+height(notice)+(notice and prompt and 12 or 0)
        local scale=math.min(1,area.width/720,area.height/(total+48))
        -- Leave the opposite corner free where the area accommodates two
        -- columns or rows. Keep readable text on smaller viewports.
        if (atLeft or atRight) and area.width>=720 then scale=math.min(scale,area.width/1440) end
        if area.height>=total+48 then scale=math.min(scale,area.height/(2*(total+48))) end
        local left=area.x+(area.width-680*scale)/2
        if atLeft then left=area.x+20*scale end
        if atRight then left=area.x+area.width-700*scale end
        local bottom=area.y+area.height-24*scale
        if atTop then bottom=area.y+(24+total)*scale end
        local function card(item,theme)
            local h=height(item)
            local top=bottom-h*scale
            local function at(x,y) return {x=left+x*scale,y=top+y*scale} end
            local function rect(x,y,w,b,c,r)
                local p=at(x,y)
                p.width,p.height=w*scale,b*scale
                box(p,c,r*scale)
            end
            local function label(s,x,y,size,c,align)
                text(s,at(x,y),c,{size=size*scale,align=align or "left"})
            end
            rect(0,0,680,h,ink,18)
            circle(at(40,44),19*scale,theme.tint)
            if theme.symbol then
                label(theme.symbol,40,28,25,ink,"center")
            else
                line({at(31,44),at(38,51),at(50,37)},ink,4*scale)
            end
            label(theme.title,78,16,16,theme.tint)
            label(owner,654,16,16,muted,"right")
            for i,s in ipairs(item.lines) do label(s,78,42+(i-1)*28,22,white) end
            if item.durationMs then
                local width=602*math.min(1,(item.expiresAt-frame.time)/item.durationMs)
                rect(40,h-11,602,3,rail,1)
                if width>0 then rect(40,h-11,width,3,theme.tint,math.min(1,width/2)) end
            end
            bottom=top-12*scale
        end
        if prompt then card(prompt,themes.prompt) end
        if notice then card(notice,themes[notice.tone]) end
    end)
end

end)()
config.codec=(function() -- storage.lua
-- Byte format for one JSON-compatible value. It has no executable expressions.
-- f/t, A..X + 1..24 decimal bytes, byteCount:UTF-8, [values], {sorted key/value pairs}.
-- Empty tables use []. Each token costs at most twice its compact JSON spelling.
local byte, sub = string.byte, string.sub
local limit, depthLimit = 65536, 16

local function textSize(s, stringBytes)
    if #s > limit - 2 or not utf8.len(s) then return nil end
    -- Optional host accelerator includes both quotes and rejects embedded NUL.
    if stringBytes then return stringBytes(s) end
    local n = #s + 2
    for i = 1, #s do
        local c = byte(s, i)
        if c < 32 then
            if c == 0 then return nil end
            if c == 8 or c == 9 or c == 10 or c == 12 or c == 13 then
                n = n + 1
            else
                n = n + 5
            end
        elseif c == 34 or c == 92 then
            n = n + 1
        end
    end
    return n
end

local function decimal(n)
    if n ~= n or n == math.huge or n == -math.huge then return nil end
    if n == 0 then return 1 / n < 0 and "-0" or "0" end
    -- Preserve exact Lua integers. Most short decimals already round-trip.
    local s = tostring(n)
    if #s > 2 and sub(s, -2) == ".0" then s = sub(s, 1, -3) end
    if #s <= 24 and tonumber(s) == n then return s end
    -- Lua 5.4 tostring can round a double to 14 significant digits.
    s = string.format("%.15g", n)
    if tonumber(s) == n then return s end
    s = string.format("%.16g", n)
    if tonumber(s) == n then return s end
    s = string.format("%.17g", n)
    if #s <= 24 and tonumber(s) == n then return s end
end

local function encode(value, stringBytes)
    local parts, active, cost = {}, {}, 0
    local function putString(s)
        local n = textSize(s, stringBytes)
        if not n or cost + n > limit then return false end
        cost = cost + n
        parts[#parts + 1] = #s .. ":" .. s
        return true
    end
    local function write(v, depth)
        local kind = type(v)
        if kind == "boolean" then
            parts[#parts + 1] = v and "t" or "f"
            cost = cost + (v and 4 or 5)
        elseif kind == "number" then
            local s = decimal(v)
            if not s then return false end
            parts[#parts + 1] = string.char(64 + #s) .. s
            cost = cost + #s
        elseif kind == "string" then
            return putString(v)
        elseif kind == "table" then
            if depth == 0 or active[v] or (getmetatable and getmetatable(v) ~= nil) then return false end
            active[v] = true
            local count, last, keys = 0, 0, nil
            cost = cost + 2
            for k in pairs(v) do
                count = count + 1
                if count > 1 then cost = cost + 1 end -- comma
                if type(k) == "string" then
                    if last > 0 or #k > limit - 2 then return false end
                    keys = keys or {}
                    keys[count] = k
                    cost = cost + 1 -- colon
                elseif type(k) == "number" and not keys and k > 0 and k % 1 == 0 then
                    if k > last then last = k end
                else
                    return false
                end
                if cost + count > limit then return false end
            end
            if keys then
                table.sort(keys)
                parts[#parts + 1] = "{"
                for _, k in ipairs(keys) do
                    if not putString(k) or not write(v[k], depth - 1) then return false end
                end
                parts[#parts + 1] = "}"
            else
                if last ~= count then return false end
                parts[#parts + 1] = "["
                for i = 1, count do
                    if not write(v[i], depth - 1) then return false end
                end
                parts[#parts + 1] = "]"
            end
            active[v] = nil
        else
            return false
        end
        return cost <= limit
    end
    if not write(value, depthLimit) then return nil end
    return table.concat(parts), cost
end

-- Check decimal grammar before tonumber (which also accepts whitespace and hex).
local function digit(c)
    return c and c >= 48 and c <= 57
end
local function number(s)
    local i = byte(s, 1) == 45 and 2 or 1
    if not digit(byte(s, i)) then return nil end
    if byte(s, i) == 48 then
        i = i + 1
    else
        repeat i = i + 1 until not digit(byte(s, i))
    end
    if byte(s, i) == 46 then
        i = i + 1
        if not digit(byte(s, i)) then return nil end
        repeat i = i + 1 until not digit(byte(s, i))
    end
    if byte(s, i) == 101 or byte(s, i) == 69 then
        i = i + 1
        if byte(s, i) == 45 or byte(s, i) == 43 then i = i + 1 end
        if not digit(byte(s, i)) then return nil end
        repeat i = i + 1 until not digit(byte(s, i))
    end
    if i <= #s then return nil end
    if s == "-0" then return -0.0 end
    local n = tonumber(s)
    if not n or n ~= n or n == math.huge or n == -math.huge or (n == 0 and s ~= "0") then return nil end
    return n
end

local function decode(blob, stringBytes)
    if type(blob) ~= "string" or #blob == 0 or #blob > 2 * limit then return nil end
    local pos, cost = 1, 0
    local function readString()
        local start, length = pos, 0
        while digit(byte(blob, pos)) do
            if pos - start >= 5 then return nil end
            length = length * 10 + byte(blob, pos) - 48
            pos = pos + 1
        end
        if pos == start or byte(blob, pos) ~= 58 or pos + length > #blob then return nil end
        if pos - start > 1 and byte(blob, start) == 48 then return nil end
        local s = sub(blob, pos + 1, pos + length)
        pos = pos + length + 1
        local n = textSize(s, stringBytes)
        if not n or cost + n > limit then return nil end
        cost = cost + n
        return s
    end
    local function read(depth)
        local tag = byte(blob, pos)
        if not tag or cost >= limit then return nil end
        if digit(tag) then return readString() end
        pos = pos + 1
        if tag == 116 then cost = cost + 4 return true end -- t
        if tag == 102 then cost = cost + 5 return false end -- f
        if tag >= 65 and tag <= 88 then
            local first = pos
            pos = pos + tag - 64
            if pos > #blob + 1 then return nil end
            cost = cost + pos - first
            return number(sub(blob, first, pos - 1))
        end
        if depth == 0 or (tag ~= 91 and tag ~= 123) then return nil end
        local object = tag == 123
        local close = object and 125 or 93
        local result, previous, count = {}, nil, 0
        cost = cost + 2
        while byte(blob, pos) ~= close do
            count = count + 1
            if count > 1 then cost = cost + 1 end
            local key = count
            if object then
                key = readString()
                if not key or (previous and previous >= key) then return nil end
                previous = key
                cost = cost + 1
            end
            local v = read(depth - 1)
            if v == nil then return nil end
            result[key] = v
        end
        pos = pos + 1
        return result
    end
    local value = read(depthLimit)
    if pos ~= #blob + 1 or cost > limit then return nil end
    return value
end

return {encode = encode, decode = decode}

end)()
config.persistence=assert(sdk_store,"Settings unavailable")
config.stringBytes=assert(sdk_string_size,"Settings unavailable")
sdk_store,sdk_string_size=nil,nil
-- SDK entry for a compatible Lua4u host. This file runs after the reviewed runtime modules.
-- A standalone Lua interpreter should use the simulator instead.
local frame,paint,pause,clock=sdk_frame,sdk_draw,wait,now
sdk_frame,sdk_draw,wait,now=nil,nil,nil,nil
local masks={l3=2,r3=4,dpadUp=16,dpadRight=32,dpadDown=64,dpadLeft=128,l2=256,r2=512,
    l1=1024,r1=2048,triangle=4096,circle=8192,cross=16384,square=32768,touchpad=1048576}
local function host(R)
    local vehicle,serial,owner
    R.hook("beforeTick",function()
        local s=R.snapshot
        if owner~=s.ped or serial~=s.vehicle then
            if vehicle then R.invalidate(vehicle) end
            owner,serial=s.ped,s.vehicle
            vehicle=serial~=0 and R.handle("VehicleRef",serial) or nil
        end
    end)
    R.gameplay={commands={},reads={
        ["Player.position"]=function()
            local s=R.snapshot
            return {x=s.x,y=s.y,z=s.z}
        end,
        ["Player.vehicle"]=function() return vehicle end,
        ["Vehicle.speed"]=function(ref)
            if ref~=vehicle then return R.fail("STALE_HANDLE") end
            local speed=R.snapshot.speed
            if not R.finite(speed) or speed<0 then return R.fail("NOT_READY") end
            return speed
        end
    }}
end
local buttonNumber={dpadUp=1,dpadDown=2,dpadLeft=3,dpadRight=4,cross=5,circle=6,square=7,
    triangle=8,l1=9,l2=10,l3=11,r1=12,r2=13,r3=14,touchpad=15}
local function present(d)
    local c=d.color
    local a=math.floor(c.a*d.opacity+0.5)
    if a==0 then return end
    if d.op=="rect" then
        local r=d.rect
        paint(1,r.x,r.y,r.width,r.height,d.radius or 0,c.r,c.g,c.b,a)
    elseif d.op=="button" or d.op=="blip" then
        -- v13 carries a closed symbol tag in the unused text geometry fields.
        -- The menu accepts only a validated logical index. No class names or URLs.
        local r=d.rect
        local button=d.op=="button"
        local index=button and buttonNumber[d.name] or tonumber(d.name:sub(6))
        paint(2,r.x,r.y,index,button and 1 or 2,r.width,255,255,255,a,"\1")
    elseif d.op=="image" then
        local r,image=d.rect,config.assets[d.texture]
        paint(5,r.x,r.y,r.width,r.height,0,255,255,255,a,image.rgba,image.width,image.height)
    elseif d.op=="text" then
        paint(2,d.position.x,d.position.y,d.boxWidth or 0,d.anchor or 0,d.style.size,c.r,c.g,c.b,a,d.text)
    elseif d.op=="polyline" or d.op=="polygon" then
        paint(d.op=="polyline" and 3 or 4,#d.points,0,0,0,d.width or 0,c.r,c.g,c.b,a,d.points)
    end
end
config.emit=function(e)
    if e.kind=="log" or e.kind=="warn" or e.kind=="fault" then print(e.data.message) end
end
-- Each frame is a fresh table owned by this adapter. No shared references to package data.
config.compactHud=true
config.ownedSnapshot=true
local analog=config.registry["Input.stick"]~=nil
local rider=config.registry["Player.seat"]~=nil
local initial=config.registry["Blip.place"] and frame()
if config.motion then
    if config.textures then assert(initial.textures,"Texture host unavailable") end
    if analog then assert(initial.analog,"Analog host unavailable") end
    if config.paths then assert(initial.paths,"Path renderer unavailable") end
    if rider then assert(initial.rider,"Rider host unavailable") end
    if config.advanceClock then assert(initial.advanceClock,"Clock host unavailable") end
    config.catalogGeneration=assert(initial.generation,"Motion host unavailable")
    if config.installStatus then
        config.weakHandles=assert(initial.weakHandles,"Status host unavailable")
    end
    if config.registry["Input.focus"] then
        assert(initial.controls,"Controls host unavailable")
        for _,name in ipairs(config.grants) do
            if name=="input.focus" then config.focusRoute=assert(sdk_focus,"Focus unavailable") end
        end
    end
end
sdk_focus=nil
local onStop=sdk_on_stop
sdk_on_stop=nil
if installStory then
    config.story={submit=sdk_submit,poll=sdk_poll,cancel=sdk_cancel,release=sdk_release,map=sdk_map,
        sprites=initial~=nil and initial.sprites==true,
                  advanceClock=config.advanceClock}
    if config.registry["Vehicle.entity"] and not config.story.map then
        -- Vehicle.entity is a read operation and is independent of permission to mark a car.
        config.story.map=function() return nil,"DENIED" end
    end
    sdk_map=nil
    sdk_submit,sdk_poll,sdk_cancel,sdk_release=nil,nil,nil,nil
end
local r=create(config,{graphics,installStory or host,gameplay})
if installStory then
    onStop(function() r.stop("stopped") end)
end
assert(r.start(entry(r,factories),clock()))
local last,previousButtons,controller
local safe={x=60,y=45,width=1800,height=990}
local nextReport=clock()+60000
while true do
    local s=frame(last,rider)
    if s then
        last=s.sequence
        if s.ped and s.ped~=0 then
            if r.state=="suspended" then r.resume() end
            if r.grants["input.read"] and previousButtons~=s.buttons then
                previousButtons=s.buttons
                local buttons={}
                for name,mask in pairs(masks) do buttons[name]=math.floor(s.buttons/mask)%2==1 end
                controller={buttons=buttons,available=s.buttons<2147483648}
            end
            -- Axis travel can change without a single digital edge.
            if analog and controller and controller.available then
                controller.left={x=s.lx,y=s.ly}
                controller.right={x=s.rx,y=s.ry}
                controller.l2,controller.r2=s.l2,s.r2
            end
            s.input=controller
            s.safeArea=safe
            assert(r.tick(s.time,s))
            local list=r.draw(s.time,1920,1080)
            assert(r.state=="running","Draw failed")
            for _,item in ipairs(list) do present(item) end
            if s.time>=nextReport then
                print("HUD tick "..r.sequence.." draw "..#list)
                nextReport=s.time+60000
            end
        elseif r.state=="running" then
            r.suspend()
        end
    end
    pause(0)
end
