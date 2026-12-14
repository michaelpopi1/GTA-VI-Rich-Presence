--!strict
-- GTA VI Discord Rich Presence Exporter & Live Config Menu for VISE (1.0.2.1)
-- Copyright (C) 2026 michaelpopi1
-- SPDX-License-Identifier: GPL-3.0-only
--
-- Writes live game telemetry + user display toggles atomically to:
--   <Larp/bin/scripts>/.data/discord_rpc.json
-- via VISE's built-in sandboxed `vise.storage` API (zero game files modified).
--
-- Pair with the companion `gta6_rpc.py` bridge (works with native/Flatpak
-- Equibop, Vesktop, and Discord on Linux & Windows).
--
-- In-game configuration:
--   * Open VISE's overlay menu (`vise.ui.on_menu`) for live checkboxes & preview
--   * Or open `vise-menu` -> Extensions -> "Discord Rich Presence"
--
-- Threading contract:
--   * All `vise.native.*` and `vise.gameui.*` calls happen ONLY in `vise.on_tick`.
--   * UI callbacks only read cached state and flip local flags.

local ViseHelpers = require("vise_helpers")
local VehicleHelpers = require("vehicle_helpers")
local MenuBridge = require("menu_bridge")

-- Binary-verified GTA VI 1.0.2.1 protagonist persCharHash constants (joaat32)
local PERSCHAR_JASON = 0x072B3FF4
local PERSCHAR_LUCIA = 0xD058819F

local POLL_INTERVAL_S = 2.0
local HEARTBEAT_INTERVAL_S = 6.0

