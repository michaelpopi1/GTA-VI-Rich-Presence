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