-- Binary-verified 1.0.2.1 Leonida region anchors (sourced from VISE's leonida_tour.luau)
type RegionAnchor = {
    name: string,
    region: string,
    x: number,
    y: number,
    radius: number,
}

local REGION_ANCHORS: { RegionAnchor } = {
    { name = "Vice Beach", region = "Vice Beach", x = 123.0, y = -1632.0, radius = 1600.0 },
    { name = "Downtown Vice City", region = "Downtown Vice City", x = -17.0, y = -905.0, radius = 1400.0 },
    { name = "Vice City Coast", region = "Vice City", x = -1102.0, y = 790.0, radius = 1900.0 },
    { name = "East Vice City", region = "Vice City", x = -488.0, y = 1252.0, radius = 1800.0 },
    { name = "Vice Keys", region = "Vice Keys", x = -2276.0, y = -5709.0, radius = 2600.0 },
    { name = "Vice Keys East", region = "Vice Keys", x = -998.0, y = -5725.0, radius = 2400.0 },
    { name = "South Coast", region = "South Coast", x = -3067.0, y = -3686.0, radius = 2100.0 },
    { name = "Grassrivers", region = "Grassrivers", x = -4495.0, y = -3739.0, radius = 2800.0 },
    { name = "Port Gellhorn", region = "Port Gellhorn", x = -6374.0, y = 3844.0, radius = 3200.0 },
    { name = "Mount Kalaga", region = "Mount Kalaga", x = -2868.0, y = 6081.0, radius = 3400.0 },
}

-- ---------------------------------------------------------------------------
-- 1. Persistent user configuration (stored in .data/discord_rpc.json)
-- ---------------------------------------------------------------------------

local function load_bool(key: string, fallback: boolean): boolean
    local v = vise.storage.get(key)
    if type(v) == "boolean" then
        return v
    end
    return fallback
end

local function load_icon_option(): number
    local v = vise.storage.get("cfg_icon_option")
    if type(v) == "number" then
        local n = math.floor(v)
        if n >= 1 and n <= 3 then
            return n
        end
    end
    return 1
end

local cfg = {
    enabled = load_bool("cfg_enabled", true),
    show_mission = load_bool("cfg_show_mission", true),
    show_progress = load_bool("cfg_show_progress", true),
    show_location = load_bool("cfg_show_location", true),
    show_precise_location = load_bool("cfg_show_precise_location", true),
    show_character = load_bool("cfg_show_character", true),
    show_character_icon = load_bool("cfg_show_character_icon", true),
    icon_option = load_icon_option(),
    show_activity = load_bool("cfg_show_activity", true),
    show_menu_state = load_bool("cfg_show_menu_state", true),
    show_button_1 = load_bool("cfg_show_button_1", true),
    show_button_2 = load_bool("cfg_show_button_2", true),
    show_wanted = load_bool("cfg_show_wanted", true),
    show_clock = load_bool("cfg_show_clock", false),
    show_speed = load_bool("cfg_show_speed", false),
    show_elapsed = load_bool("cfg_show_elapsed", true),
    use_mph = load_bool("cfg_use_mph", true),
    check_updates = load_bool("cfg_check_updates", true),
}

local function persist_config()
    vise.storage.set("cfg_enabled", cfg.enabled)
    vise.storage.set("cfg_show_mission", cfg.show_mission)
    vise.storage.set("cfg_show_progress", cfg.show_progress)
    vise.storage.set("cfg_show_location", cfg.show_location)
    vise.storage.set("cfg_show_precise_location", cfg.show_precise_location)
    vise.storage.set("cfg_show_character", cfg.show_character)
    vise.storage.set("cfg_show_character_icon", cfg.show_character_icon)
    vise.storage.set("cfg_icon_option", cfg.icon_option)
    vise.storage.set("cfg_show_activity", cfg.show_activity)
    vise.storage.set("cfg_show_menu_state", cfg.show_menu_state)
    vise.storage.set("cfg_show_button_1", cfg.show_button_1)
    vise.storage.set("cfg_show_button_2", cfg.show_button_2)
    vise.storage.set("cfg_show_wanted", cfg.show_wanted)
    vise.storage.set("cfg_show_clock", cfg.show_clock)
    vise.storage.set("cfg_show_speed", cfg.show_speed)
    vise.storage.set("cfg_show_elapsed", cfg.show_elapsed)
    vise.storage.set("cfg_use_mph", cfg.use_mph)
    vise.storage.set("cfg_check_updates", cfg.check_updates)
end

-- ---------------------------------------------------------------------------
-- 2. Live telemetry cache (pure data; safe to read in UI render callbacks)
-- ---------------------------------------------------------------------------

local live = {
    active = true,
    online = false,
    protagonist = "Unknown",
    together = false,
    together_in_vehicle = false,
    in_mission = false,
    in_vehicle = false,
    paused = false,
    loading = false,
    initial_loading = false,
    activity = "Exploring",
    region = "Leonida",
    landmark = "Leonida",
    x = 0.0,
    y = 0.0,
    z = 0.0,
    wanted_level = 0,
    clock_h = 0,
    clock_m = 0,
    speed_mph = 0,
    speed_kph = 0,
    seq = 0,
    uptime_s = 0,
}

local poll_accum_s = POLL_INTERVAL_S
local heartbeat_accum_s = 0.0
local uptime_s = 0.0
local last_signature = ""
local pending_save_cfg = false

-- Demo presets for taking screenshots / testing RPC states (0 = real live game; never persisted)
type DemoPreset = {
    label: string,
    short: string,
    protagonist: string,
    together: boolean,
    in_mission: boolean,
    paused: boolean,
    loading: boolean,
    in_vehicle: boolean,
    activity: string,
    region: string,
    x: number,
    y: number,
    z: number,
    wanted_level: number,
    speed_mph: number,
    speed_kph: number,
    icon_option: number?,
    hide_buttons: boolean?,
}

local DEMO_PRESETS: { DemoPreset } = {
    {
        label = "Jason (Full Logo)",
        short = "Jason",
        protagonist = "Jason",
        together = false,
        in_mission = false,
        paused = false,
        loading = false,
        in_vehicle = false,
        activity = "On Foot",
        region = "Vice Keys",
        x = -2351.7,
        y = -5527.5,
        z = 7.0,
        wanted_level = 0,
        speed_mph = 0,
        speed_kph = 0,
        icon_option = 1,
    },
    {
        label = "Lucia (VI Logo, No Buttons)",
        short = "Lucia",
        protagonist = "Lucia",
        together = false,
        in_mission = false,
        paused = false,
        loading = false,
        in_vehicle = true,
        activity = "Driving",
        region = "Vice City",
        x = -488.0,
        y = 1252.0,
        z = 6.5,
        wanted_level = 3,
        speed_mph = 74,
        speed_kph = 119,
        icon_option = 2,
        hide_buttons = true,
    },
    {
        label = "Jason & Lucia (Cover Art)",
        short = "Duo",
        protagonist = "Jason",
        together = true,
        in_mission = true,
        paused = false,
        loading = false,
        in_vehicle = true,
        activity = "Driving",
        region = "South Coast",
        x = -3066.5,
        y = -3686.2,
        z = 3.0,
        wanted_level = 0,
        speed_mph = 58,
        speed_kph = 93,
        icon_option = 3,
    },
    {
        label = "In Menu (Full Logo)",
        short = "Menu",
        protagonist = "Jason",
        together = false,
        in_mission = false,
        paused = true,
        loading = false,
        in_vehicle = false,
        activity = "On Foot",
        region = "Vice Keys",
        x = -2351.7,
        y = -5527.5,
        z = 7.0,
        wanted_level = 0,
        speed_mph = 0,
        speed_kph = 0,
        icon_option = 1,
    },
    {
        label = "Loading Screen (Cover Art)",
        short = "Load",
        protagonist = "Lucia",
        together = false,
        in_mission = false,
        paused = false,
        loading = true,
        in_vehicle = false,
        activity = "On Foot",
        region = "Vice Beach",
        x = 123.0,
        y = -1632.0,
        z = 15.0,
        wanted_level = 0,
        speed_mph = 0,
        speed_kph = 0,
        icon_option = 3,
    },
}

local demo_preset_index = 0 -- 0 = Live Game
local demo_icon_override: number? = nil

local function current_view()
    if demo_preset_index >= 1 and demo_preset_index <= #DEMO_PRESETS then
        local d = DEMO_PRESETS[demo_preset_index]
        return {
            active = live.active,
            demo = true,
            online = true,
            protagonist = d.protagonist,
            together = d.together,
            together_in_vehicle = d.together and d.in_vehicle,
            in_mission = d.in_mission,
            in_vehicle = d.in_vehicle,
            paused = d.paused,
            loading = d.loading,
            initial_loading = false,
            activity = d.activity,
            region = d.region,
            landmark = d.region,
            x = d.x,
            y = d.y,
            z = d.z,
            wanted_level = d.wanted_level,
            clock_h = 18,
            clock_m = 45,
            speed_mph = d.speed_mph,
            speed_kph = d.speed_kph,
        }
    end
    return live
end

-- ---------------------------------------------------------------------------
-- 3. Pure helpers (zero native calls)
-- ---------------------------------------------------------------------------

local function resolve_protagonist(char_hash: number): string
    if char_hash == PERSCHAR_JASON then
        return "Jason"
    elseif char_hash == PERSCHAR_LUCIA then
        return "Lucia"
    end
    return "Unknown"
end

local function resolve_region(x: number, y: number, z: number): (string, string)
    local best_dist = math.huge
    local best_anchor: RegionAnchor? = nil
    for i = 1, #REGION_ANCHORS do
        local a = REGION_ANCHORS[i]
        local dx = x - a.x
        local dy = y - a.y
        local dist = math.sqrt(dx * dx + dy * dy)
        if dist < best_dist then
            best_dist = dist
            best_anchor = a
        end
    end

    if best_anchor ~= nil and best_dist <= best_anchor.radius then
        return best_anchor.region, best_anchor.name
    end

    -- Coarse geographic fallback across Leonida bounds
    if y < -4600.0 then
        return "Vice Keys", "Vice Keys"
    elseif y > 4200.0 then
        return "Northern Leonida", "Northern Leonida"
    elseif x < -4200.0 and y > 1200.0 then
        return "Port Gellhorn", "Port Gellhorn"
    elseif x < -3500.0 and y <= 1200.0 then
        return "Grassrivers", "Grassrivers"
    elseif x > -1800.0 and y > -2400.0 and y < 2200.0 then
        return "Vice City", "Vice City"
    elseif z > 220.0 then
        return "Skies of Leonida", "Skies of Leonida"
    end
    return "Leonida", "Leonida"
end

local function format_preview(): (string, string)
    if not cfg.enabled then
        return "(RPC Paused)", "Disabled in VISE menu"
    end

    local v = current_view()
    local line1 = "Exploring Leonida"
    local is_menu_override = false
    if cfg.show_menu_state and (not v.online or v.initial_loading) then
        line1 = "Main Menu / Loading"
        is_menu_override = true
    elseif cfg.show_menu_state and v.loading then
        line1 = "Loading Screen"
        is_menu_override = true
    elseif cfg.show_menu_state and v.paused then
        line1 = "In Menu"
        is_menu_override = true
    else
        if cfg.show_mission and v.in_mission then
            line1 = if cfg.show_location and v.region ~= "" then ("On a Mission in " .. v.region) else "On a Mission"
        elseif cfg.show_activity then
            if cfg.show_location and v.region ~= "" then
                if v.activity == "Flying" then
                    line1 = "Flying over " .. v.region
                elseif v.activity == "Driving" then
                    line1 = "Driving in " .. v.region
                else
                    line1 = "Exploring " .. v.region
                end
            else
                line1 = if v.activity == "On Foot" then "Exploring Leonida" else v.activity
            end
        elseif cfg.show_location and v.region ~= "" then
            line1 = "In " .. v.region
        end
        if cfg.show_character and v.protagonist ~= "Unknown" then
            line1 = line1 .. " as " .. (if v.together then "Jason & Lucia" else v.protagonist)
        end
    end
    if not is_menu_override and cfg.show_speed and cfg.show_activity and v.in_vehicle then
        local spd = if cfg.use_mph then (tostring(v.speed_mph) .. " MPH") else (tostring(v.speed_kph) .. " KM/H")
        line1 = line1 .. " (" .. spd .. ")"
    end

    local bot_parts: { string } = {}
    if not is_menu_override and cfg.show_wanted and v.wanted_level > 0 then
        table.insert(bot_parts, string.rep("*", math.min(5, v.wanted_level)) .. " Wanted")
    end
    if cfg.show_clock then
        table.insert(bot_parts, string.format("%02d:%02d", v.clock_h, v.clock_m))
    end
    local line2 = if #bot_parts > 0 then table.concat(bot_parts, " | ") else "Story Progress"
    return line1, line2
end

local function write_live_snapshot()
    live.seq += 1
    live.uptime_s = math.floor(uptime_s)
    local v = current_view()
    vise.storage.set("live", {
        active = live.active,
        demo = demo_preset_index > 0,
        demo_hide_buttons = demo_preset_index >= 1 and demo_preset_index <= #DEMO_PRESETS and DEMO_PRESETS[demo_preset_index].hide_buttons == true,
        demo_icon_option = if demo_preset_index > 0 then (demo_icon_override or cfg.icon_option) else 0,
        online = v.online,
        protagonist = v.protagonist,
        together = v.together,
        together_in_vehicle = v.together_in_vehicle,
        in_mission = v.in_mission,
        in_vehicle = v.in_vehicle,
        paused = v.paused,
        loading = v.loading,
        initial_loading = v.initial_loading,
        activity = v.activity,
        region = v.region,
        landmark = v.landmark,
        x = math.floor(v.x * 10.0 + 0.5) / 10.0,
        y = math.floor(v.y * 10.0 + 0.5) / 10.0,
        z = math.floor(v.z * 10.0 + 0.5) / 10.0,
        wanted_level = v.wanted_level,
        clock_h = v.clock_h,
        clock_m = v.clock_m,
        speed_mph = v.speed_mph,
        speed_kph = v.speed_kph,
        seq = live.seq,
        uptime_s = live.uptime_s,
    })
end

-- ---------------------------------------------------------------------------
-- 4. vise-menu Extensions Bridge (`menu_bridge`)
-- ---------------------------------------------------------------------------

local bridge = MenuBridge.new()
local menu_page = bridge:add_menu(
    "discord_rpc",
    "Discord Rich Presence",
    "Toggle live GTA VI Discord/Equibop Rich Presence fields on or off."
)

local ICON_LABELS: { string } = { "Full Logo", "VI Logo", "Cover Art" }

local function demo_label(): string
    if demo_preset_index >= 1 and demo_preset_index <= #DEMO_PRESETS then
        return DEMO_PRESETS[demo_preset_index].label
    end
    return "Off (Live Game)"
end

local function sync_menu_bridge()
    menu_page:set_toggle("enabled", cfg.enabled)
    menu_page:set_toggle("show_mission", cfg.show_mission)
    menu_page:set_toggle("show_progress", cfg.show_progress)
    menu_page:set_toggle("show_location", cfg.show_location)
    menu_page:set_toggle("show_precise_location", cfg.show_precise_location)
    menu_page:set_toggle("show_character", cfg.show_character)
    menu_page:set_toggle("show_character_icon", cfg.show_character_icon)
    menu_page:set_label("cycle_icon", "GTA VI Icon: " .. (ICON_LABELS[cfg.icon_option] or ("Option " .. tostring(cfg.icon_option))) .. " (Cycle)")
    menu_page:set_label("cycle_demo", "Demo / Test Mode: " .. demo_label())
    menu_page:set_toggle("show_activity", cfg.show_activity)
    menu_page:set_toggle("show_menu_state", cfg.show_menu_state)
    menu_page:set_toggle("show_button_1", cfg.show_button_1)
    menu_page:set_toggle("show_button_2", cfg.show_button_2)
    menu_page:set_toggle("show_wanted", cfg.show_wanted)
    menu_page:set_toggle("show_clock", cfg.show_clock)
    menu_page:set_toggle("show_speed", cfg.show_speed)
    menu_page:set_toggle("show_elapsed", cfg.show_elapsed)
    menu_page:set_toggle("use_mph", cfg.use_mph)
    menu_page:set_toggle("check_updates", cfg.check_updates)
    bridge:sync(false)
end

local function make_toggle(id: string, label: string, desc: string, field: string)
    menu_page:add_toggle(id, label, desc, (cfg :: any)[field] == true, function(on: boolean)
        (cfg :: any)[field] = on
        pending_save_cfg = true
        sync_menu_bridge()
    end)
end

make_toggle("enabled", "Enable Discord RPC", "Master switch for Discord / Equibop Rich Presence.", "enabled")
make_toggle("show_mission", "Show Mission / Free Roam", "Show active mission status and latest story mission.", "show_mission")
make_toggle("show_progress", "Show Story Progress %", "Show story completion percentage from save header.", "show_progress")
make_toggle("show_location", "Show World Location", "Show current Leonida region (Vice City, Vice Keys, etc.).", "show_location")
make_toggle("show_precise_location", "Precise Location (Houses & Shops)", "Show exact safehouses, shops, and landmarks when nearby (e.g. Jason's House).", "show_precise_location")
make_toggle("show_character", "Show Character Text", "Show whether you are playing as Jason or Lucia in text.", "show_character")
make_toggle("show_character_icon", "Character Small Icon (Jason/Lucia)", "Show Jason or Lucia in the Discord RPC small image badge.", "show_character_icon")
menu_page:add_action(
    "cycle_icon",
    "GTA VI Icon: " .. (ICON_LABELS[cfg.icon_option] or ("Option " .. tostring(cfg.icon_option))) .. " (Cycle)",
    "Cycle between GTA VI Large Icon styles: Full Logo, VI Logo, Cover Art.",
    function()
        cfg.icon_option = (cfg.icon_option % 3) + 1
        pending_save_cfg = true
        sync_menu_bridge()
    end
)
make_toggle("show_activity", "Show Activity", "Show On Foot / Driving / Flying / Cutscene state.", "show_activity")
make_toggle("show_menu_state", "Show Paused / Loading State", "Show when you are paused, in the main menu, or on a loading screen.", "show_menu_state")
make_toggle("show_button_1", "Show Button 1 (Mod Link)", "Show the first clickable profile button on your Discord card.", "show_button_1")
make_toggle("show_button_2", "Show Button 2 (VISE Link)", "Show the second clickable profile button on your Discord card.", "show_button_2")
make_toggle("show_wanted", "Show Wanted Stars", "Show active wanted level stars when pursued by police.", "show_wanted")
make_toggle("show_clock", "Show In-Game Clock", "Show current Leonida in-game time.", "show_clock")
make_toggle("show_speed", "Show Vehicle Speed", "Show live speed while in a vehicle.", "show_speed")
make_toggle("show_elapsed", "Show Elapsed Timer", "Show live session elapsed time on Discord.", "show_elapsed")
make_toggle("use_mph", "Speed Units: MPH (off = KM/H)", "Switch displayed vehicle speed between MPH and KM/H.", "use_mph")
make_toggle("check_updates", "Auto-Check for Updates", "Quietly check GitHub Releases for new mod updates every 12 hours.", "check_updates")
menu_page:add_action(
    "cycle_demo",
    "Demo / Test Mode: " .. demo_label(),
    "Push sample RPC presets to Discord/Equibop for testing & screenshots (cycles back to Live Game).",
    function()
        demo_preset_index = (demo_preset_index + 1) % (#DEMO_PRESETS + 1)
        if demo_preset_index > 0 then
            demo_icon_override = DEMO_PRESETS[demo_preset_index].icon_option or cfg.icon_option
        else
            demo_icon_override = nil
        end
        pending_save_cfg = true
        sync_menu_bridge()
    end
)

-- Ensure initial config & live state exist on disk immediately at startup
persist_config()
write_live_snapshot()
bridge:sync(true)

-- ---------------------------------------------------------------------------
-- 5. Safe native sampling (ONLY inside vise.on_tick)
-- ---------------------------------------------------------------------------

local function sample_state()
    if not vise.native.available() then
        live.online = false
        return
    end

    -- Loading / initial main-menu / pause checks (binary-verified 1.0.2.1 signatures)
    local ok_init, init_load = pcall(vise.native.call, "DLC::GET_IS_INITIAL_LOADING_SCREEN_ACTIVE", "->b")
    live.initial_loading = ok_init and init_load == true
    local ok_ld, is_load = pcall(vise.native.call, "DLC::GET_IS_LOADING_SCREEN_ACTIVE", "->b")
    live.loading = ok_ld and is_load == true
    local ok_p, is_paused = pcall(vise.native.call, "MISC::_GET_PAUSE_STATE_FLAGS", "->b")
    live.paused = ok_p and is_paused == true

    local ped = ViseHelpers.player_ped()
    if not ped then
        live.online = false
        live.activity = "Main Menu / Loading"
        return
    end

    live.online = true

    -- Protagonist (Jason / Lucia)
    local ok_ch, char_hash = pcall(vise.native.call, "PLAYER::_GET_PLAYER_CHARACTER_HASH", "i32->u32", 0)
    if ok_ch and type(char_hash) == "number" then
        live.protagonist = resolve_protagonist(char_hash)
    end

    -- Coordinates & Leonida region
    local ok_pos, x, y, z = ViseHelpers.entity_coords(ped, true)
    if ok_pos then
        live.x, live.y, live.z = x, y, z
        live.region, live.landmark = resolve_region(x, y, z)
    end

    -- Vehicle & speed
    local veh = ViseHelpers.current_vehicle(ped)
    if veh ~= nil then
        live.in_vehicle = true
        local ok_sp, spd = pcall(vise.native.call, "ENTITY::GET_ENTITY_SPEED", "h->f32", veh)
        local mps = if ok_sp and type(spd) == "number" then math.max(0.0, spd) else 0.0
        live.speed_mph = math.floor(VehicleHelpers.mps_to_mph(mps) + 0.5)
        live.speed_kph = math.floor(VehicleHelpers.mps_to_kmh(mps) + 0.5)
        if live.z > 95.0 and live.speed_mph >= 25 then
            live.activity = "Flying"
        else
            live.activity = "Driving"
        end
    else
        live.in_vehicle = false
        live.speed_mph = 0
        live.speed_kph = 0
        live.activity = "On Foot"
    end

    -- Detect whether Jason & Lucia are traveling together (same vehicle or within 45m)
    live.together = false
    live.together_in_vehicle = false
    if live.protagonist == "Jason" or live.protagonist == "Lucia" then
        local ok_pp, partner_ped = pcall(vise.native.call, "PLAYER::_GET_PARTNER_PED", "->h")
        if ok_pp and partner_ped ~= nil and partner_ped ~= ped and ViseHelpers.entity_exists(partner_ped) then
            local pveh = ViseHelpers.current_vehicle(partner_ped)
            if veh ~= nil and pveh ~= nil and pveh == veh then
                live.together = true
                live.together_in_vehicle = true
            else
                local ok_ppos, px, py, pz = ViseHelpers.entity_coords(partner_ped, true)
                if ok_ppos then
                    local dx = live.x - px
                    local dy = live.y - py
                    local dz = live.z - pz
                    if (dx * dx + dy * dy + dz * dz) <= (45.0 * 45.0) then
                        live.together = true
                    end
                end
            end
        end
    end

    -- Wanted stars
    local ok_w, wlvl = ViseHelpers.get_wanted_level(ped)
    if ok_w and type(wlvl) == "number" then
        live.wanted_level = math.max(0, math.floor(wlvl))
    else
        live.wanted_level = 0
    end

    -- In-game clock
    local ok_clk, ch, cm = ViseHelpers.get_clock()
    if ok_clk then
        live.clock_h = ch
        live.clock_m = cm
    end

    -- Live mission flag from VISE GameUI bridge
    if vise.gameui and vise.gameui.mission_flag then
        local ok_m, mflag = pcall(vise.gameui.mission_flag)
        if ok_m and type(mflag) == "boolean" then
            live.in_mission = mflag
        end
    end
end

vise.on_tick(function(dt: number)
    local safe_dt = ViseHelpers.safe_dt(dt, 0.25)
    uptime_s += safe_dt
    poll_accum_s += safe_dt
    heartbeat_accum_s += safe_dt

    bridge:poll()

    if pending_save_cfg then
        pending_save_cfg = false
        persist_config()
        write_live_snapshot()
        heartbeat_accum_s = 0.0
    end

    if poll_accum_s >= POLL_INTERVAL_S then
        poll_accum_s = 0.0
        sample_state()

        local sig = string.format(
            "%s|%s|%s|%s|%s|%s|%s|%s|%s|%d|%d|%d|%d",
            tostring(live.online),
            live.protagonist,
            tostring(live.together),
            tostring(live.in_mission),
            tostring(live.paused),
            tostring(live.loading),
            tostring(live.initial_loading),
            live.activity,
            live.region,
            live.wanted_level,
            if cfg.show_clock then live.clock_h * 60 + live.clock_m else 0,
            if cfg.show_speed then live.speed_mph else 0,
            if cfg.enabled then 1 else 0
        )

        if sig ~= last_signature or heartbeat_accum_s >= HEARTBEAT_INTERVAL_S then
            last_signature = sig
            heartbeat_accum_s = 0.0
            write_live_snapshot()
        end
    end
end)

-- ---------------------------------------------------------------------------
-- 6. In-game ImGui overlay configuration window (`vise.ui.on_menu`)
-- ---------------------------------------------------------------------------

local function ui_toggle(label: string, field: string)
    local next_v, changed = vise.ui.checkbox(label, (cfg :: any)[field] == true)
    if changed then
        (cfg :: any)[field] = next_v
        pending_save_cfg = true
        sync_menu_bridge()
    end
end

if vise.ui and vise.ui.on_menu then
    vise.ui.on_menu(function()
        vise.ui.push_color("title_bg", 0.24, 0.12, 0.32, 0.96)
        vise.ui.push_color("border", 0.96, 0.42, 0.68, 0.90)
        vise.ui.push_color("button", 0.30, 0.16, 0.40, 0.92)
        vise.ui.push_color("button_hover", 0.48, 0.24, 0.58, 0.96)

        vise.ui.window("Discord Rich Presence", function()
            ui_toggle("Enable Discord RPC", "enabled")
            vise.ui.separator()

            vise.ui.text("Visible Fields:")
            ui_toggle("Mission / Free Roam", "show_mission")
            ui_toggle("Story Progress % (from save)", "show_progress")
            ui_toggle("World Location (Leonida Region)", "show_location")
            ui_toggle("Precise Location (Houses & Shops)", "show_precise_location")
            ui_toggle("Character Text (Jason / Lucia)", "show_character")
            ui_toggle("Character Small Icon (Jason / Lucia)", "show_character_icon")
            ui_toggle("Activity (Driving / On Foot / Flying)", "show_activity")
            ui_toggle("Paused / Main Menu / Loading State", "show_menu_state")
            ui_toggle("Profile Button 1 (Mod Link)", "show_button_1")
            ui_toggle("Profile Button 2 (VISE Link)", "show_button_2")
            ui_toggle("Wanted Stars", "show_wanted")
            ui_toggle("Elapsed Session Timer", "show_elapsed")
            ui_toggle("In-Game Clock", "show_clock")
            ui_toggle("Vehicle Speed", "show_speed")
            if cfg.show_speed then
                ui_toggle("Use MPH (unchecked = KM/H)", "use_mph")
            end
            ui_toggle("Auto-Check for Updates (GitHub)", "check_updates")

            vise.ui.separator()
            local shown_icon = if demo_preset_index > 0 and demo_icon_override ~= nil then demo_icon_override else cfg.icon_option
            vise.ui.text("GTA VI Large Icon: " .. (ICON_LABELS[shown_icon] or ("Option " .. tostring(shown_icon))))
            for opt = 1, 3 do
                if opt > 1 then
                    vise.ui.same_line()
                end
                local name = ICON_LABELS[opt] or ("Icon " .. tostring(opt))
                local label = if shown_icon == opt then ("[" .. name .. "]") else name
                if vise.ui.button(label) then
                    if demo_preset_index > 0 then
                        demo_icon_override = opt
                    end
                    if cfg.icon_option ~= opt or demo_preset_index > 0 then
                        cfg.icon_option = opt
                        pending_save_cfg = true
                        sync_menu_bridge()
                    end
                end
            end

            vise.ui.separator()
            vise.ui.text("Demo / Screenshot Presets: " .. demo_label())
            local live_btn = if demo_preset_index == 0 then "[Live]" else "Live"
            if vise.ui.button(live_btn) then
                if demo_preset_index ~= 0 then
                    demo_preset_index = 0
                    demo_icon_override = nil
                    pending_save_cfg = true
                    sync_menu_bridge()
                end
            end
            for i = 1, #DEMO_PRESETS do
                if i ~= 3 then
                    vise.ui.same_line()
                end
                local p = DEMO_PRESETS[i]
                local lbl = if demo_preset_index == i then ("[" .. p.short .. "]") else p.short
                if vise.ui.button(lbl) then
                    if demo_preset_index ~= i then
                        demo_preset_index = i
                        demo_icon_override = p.icon_option or cfg.icon_option
                        pending_save_cfg = true
                        sync_menu_bridge()
                    end
                end
            end

            vise.ui.separator()
            local p1, p2 = format_preview()
            vise.ui.text("Live Preview:")
            vise.ui.text("  " .. p1)
            vise.ui.text("  " .. p2)
            vise.ui.text(string.format("Coords: (%.0f, %.0f, %.0f) | %s", live.x, live.y, live.z, live.protagonist))
        end, {
            x = 40,
            y = 40,
            w = 340,
            auto_resize = true,
            bg = { 0.08, 0.05, 0.11, 0.92 },
        })

        vise.ui.pop_color(4)
    end)
end

vise.on_unload(function(reason: string)
    live.active = false
    pcall(write_live_snapshot)
    vise.log("discord_rpc: unloaded (" .. tostring(reason) .. ")")
end)

vise.log("discord_rpc: loaded (exporting to scripts/.data/discord_rpc.json)")
