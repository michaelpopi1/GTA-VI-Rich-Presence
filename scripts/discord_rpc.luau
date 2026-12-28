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

local PreviewData: any = (function()
    if (vise :: any).mod ~= nil then
        local ok_p, mod_p = pcall(require, "@/discord_rpc_data") -- vise-validate: ignore
        if ok_p and type(mod_p) == "table" then
            return mod_p
        end
    end
    local ok_f, mod_f = pcall(require, "discord_rpc_data")
    if ok_f and type(mod_f) == "table" then
        return mod_f
    end
    return nil
end)()

-- Binary-verified GTA VI 1.0.2.1 protagonist persCharHash constants (joaat32)
local PERSCHAR_JASON = 0x072B3FF4
local PERSCHAR_LUCIA = 0xD058819F

local POLL_INTERVAL_S = 2.0
local HEARTBEAT_INTERVAL_S = 12.0

-- Binary-verified 1.0.2.1 Leonida region anchors (sourced from VISE's leonida_tour.luau)
type RegionAnchor = {
    name: string,
    region: string,
    x: number,
    y: number,
    radius: number,
}

local REGION_ANCHORS: { RegionAnchor } = if PreviewData ~= nil and type(PreviewData.REGION_ANCHORS) == "table"
    then PreviewData.REGION_ANCHORS
    else {}

-- Binary-verified GTA VI 1.0.2.1 radio stations (loaded from companion discord_rpc_data module)
local RADIO_STATION_BY_HASH: { [number]: string } = if PreviewData ~= nil and type(PreviewData.RADIO_STATION_BY_HASH) == "table"
    then PreviewData.RADIO_STATION_BY_HASH
    else {}

local RADIO_STATION_BY_INDEX: { [number]: string } = if PreviewData ~= nil and type(PreviewData.RADIO_STATION_BY_INDEX) == "table"
    then PreviewData.RADIO_STATION_BY_INDEX
    else {}

-- Verified GTA VI 1.0.2.1 interactive scenario hashes (loaded from companion discord_rpc_data module)
local SCENARIO_ACTIVITY_BY_HASH: { [number]: string } = if PreviewData ~= nil and type(PreviewData.SCENARIO_ACTIVITY_BY_HASH) == "table"
    then PreviewData.SCENARIO_ACTIVITY_BY_HASH
    else {}

-- Verified GTA VI 1.0.2.1 sports weapon & carried prop hashes (ragetools/vi-data weapons.json & items.json)
local SPORTS_WEAPON_BY_HASH: { [number]: string } = {
    [0x2CB4FDBE] = "Playing Basketball", -- WEAPON_SPORTS_BASKETBALL
    [0x665A20B5] = "Playing Basketball", -- prop_am_basketball_01a (item id)
    [0xF71EAF88] = "Fishing",            -- WEAPON_SPORTS_FISHINGROD
    [0x0B7318B4] = "Playing Golf",       -- WEAPON_SPORTS_GOLFCLUB
    [0x359273AB] = "Playing Tennis",     -- WEAPON_SPORTS_TENNIS_RACKET
    [0xD5AC2328] = "Playing Volleyball", -- WEAPON_SPORTS_VOLLEYBALL
    [0x056AB8BD] = "Playing Football",   -- WEAPON_SPORTS_AMERICAN_FOOTBALL
    [0x19B78236] = "Playing Frisbee",    -- WEAPON_SPORTS_FLYING_DISC
}

local CARRIED_SPORT_MODEL_BY_HASH: { [string]: string } = {
    [string.upper(vise.mm3_64("prop_am_basketball_01a"))] = "Playing Basketball", -- prop_am_basketball_01a
    [string.upper(vise.mm3_64("w_sports_basketball_01"))] = "Playing Basketball", -- w_sports_basketball_01
    [string.upper(vise.mm3_64("w_sports_fishingrod_01"))] = "Fishing",            -- w_sports_fishingrod_01
    [string.upper(vise.mm3_64("w_me_golf_driver_01"))] = "Playing Golf",          -- w_me_golf_driver_01
    [string.upper(vise.mm3_64("prop_am_tennis_racket_01a"))] = "Playing Tennis",  -- prop_am_tennis_racket_01a
    [string.upper(vise.mm3_64("prop_am_volleyball_01a"))] = "Playing Volleyball", -- prop_am_volleyball_01a
    [string.upper(vise.mm3_64("w_sports_football_02"))] = "Playing Football",     -- w_sports_football_02
    [string.upper(vise.mm3_64("prop_am_flying_disc_01a"))] = "Playing Frisbee",   -- prop_am_flying_disc_01a
}

-- Verified GTA VI 1.0.2.1 gym & home workout prop models (loaded from discord_rpc_data and hashed via vise.mm3_64)
-- Only matched when held in the player's hands, carried, or attached to the player ped (never from walking past).
local WORKOUT_PROP_MODEL_BY_HASH: { [string]: boolean } = {}
do
    local workout_models = if PreviewData ~= nil and type(PreviewData.WORKOUT_PROP_MODELS) == "table"
        then PreviewData.WORKOUT_PROP_MODELS
        else {}
    for _, model_name in ipairs(workout_models) do
        WORKOUT_PROP_MODEL_BY_HASH[string.upper(vise.mm3_64(model_name))] = true
    end
end

type AnimDictEntry = {
    dict: number,
    clips: { number },
}

type LabeledAnimEntry = {
    label: string,
    dict: number,
    clips: { number },
}

-- Verified GTA VI 1.0.2.1 gym, punching bag & interaction animation tables (loaded from discord_rpc_data)
local GYM_WORKOUT_ANIMS: { AnimDictEntry } = if PreviewData ~= nil and type(PreviewData.GYM_WORKOUT_ANIMS) == "table"
    then PreviewData.GYM_WORKOUT_ANIMS
    else {}
local PUNCHING_BAG_ANIMS: { AnimDictEntry } = if PreviewData ~= nil and type(PreviewData.PUNCHING_BAG_ANIMS) == "table"
    then PreviewData.PUNCHING_BAG_ANIMS
    else {}
local INTERACTION_ANIMS: { LabeledAnimEntry } = if PreviewData ~= nil and type(PreviewData.INTERACTION_ANIMS) == "table"
    then PreviewData.INTERACTION_ANIMS
    else {}

local function is_playing_anim_group(ped: any, entries: { AnimDictEntry }): boolean
    for _, entry in ipairs(entries) do
        local ok_dl, loaded = pcall(vise.native.call, "STREAMING::HAS_ANIM_DICT_LOADED", "u32->b", entry.dict)
        if ok_dl and loaded == true then
            for _, clip_hash in ipairs(entry.clips) do
                local ok_pa, playing = pcall(vise.native.call, "ENTITY::IS_ENTITY_PLAYING_ANIM", "h,u32,u32,i32->b", ped, entry.dict, clip_hash, 3)
                if ok_pa and playing == true then
                    return true
                end
            end
        end
    end
    return false
end

local function find_playing_interaction(ped: any): string?
    for _, entry in ipairs(INTERACTION_ANIMS) do
        local ok_dl, loaded = pcall(vise.native.call, "STREAMING::HAS_ANIM_DICT_LOADED", "u32->b", entry.dict)
        if ok_dl and loaded == true then
            for _, clip_hash in ipairs(entry.clips) do
                local ok_pa, playing = pcall(vise.native.call, "ENTITY::IS_ENTITY_PLAYING_ANIM", "h,u32,u32,i32->b", ped, entry.dict, clip_hash, 3)
                if ok_pa and playing == true then
                    return entry.label
                end
            end
        end
    end
    return nil
end

-- Verified GTA VI 1.0.2.1 playable minigame/arcade character ped models (64-bit mm3_64)
local MINIGAME_PED_MODEL_BY_HASH: { [string]: string } = {
    ["0X7FF67E392D62AF11"] = "Playing Tenebrae Lux (JoySystem)", -- vise-validate: model-hash
}

-- ---------------------------------------------------------------------------
-- 1. Persistent user configuration (stored in .data/discord_rpc.json)
-- ---------------------------------------------------------------------------

local saved_cfg_tbl: { [string]: any }? = (function(): { [string]: any }?
    local t = vise.storage.get("cfg")
    if type(t) == "table" then
        return t :: { [string]: any }
    end
    return nil
end)()

local function read_cfg_val(field: string, legacy_key: string): any
    if saved_cfg_tbl ~= nil and saved_cfg_tbl[field] ~= nil then
        return saved_cfg_tbl[field]
    end
    return vise.storage.get(legacy_key)
end

local function load_bool(key: string, fallback: boolean): boolean
    local field = string.gsub(key, "^cfg_", "")
    local v = read_cfg_val(field, key)
    if type(v) == "boolean" then
        return v
    end
    return fallback
end

local function load_icon_option(): number
    local v = read_cfg_val("icon_option", "cfg_icon_option")
    if type(v) == "number" then
        local n = math.floor(v)
        if n >= 1 and n <= 6 then
            return n
        end
    end
    return 1
end

local function load_character_icon_style(): number
    local v = read_cfg_val("character_icon_style", "cfg_character_icon_style")
    if type(v) == "number" then
        local n = math.floor(v)
        if n >= 1 and n <= 6 then
            return n
        end
    end
    return 1
end

local function load_song_service(): number
    local v = read_cfg_val("song_button_service", "cfg_song_button_service")
    if type(v) == "number" then
        local n = math.floor(v)
        if n >= 1 and n <= 5 then
            return n
        end
    end
    return 1
end

local cfg = {
    enabled = load_bool("cfg_enabled", true),
    show_mission = load_bool("cfg_show_mission", true),
    show_chapter = load_bool("cfg_show_chapter", true),
    show_progress = load_bool("cfg_show_progress", false),
    show_location = load_bool("cfg_show_location", true),
    show_precise_location = load_bool("cfg_show_precise_location", true),
    show_character = load_bool("cfg_show_character", false),
    show_character_icon = load_bool("cfg_show_character_icon", true),
    character_icon_style = load_character_icon_style(),
    solo_character_icon = load_bool("cfg_solo_character_icon", false),
    icon_option = load_icon_option(),
    use_official_app_id = load_bool("cfg_use_official_app_id", false),
    show_runner_logo = load_bool("cfg_show_runner_logo", false),
    show_activity = load_bool("cfg_show_activity", true),
    show_vehicle = load_bool("cfg_show_vehicle", true),
    show_menu_state = load_bool("cfg_show_menu_state", true),
    show_button_1 = load_bool("cfg_show_button_1", true),
    show_button_2 = load_bool("cfg_show_button_2", false),
    button_2_use_runner = load_bool("cfg_button_2_use_runner", true),
    show_wanted = load_bool("cfg_show_wanted", true),
    show_radio = load_bool("cfg_show_radio", true),
    radio_listening_mode = load_bool("cfg_radio_listening_mode", true),
    radio_station_icon = load_bool("cfg_radio_station_icon", true),
    show_song_cover_art = load_bool("cfg_show_song_cover_art", false),
    show_song_button = load_bool("cfg_show_song_button", false),
    song_button_service = load_song_service(),
    show_clock = load_bool("cfg_show_clock", false),
    use_12h_clock = load_bool("cfg_use_12h_clock", true),
    show_weather = load_bool("cfg_show_weather", false),
    show_money = load_bool("cfg_show_money", false),
    show_speed = load_bool("cfg_show_speed", false),
    show_elapsed = load_bool("cfg_show_elapsed", true),
    use_mph = load_bool("cfg_use_mph", true),
    check_updates = load_bool("cfg_check_updates", true),
    show_phone_app = load_bool("cfg_show_phone_app", true),
    phone_sounds = load_bool("cfg_phone_sounds", true),
    phone_vibrate = load_bool("cfg_phone_vibrate", true),
    phone_theme = (function(): number
        local v = read_cfg_val("phone_theme", "cfg_phone_theme")
        if type(v) == "number" then
            local n = math.floor(v)
            if n >= 1 and n <= 6 then
                return n
            end
        end
        return 1
    end)(),
    phone_wp_file = (function(): string
        local v = read_cfg_val("phone_wp_file", "cfg_phone_wp_file")
        return if type(v) == "string" then v else ""
    end)(),
    phone_wp_seq = (function(): number
        local v = read_cfg_val("phone_wp_seq", "cfg_phone_wp_seq")
        return if type(v) == "number" and v >= 0 then math.floor(v) else 0
    end)(),
}

local PRESET_FIELDS: { string } = {
    "show_mission",
    "show_chapter",
    "show_progress",
    "show_location",
    "show_precise_location",
    "show_character",
    "show_character_icon",
    "icon_option",
    "show_runner_logo",
    "show_activity",
    "show_vehicle",
    "show_menu_state",
    "show_button_1",
    "show_button_2",
    "button_2_use_runner",
    "show_wanted",
    "show_radio",
    "radio_listening_mode",
    "radio_station_icon",
    "show_song_cover_art",
    "show_song_button",
    "song_button_service",
    "show_clock",
    "use_12h_clock",
    "show_weather",
    "show_money",
    "show_speed",
    "show_elapsed",
    "use_mph",
}

local SETTINGS_PRESETS: { [string]: { [string]: any } } = if PreviewData ~= nil and type(PreviewData.SETTINGS_PRESETS) == "table"
    then PreviewData.SETTINGS_PRESETS
    else { default = table.clone(cfg) }

local PRESET_ORDER: { { id: string, label: string } } = {
    { id = "default", label = "Default" },
    { id = "minimal", label = "Minimal" },
    { id = "max", label = "Max" },
    { id = "streamer", label = "Streamer" },
}

local reset_confirm_s = 0.0
local pending_save_cfg = false

local function snapshot_cfg(): { [string]: any }
    local snap: { [string]: any } = {}
    for i = 1, #PRESET_FIELDS do
        local f = PRESET_FIELDS[i]
        snap[f] = (cfg :: any)[f]
    end
    return snap
end

local active_preset: string = (function()
    local v = read_cfg_val("active_preset", "cfg_active_preset")
    if v == "minimal" or v == "max" or v == "streamer" or v == "default" then
        return v
    end
    return "default"
end)()

-- Stores the user's editable Default settings so switching to Minimal/Max/Streamer never overwrites them
local user_default_cfg: { [string]: any } = (function()
    local v = read_cfg_val("user_default", "cfg_user_default")
    if type(v) ~= "table" then
        v = vise.storage.get("cfg_custom_preset")
    end
    if type(v) == "table" then
        local out = snapshot_cfg()
        for i = 1, #PRESET_FIELDS do
            local f = PRESET_FIELDS[i]
            local sv = (v :: any)[f]
            if sv ~= nil then
                out[f] = sv
            end
        end
        return out
    end
    return snapshot_cfg()
end)()

local function apply_settings_preset(id: string)
    if active_preset == "default" and id ~= "default" then
        user_default_cfg = snapshot_cfg()
    end
    local src = if id == "default" then user_default_cfg else SETTINGS_PRESETS[id]
    if src == nil then
        return
    end
    for i = 1, #PRESET_FIELDS do
        local f = PRESET_FIELDS[i]
        local val = src[f]
        if val ~= nil then
            (cfg :: any)[f] = val
        end
    end
    active_preset = id
    reset_confirm_s = 0.0
    pending_save_cfg = true
end

local function restore_factory_defaults()
    local factory = SETTINGS_PRESETS.default
    for i = 1, #PRESET_FIELDS do
        local f = PRESET_FIELDS[i]
        local val = factory[f]
        if val ~= nil then
            (cfg :: any)[f] = val
        end
    end
    cfg.use_official_app_id = false
    cfg.character_icon_style = 1
    cfg.solo_character_icon = false
    user_default_cfg = snapshot_cfg()
    active_preset = "default"
    reset_confirm_s = 0.0
    pending_save_cfg = true
end

local function on_manual_cfg_change()
    if active_preset ~= "default" then
        return
    end
    user_default_cfg = snapshot_cfg()
    pending_save_cfg = true
end

local function active_preset_label(): string
    for i = 1, #PRESET_ORDER do
        if PRESET_ORDER[i].id == active_preset then
            return PRESET_ORDER[i].label
        end
    end
    return "Default"
end

-- Single atomic vise.storage.set() call (replaces 34 separate synchronous disk writes; Issue #8)
local function persist_config()
    vise.storage.set("cfg", {
        active_preset = active_preset,
        user_default = user_default_cfg,
        enabled = cfg.enabled,
        show_mission = cfg.show_mission,
        show_chapter = cfg.show_chapter,
        show_progress = cfg.show_progress,
        show_location = cfg.show_location,
        show_precise_location = cfg.show_precise_location,
        show_character = cfg.show_character,
        show_character_icon = cfg.show_character_icon,
        character_icon_style = cfg.character_icon_style,
        solo_character_icon = cfg.solo_character_icon,
        icon_option = cfg.icon_option,
        use_official_app_id = cfg.use_official_app_id,
        show_runner_logo = cfg.show_runner_logo,
        show_activity = cfg.show_activity,
        show_vehicle = cfg.show_vehicle,
        show_menu_state = cfg.show_menu_state,
        show_button_1 = cfg.show_button_1,
        show_button_2 = cfg.show_button_2,
        button_2_use_runner = cfg.button_2_use_runner,
        show_wanted = cfg.show_wanted,
        show_radio = cfg.show_radio,
        radio_listening_mode = cfg.radio_listening_mode,
        radio_station_icon = cfg.radio_station_icon,
        show_song_cover_art = cfg.show_song_cover_art,
        show_song_button = cfg.show_song_button,
        song_button_service = cfg.song_button_service,
        show_clock = cfg.show_clock,
        use_12h_clock = cfg.use_12h_clock,
        show_weather = cfg.show_weather,
        show_money = cfg.show_money,
        show_speed = cfg.show_speed,
        show_elapsed = cfg.show_elapsed,
        use_mph = cfg.use_mph,
        check_updates = cfg.check_updates,
        show_phone_app = cfg.show_phone_app,
        phone_sounds = cfg.phone_sounds,
        phone_vibrate = cfg.phone_vibrate,
        phone_theme = cfg.phone_theme,
        phone_wp_file = cfg.phone_wp_file,
        phone_wp_seq = cfg.phone_wp_seq,
    })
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
    active_mission = "",
    last_mission = "",
    story_chapter = 0,
    save_write_count = "",
    in_vehicle = false,
    is_passenger = false,
    in_cutscene = false,
    vehicle_model = "",
    vehicle_addon_name = "",
    vehicle_addon_maker = "",
    vehicle_addon_category = "",
    paused = false,
    loading = false,
    initial_loading = false,
    phone_open = false,
    on_call = false,
    phone_ringing = false,
    phone_app = "",
    switching_char = false,
    wasted = false,
    busted = false,
    in_shootout = false,
    in_melee = false,
    in_race = false,
    in_mod_shop = false,
    minigame = "",
    mod_source = "",
    mod_details = "",
    mod_state = "",
    mod_activity = "",
    mod_song = "",
    mod_artist = "",
    mod_station = "",
    mod_song_elapsed = 0.0,
    mod_song_duration = 0.0,
    mod_song_url = "",
    weather_hash = 0,
    radio_station = "",
    radio_hash = 0,
    radio_track_hash = 0,
    radio_song_text_hash = 0,
    radio_track_time = 0.0,
    radio_track_duration = 0.0,
    activity = "Exploring",
    region = "Leonida",
    landmark = "Leonida",
    interior_id = 0,
    x = 0.0,
    y = 0.0,
    z = 0.0,
    wanted_level = 0,
    money = -1,
    clock_h = 0,
    clock_m = 0,
    speed_mph = 0,
    speed_kph = 0,
    seq = 0,
    uptime_s = 0,
    update_check_req = 0,
    feedback_req = 0,
    feedback_cat = "",
    custom_img_req = 0,
    custom_img_action = "",
}

local poll_accum_s = POLL_INTERVAL_S - 0.15
local heartbeat_accum_s = 0.0
local shoot_check_accum_s = 0.0
local shootout_timer_s = 0.0
local basketball_timer_s = 0.0
local workout_timer_s = 0.0
local interaction_timer_s = 0.0
local last_interaction_label = ""
local last_interaction_x = 0.0
local last_interaction_y = 0.0
local call_state_stale = false
local cached_ped: any = nil
local uptime_s = 0.0
local online_uptime_s = 0.0
local last_signature = ""

-- Native GTA VI update toast state (written by gta6_rpc.py while idle; shown once per version)
local pending_update_ver: string = (function(): string
    local v = vise.storage.get("bridge_update_latest")
    return if type(v) == "string" then v else ""
end)()
local toasted_update_ver: string = (function(): string
    local v = vise.storage.get("bridge_update_toasted")
    return if type(v) == "string" then v else ""
end)()
local update_toast_checked = false
local pending_test_update_popup = false
local pending_manual_update_check = false
local pending_feedback_cat = ""
local pending_custom_img_action = ""

-- Dynamic VISE Story Flow catalog (populated at runtime from vise.story.list_missions; zero mission titles hardcoded)
type StoryMissionEntry = {
    title: string,
    category: string,
    chapter: number,
    order: number,
}

local STORY_CATEGORY_PRIORITY: { [string]: number } = {
    Story = 4,
    Contact = 3,
    Character = 2,
    Task = 1,
}

local story_catalog_loaded = false
local story_catalog_next_try_s = 0.0
local story_catalog_by_node: { [number]: StoryMissionEntry } = {}
local freeroam_flow_nodes: { [number]: boolean } = {}
local has_freeroam_baseline = false
local was_in_mission = false
local prev_active_mission = ""
local last_flow_cnt = -1
local last_flow_in_mission = false
local last_flow_scan_s = -999.0
local last_flow_refresh_s = -999.0

local function ensure_story_catalog(story_api: any)
    if story_catalog_loaded or uptime_s < story_catalog_next_try_s then
        return
    end
    if type(story_api) ~= "table" or type(story_api.list_missions) ~= "function" then
        story_catalog_loaded = true
        return
    end
    local ok, list = pcall(story_api.list_missions)
    if ok and type(list) == "table" and #list > 0 then
        local map: { [number]: StoryMissionEntry } = {}
        for i = 1, #list do
            local entry = list[i]
            if type(entry) == "table" and type(entry.node) == "number" and entry.node ~= 0 then
                map[entry.node] = {
                    title = if type(entry.title) == "string" then entry.title else "",
                    category = if type(entry.category) == "string" then entry.category else "",
                    chapter = if type(entry.chapter) == "number" then math.floor(entry.chapter) else 0,
                    order = i,
                }
            end
        end
        story_catalog_by_node = map
        story_catalog_loaded = true
    else
        story_catalog_next_try_s = uptime_s + 10.0
    end
end

local function reset_story_flow_tracking(clear_last_mission: boolean)
    freeroam_flow_nodes = {}
    has_freeroam_baseline = false
    was_in_mission = false
    prev_active_mission = ""
    last_flow_cnt = -1
    last_flow_in_mission = false
    last_flow_scan_s = -999.0
    last_flow_refresh_s = -999.0
    live.active_mission = ""
    live.story_chapter = 0
    if clear_last_mission then
        live.last_mission = ""
    end
end

-- VISE runtime diagnostics (Luau runtime version, ABI, platform, periodic tick perf)
local vise_luau_version_str = ""
local vise_abi_str = ""
local vise_platform_str = ""
local script_avg_ms = -1.0
local script_max_ms = -1.0
local script_mem_kb = -1
local sprite_cur = -1
local sprite_peak = -1
local sprite_cap = 0
local perf_sample_accum_s = 10.0

do
    local v_any = vise :: any
    if type(v_any.version) == "function" then
        local ok_v, v_info = pcall(v_any.version)
        if ok_v and type(v_info) == "table" then
            if type(v_info.version) == "string" then
                vise_luau_version_str = v_info.version
            end
            if type(v_info.abi_major) == "number" and type(v_info.abi_minor) == "number" then
                vise_abi_str = string.format("%d.%d", math.floor(v_info.abi_major), math.floor(v_info.abi_minor))
            end
        end
    end
    if type(v_any.platform) == "function" then
        local ok_p, plat = pcall(v_any.platform)
        if ok_p and type(plat) == "string" then
            vise_platform_str = plat
        end
    end
end

local function sample_script_perf()
    local perf_api = (vise :: any).perf
    if type(perf_api) == "table" and type(perf_api.stats) == "function" then
        local ok_st, stats = pcall(perf_api.stats)
        if ok_st and type(stats) == "table" and type(stats.scripts) == "table" then
            for i = 1, #stats.scripts do
                local s = stats.scripts[i]
                if type(s) == "table" and type(s.name) == "string" and string.find(string.lower(s.name), "discord_rpc", 1, true) ~= nil then
                    if type(s.avg_ms) == "number" then
                        script_avg_ms = math.floor(s.avg_ms * 100.0 + 0.5) / 100.0
                    end
                    if type(s.max_ms) == "number" then
                        script_max_ms = math.floor(s.max_ms * 100.0 + 0.5) / 100.0
                    end
                    if type(s.memory_kb) == "number" then
                        script_mem_kb = math.floor(s.memory_kb + 0.5)
                    end
                    break
                end
            end
        end
    end
    local gui_api = (vise :: any).gameui
    if type(gui_api) == "table" and type(gui_api.sprite_budget) == "function" then
        local ok_sb, sb = pcall(gui_api.sprite_budget)
        if ok_sb and type(sb) == "table" then
            if type(sb.current) == "number" then
                sprite_cur = math.floor(sb.current + 0.5)
            end
            if type(sb.peak) == "number" then
                sprite_peak = math.floor(sb.peak + 0.5)
            end
            if type(sb.cap) == "number" then
                sprite_cap = math.floor(sb.cap + 0.5)
            end
        end
    end
end

-- Custom / Add-On Vehicle cache via vise.vehicle_addons.list() (VISE 0.9.5+)
type AddonVehicleInfo = {
    name: string,
    maker: string,
    category: string,
}

local addon_vehicles_by_hash: { [string]: AddonVehicleInfo } = {}
local addon_vehicles_loaded = false
local addon_vehicles_last_refresh_s = -999.0

local function normalize_model_hash_key(raw: string): string
    local s = string.upper(string.gsub(raw, "^0[xX]", ""))
    s = string.gsub(s, "^0+", "")
    return if s == "" then "0" else s
end

local function refresh_addon_vehicles(force: boolean)
    local va_api = (vise :: any).vehicle_addons
    if type(va_api) ~= "table" or type(va_api.list) ~= "function" then
        addon_vehicles_loaded = true
        return
    end
    if addon_vehicles_loaded and not force and (uptime_s - addon_vehicles_last_refresh_s) < 60.0 then
        return
    end
    addon_vehicles_last_refresh_s = uptime_s
    local ok_va, list = pcall(va_api.list)
    if not ok_va or type(list) ~= "table" then
        return
    end
    local map: { [string]: AddonVehicleInfo } = {}
    for i = 1, #list do
        local item = list[i]
        if type(item) == "table" and type(item.hash) == "string" and item.hash ~= "" then
            local nm = ""
            if type(item.name) == "string" and item.name ~= "" then
                nm = item.name
            elseif type(item.model) == "string" and item.model ~= "" then
                nm = item.model
            elseif type(item.id) == "string" and item.id ~= "" then
                nm = item.id
            end
            if nm ~= "" then
                map[normalize_model_hash_key(item.hash)] = {
                    name = nm,
                    maker = if type(item.maker) == "string" then item.maker else "",
                    category = if type(item.category) == "string" then item.category else "",
                }
            end
        end
    end
    addon_vehicles_by_hash = map
    addon_vehicles_loaded = true
end

local function lookup_addon_vehicle(model_hash: string): (string, string, string)
    if model_hash == "" then
        return "", "", ""
    end
    if not addon_vehicles_loaded then
        refresh_addon_vehicles(true)
    end
    local key = normalize_model_hash_key(model_hash)
    local hit = addon_vehicles_by_hash[key]
    if hit == nil and (uptime_s - addon_vehicles_last_refresh_s) >= 60.0 then
        refresh_addon_vehicles(false)
        hit = addon_vehicles_by_hash[key]
    end
    if hit ~= nil then
        return hit.name, hit.maker, hit.category
    end
    return "", "", ""
end

-- In-game Discord x VI logo texture (loaded lazily once after world load; retries with backoff if PNG not ready yet)
local rpc_logo_attempts = 0
local rpc_logo_next_try_s = 0.0
local rpc_logo_pic_key: string? = nil
local rpc_logo_last_err = ""

local function ensure_rpc_logo_key(): string?
    if rpc_logo_pic_key ~= nil then
        return rpc_logo_pic_key
    end
    if rpc_logo_attempts >= 3 or uptime_s < rpc_logo_next_try_s then
        return nil
    end
    if not live.online or live.initial_loading or live.loading then
        return nil
    end
    rpc_logo_attempts += 1
    rpc_logo_next_try_s = uptime_s + 5.0
    local gui = (vise :: any).gameui
    if type(gui) == "table" and type(gui.picture_load) == "function" then
        local logo_paths = if (vise :: any).mod ~= nil
            then { "@/assets/discord_rpc_logo.png", "discord_rpc_logo.png", "assets/discord_rpc_logo.png" }
            else { "discord_rpc_logo.png", "@/assets/discord_rpc_logo.png", "assets/discord_rpc_logo.png" }
        for _, lp in ipairs(logo_paths) do
            local ok_pl, key, reason = pcall(gui.picture_load, lp, "gta6_discord_rpc_logo")
            if ok_pl and type(key) == "string" and key ~= "" then
                rpc_logo_pic_key = key
                rpc_logo_last_err = ""
                break
            elseif ok_pl and reason ~= nil then
                rpc_logo_last_err = tostring(reason)
            end
        end
    end
    return rpc_logo_pic_key
end

local function show_card_notice(body: string, seconds: number?): boolean
    local gui = (vise :: any).gameui
    if type(gui) ~= "table" or type(gui.notice) ~= "function" then
        return false
    end
    local dur = seconds or 8.0
    local icon_key = ensure_rpc_logo_key()
    local ok_nt, nid = pcall(gui.notice, "card", "GTA VI Rich Presence", body, icon_key, dur)
    if ok_nt and type(nid) == "number" then
        return true
    end
    local ok_fb, nid_fb = pcall(gui.notice, "toast", "GTA VI Rich Presence", body, icon_key, dur)
    return ok_fb and type(nid_fb) == "number"
end

local function show_update_notice(ver: string): boolean
    return show_card_notice("v" .. ver .. " is out on GitHub, PortWatch & VISE!", 8.0)
end

-- Mod-to-Mod Rich Presence API (vise.exports + vise.events for Luau & C++ ASI mods)
type ModActivityEntry = {
    source: string,
    details: string,
    state: string,
    activity: string,
    song: string,
    artist: string,
    station: string,
    song_elapsed: number,
    song_duration: number,
    song_started_at: number,
    song_url: string,
    priority: number,
    expires_at: number,
}

local mod_activities: { [string]: ModActivityEntry } = {}
local mod_activity_dirty = false
local event_tokens: { number } = {}
local PROVIDED_EXPORTS: { string } = {
    "discord_rpc.set_activity",
    "discord_rpc.clear_activity",
    "discord_rpc.get_state",
}

local function sanitize_mod_text(val: any, max_len: number): string
    if type(val) ~= "string" then
        return ""
    end
    local s = string.gsub(val, "[%c]+", " ")
    s = string.gsub(s, "^%s+", "")
    s = string.gsub(s, "%s+$", "")
    if #s > max_len then
        s = string.sub(s, 1, max_len)
    end
    return s
end

local function sanitize_mod_url(val: any): string
    local s = sanitize_mod_text(val, 200)
    if string.sub(s, 1, 8) == "https://" and string.find(s, "%s") == nil then
        return s
    end
    return ""
end

local function set_mod_activity(opts: any): boolean
    if type(opts) ~= "table" then
        return false
    end
    local src = sanitize_mod_text(opts.source, 48)
    if src == "" then
        src = "mod"
    end
    local details_txt = sanitize_mod_text(opts.details, 96)
    local state_txt = sanitize_mod_text(opts.state, 96)
    local act_txt = sanitize_mod_text(opts.activity, 48)
    local song_txt = sanitize_mod_text(opts.song, 80)
    local artist_txt = sanitize_mod_text(opts.artist, 80)
    local station_txt = sanitize_mod_text(opts.station, 48)
    local url_txt = sanitize_mod_url(opts.url)
    if details_txt == "" and state_txt == "" and act_txt == "" and song_txt == "" and station_txt == "" then
        mod_activities[src] = nil
        mod_activity_dirty = true
        return true
    end
    local prio = if type(opts.priority) == "number" then opts.priority else 0
    local ttl = if type(opts.ttl_sec) == "number" then opts.ttl_sec else 30.0
    if ttl < 1.0 then
        ttl = 1.0
    elseif ttl > 600.0 then
        ttl = 600.0
    end
    local dur = if type(opts.duration_sec) == "number" and opts.duration_sec > 0.0 and opts.duration_sec < 86400.0 then opts.duration_sec else 0.0
    local elap = if type(opts.elapsed_sec) == "number" and opts.elapsed_sec >= 0.0 and opts.elapsed_sec < 86400.0 then opts.elapsed_sec else 0.0
    mod_activities[src] = {
        source = src,
        details = details_txt,
        state = state_txt,
        activity = act_txt,
        song = song_txt,
        artist = artist_txt,
        station = station_txt,
        song_elapsed = elap,
        song_duration = dur,
        song_started_at = uptime_s,
        song_url = url_txt,
        priority = prio,
        expires_at = uptime_s + ttl,
    }
    mod_activity_dirty = true
    return true
end

local function clear_mod_activity(source_or_opts: any): boolean
    local src = ""
    if type(source_or_opts) == "string" then
        src = sanitize_mod_text(source_or_opts, 48)
    elseif type(source_or_opts) == "table" and type(source_or_opts.source) == "string" then
        src = sanitize_mod_text(source_or_opts.source, 48)
    end
    if src ~= "" then
        mod_activities[src] = nil
    else
        mod_activities = {}
    end
    mod_activity_dirty = true
    return true
end

local function resolve_active_mod_activity(): (string, string, string, string, string, string, string, number, number, string)
    local best: ModActivityEntry? = nil
    for k, entry in pairs(mod_activities) do
        if entry.expires_at <= uptime_s then
            mod_activities[k] = nil
        elseif best == nil or entry.priority > best.priority or (entry.priority == best.priority and entry.expires_at > best.expires_at) then
            best = entry
        end
    end
    if best ~= nil then
        local live_elap = best.song_elapsed
        if best.song ~= "" and best.song_duration > 0.0 then
            live_elap = math.min(best.song_duration, best.song_elapsed + math.max(0.0, uptime_s - best.song_started_at))
        end
        return best.source, best.details, best.state, best.activity, best.song, best.artist, best.station, live_elap, best.song_duration, best.song_url
    end
    return "", "", "", "", "", "", "", 0.0, 0.0, ""
end

local function get_rpc_public_state(): { [string]: any }
    return {
        enabled = cfg.enabled,
        active_preset = active_preset,
        online = live.online,
        protagonist = live.protagonist,
        together = live.together,
        in_mission = live.in_mission,
        active_mission = live.active_mission,
        story_chapter = live.story_chapter,
        in_vehicle = live.in_vehicle,
        is_passenger = live.is_passenger,
        in_cutscene = live.in_cutscene,
        vehicle_model = live.vehicle_model,
        vehicle_addon_name = live.vehicle_addon_name,
        activity = live.activity,
        in_race = live.in_race,
        in_mod_shop = live.in_mod_shop,
        region = live.region,
        wanted_level = live.wanted_level,
        on_call = live.on_call,
        phone_ringing = live.phone_ringing,
        phone_app = live.phone_app,
    }
end

-- Hot-reload state preservation (vise.hot.take / keep) + exports & lifecycle events
do
    local v_any = vise :: any
    local hot_api = v_any.hot
    if type(hot_api) == "table" and type(hot_api.take) == "function" then
        local ok_ht, saved = pcall(hot_api.take)
        if ok_ht and type(saved) == "table" then
            if type(saved.freeroam_flow_nodes) == "table" then
                freeroam_flow_nodes = saved.freeroam_flow_nodes
            end
            if type(saved.has_freeroam_baseline) == "boolean" then
                has_freeroam_baseline = saved.has_freeroam_baseline
            end
            if type(saved.was_in_mission) == "boolean" then
                was_in_mission = saved.was_in_mission
            end
            if type(saved.prev_active_mission) == "string" then
                prev_active_mission = saved.prev_active_mission
            end
            if type(saved.active_mission) == "string" then
                live.active_mission = saved.active_mission
            end
            if type(saved.last_mission) == "string" then
                live.last_mission = saved.last_mission
            end
            if type(saved.story_chapter) == "number" then
                live.story_chapter = saved.story_chapter
            end
            if type(saved.workout_timer_s) == "number" then
                workout_timer_s = math.max(0.0, saved.workout_timer_s)
            end
            if type(saved.basketball_timer_s) == "number" then
                basketball_timer_s = math.max(0.0, saved.basketball_timer_s)
            end
            if type(saved.online_uptime_s) == "number" then
                online_uptime_s = math.max(0.0, saved.online_uptime_s)
            end
            if type(saved.update_toast_checked) == "boolean" then
                update_toast_checked = saved.update_toast_checked
            end
            if type(saved.mod_activities) == "table" then
                local saved_up = if type(saved.uptime_s) == "number" then saved.uptime_s else 0.0
                for k, entry in pairs(saved.mod_activities) do
                    if type(k) == "string" and type(entry) == "table" and type(entry.expires_at) == "number" then
                        local rem = entry.expires_at - saved_up
                        if rem > 0.5 then
                            local s_dur = if type(entry.song_duration) == "number" then entry.song_duration else 0.0
                            local s_elap = if type(entry.song_elapsed) == "number" then entry.song_elapsed else 0.0
                            local s_start = if type(entry.song_started_at) == "number" then entry.song_started_at else saved_up
                            if s_dur > 0.0 then
                                s_elap = math.min(s_dur, s_elap + math.max(0.0, saved_up - s_start))
                            end
                            mod_activities[k] = {
                                source = if type(entry.source) == "string" then entry.source else k,
                                details = if type(entry.details) == "string" then entry.details else "",
                                state = if type(entry.state) == "string" then entry.state else "",
                                activity = if type(entry.activity) == "string" then entry.activity else "",
                                song = if type(entry.song) == "string" then entry.song else "",
                                artist = if type(entry.artist) == "string" then entry.artist else "",
                                station = if type(entry.station) == "string" then entry.station else "",
                                song_elapsed = s_elap,
                                song_duration = s_dur,
                                song_started_at = 0.0,
                                song_url = if type(entry.song_url) == "string" then entry.song_url else "",
                                priority = if type(entry.priority) == "number" then entry.priority else 0,
                                expires_at = rem,
                            }
                        end
                    end
                end
            end
        end
    end
    if type(hot_api) == "table" and type(hot_api.keep) == "function" then
        pcall(hot_api.keep, function()
            return {
                freeroam_flow_nodes = freeroam_flow_nodes,
                has_freeroam_baseline = has_freeroam_baseline,
                was_in_mission = was_in_mission,
                prev_active_mission = prev_active_mission,
                active_mission = live.active_mission,
                last_mission = live.last_mission,
                story_chapter = live.story_chapter,
                workout_timer_s = workout_timer_s,
                basketball_timer_s = basketball_timer_s,
                online_uptime_s = online_uptime_s,
                update_toast_checked = update_toast_checked,
                mod_activities = mod_activities,
                uptime_s = uptime_s,
            }
        end)
    end
    local exports_api = v_any.exports
    if type(exports_api) == "table" and type(exports_api.provide) == "function" then
        pcall(exports_api.provide, "discord_rpc.set_activity", set_mod_activity)
        pcall(exports_api.provide, "discord_rpc.clear_activity", clear_mod_activity)
        pcall(exports_api.provide, "discord_rpc.get_state", get_rpc_public_state)
    end
    local events_api = v_any.events
    if type(events_api) == "table" and type(events_api.on) == "function" then
        local ok_ng, tok_ng = pcall(events_api.on, "vise.save.new_game", function()
            reset_story_flow_tracking(true)
        end)
        if ok_ng and type(tok_ng) == "number" then
            table.insert(event_tokens, tok_ng)
        end
        local ok_sa, tok_sa = pcall(events_api.on, "discord_rpc:set_activity", function(payload: any)
            set_mod_activity(payload)
        end)
        if ok_sa and type(tok_sa) == "number" then
            table.insert(event_tokens, tok_sa)
        end
        local ok_ca, tok_ca = pcall(events_api.on, "discord_rpc:clear_activity", function(payload: any)
            clear_mod_activity(payload)
        end)
        if ok_ca and type(tok_ca) == "number" then
            table.insert(event_tokens, tok_ca)
        end
    end
end

local mod_shop_last_ts = -1000.0
local mod_shop_x = 0.0
local mod_shop_y = 0.0

-- Subscribe to VISE v1.1.0+ native mod shop event (`vise:vehicle_shop`) & mod-to-mod events
do
    local events_api = (vise :: any).events
    if type(events_api) == "table" and type(events_api.on) == "function" then
        local ok_vs, tok_vs = pcall(events_api.on, "vise:vehicle_shop", function(_payload: any)
            if live.online and cfg.show_activity then
                mod_shop_last_ts = uptime_s
                mod_shop_x = live.x
                mod_shop_y = live.y
                live.in_mod_shop = true
            end
        end)
        if ok_vs and type(tok_vs) == "number" then
            table.insert(event_tokens, tok_vs)
        end
    end
end

-- Demo presets for taking screenshots / testing RPC states (loaded from discord_rpc_data; 0 = live game)
type DemoPreset = {
    label: string,
    short: string,
    protagonist: string,
    together: boolean,
    in_mission: boolean,
    paused: boolean,
    loading: boolean,
    in_vehicle: boolean,
    in_mod_shop: boolean?,
    vehicle_model: string?,
    vehicle_name: string?,
    phone_open: boolean?,
    on_call: boolean?,
    wasted: boolean?,
    busted: boolean?,
    in_shootout: boolean?,
    minigame: string?,
    weather_hash: number?,
    radio_station: string?,
    radio_track_hash: number?,
    radio_track_time: number?,
    radio_track_duration: number?,
    activity: string,
    region: string,
    x: number,
    y: number,
    z: number,
    wanted_level: number,
    clock_h: number?,
    clock_m: number?,
    speed_mph: number,
    speed_kph: number,
    icon_option: number?,
    hide_buttons: boolean?,
    show_runner_logo: boolean?,
    show_button_2: boolean?,
    show_character: boolean?,
    show_progress: boolean?,
    show_clock: boolean?,
    show_weather: boolean?,
    show_speed: boolean?,
    show_radio: boolean?,
    listening_mode: boolean?,
    radio_station_icon: boolean?,
}

local DEMO_PRESETS: { DemoPreset } = (function(): { DemoPreset }
    local raw = if PreviewData ~= nil and type(PreviewData.DEMO_PRESETS) == "table"
        then PreviewData.DEMO_PRESETS
        else {}
    local out: { DemoPreset } = {}
    for _, entry in ipairs(raw) do
        local copy = table.clone(entry)
        if type(copy.vehicle_name) == "string" and copy.vehicle_name ~= "" and (copy.vehicle_model == nil or copy.vehicle_model == "") then
            copy.vehicle_model = string.upper(vise.mm3_64(copy.vehicle_name))
        end
        table.insert(out, copy)
    end
    return out
end)()

local demo_preset_index = 0 -- 0 = Live Game
local demo_icon_override: number? = nil
local demo_radio_icon_override: boolean? = nil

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
            active_mission = "",
            last_mission = "",
            story_chapter = 0,
            save_write_count = "",
            in_vehicle = d.in_vehicle,
            is_passenger = false,
            in_cutscene = false,
            vehicle_model = d.vehicle_model or "",
            vehicle_addon_name = "",
            vehicle_addon_maker = "",
            vehicle_addon_category = "",
            paused = d.paused,
            loading = d.loading,
            initial_loading = false,
            phone_open = d.phone_open == true,
            on_call = d.on_call == true,
            phone_ringing = false,
            phone_app = "",
            switching_char = false,
            wasted = d.wasted == true,
            busted = d.busted == true,
            in_shootout = d.in_shootout == true,
            in_melee = false,
            in_race = false,
            in_mod_shop = d.in_mod_shop == true,
            minigame = d.minigame or "",
            mod_source = "",
            mod_details = "",
            mod_state = "",
            mod_activity = "",
            mod_song = "",
            mod_artist = "",
            mod_station = "",
            mod_song_elapsed = 0.0,
            mod_song_duration = 0.0,
            mod_song_url = "",
            weather_hash = d.weather_hash or 0,
            radio_station = d.radio_station or "",
            radio_hash = 0,
            radio_track_hash = d.radio_track_hash or 0,
            radio_song_text_hash = 0,
            radio_track_time = d.radio_track_time or 0.0,
            radio_track_duration = d.radio_track_duration or 0.0,
            demo_show_runner_logo = d.show_runner_logo == true,
            demo_show_button_2 = d.show_button_2 == true,
            demo_show_character = d.show_character == true,
            demo_show_progress = d.show_progress == true,
            demo_show_clock = d.show_clock == true,
            demo_show_weather = d.show_weather == true,
            demo_show_speed = d.show_speed == true,
            demo_show_radio = d.show_radio == true,
            demo_listening_mode = d.listening_mode == true,
            activity = d.activity,
            region = d.region,
            landmark = d.region,
            interior_id = 0,
            x = d.x,
            y = d.y,
            z = d.z,
            wanted_level = d.wanted_level,
            money = -1,
            clock_h = d.clock_h or 18,
            clock_m = d.clock_m or 45,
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
    -- Southern open waters below the Vice Keys island chain
    if y < -7350.0 or (x > -3900.0 and y < -6950.0) then
        return "Leonida Straits", "Leonida Straits"
    end

    local best_dist = math.huge
    local best_anchor: RegionAnchor? = nil
    for i = 1, #REGION_ANCHORS do
        local a = REGION_ANCHORS[i]
        local dx = x - a.x
        local dy = y - a.y
        local dist = math.sqrt(dx * dx + dy * dy)
        if dist <= a.radius and dist < best_dist then
            best_dist = dist
            best_anchor = a
        end
    end

    if best_anchor ~= nil then
        return best_anchor.region, best_anchor.name
    end

    -- Coarse geographic fallback across Leonida bounds
    if y < -6900.0 then
        return "Leonida Straits", "Leonida Straits"
    elseif y < -4600.0 then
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

local function format_clock(h: number, m: number, use_12h: boolean): string
    local hh = math.floor(h) % 24
    local mm = math.floor(m) % 60
    if use_12h then
        local ampm = if hh < 12 then "AM" else "PM"
        local h12 = hh % 12
        if h12 == 0 then
            h12 = 12
        end
        return string.format("%d:%02d %s", h12, mm, ampm)
    end
    return string.format("%02d:%02d", hh, mm)
end

local function format_preview(): (string, string)
    if not cfg.enabled then
        return "(RPC Paused)", "Turn on Discord RPC above"
    end

    local v = current_view()
    local eff_character = cfg.show_character or ((v :: any).demo_show_character == true)
    local eff_clock = cfg.show_clock or ((v :: any).demo_show_clock == true)
    local eff_weather = cfg.show_weather or ((v :: any).demo_show_weather == true)
    local eff_speed = cfg.show_speed or ((v :: any).demo_show_speed == true)
    local eff_radio = cfg.show_radio or ((v :: any).demo_show_radio == true)
    local eff_listening = cfg.radio_listening_mode or ((v :: any).demo_listening_mode == true)

    -- Exact precise place & vehicle parity with gta6_rpc.py via companion discord_rpc_data module
    local loc_prep = "in "
    local loc_name = v.region
    if cfg.show_location and cfg.show_precise_location and PreviewData ~= nil and type(PreviewData.lookup_place) == "function"
        and type(v.x) == "number" and type(v.y) == "number" and type(v.z) == "number" then
        local place = PreviewData.lookup_place(v.x, v.y, v.z)
        if type(place) == "string" and place ~= "" then
            loc_name = place
            loc_prep = "at "
        end
    end
    local function with_loc(prefix: string): string
        if cfg.show_location and loc_name ~= "" then
            return prefix .. " " .. loc_prep .. loc_name
        end
        return prefix
    end
    local veh_name: string? = nil
    local veh_verb: string? = nil
    if cfg.show_vehicle and v.in_vehicle then
        if type((v :: any).vehicle_addon_name) == "string" and (v :: any).vehicle_addon_name ~= "" then
            veh_name = (v :: any).vehicle_addon_name
        elseif PreviewData ~= nil and type(PreviewData.lookup_vehicle) == "function" and type(v.vehicle_model) == "string" and v.vehicle_model ~= "" then
            veh_name, veh_verb = PreviewData.lookup_vehicle(v.vehicle_model)
        end
    end
    local function veh_article(name: string): string
        local c = string.lower(string.sub(name, 1, 1))
        return if c == "a" or c == "e" or c == "i" or c == "o" or c == "u" then ("an " .. name) else ("a " .. name)
    end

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
    elseif cfg.show_activity and v.switching_char then
        line1 = "Switching Characters"
        is_menu_override = true
    elseif cfg.show_activity and v.in_cutscene then
        line1 = "In a Cutscene"
    elseif eff_listening and v.online and not v.paused and not v.loading and not v.initial_loading and not v.wasted and not v.busted and v.mod_song ~= "" then
        return v.mod_song, (if v.mod_artist ~= "" then v.mod_artist elseif v.mod_station ~= "" then v.mod_station else "Custom Radio")
    elseif eff_listening and v.online and not v.paused and not v.loading and not v.initial_loading and not v.wasted and not v.busted and v.radio_station ~= "" and (v.radio_track_hash ~= 0 or v.radio_song_text_hash ~= 0) then
        return "Listening to Radio Song", v.radio_station .. " (live track on Discord)"
    elseif cfg.show_activity and v.mod_details ~= "" then
        line1 = v.mod_details
    elseif cfg.show_activity and v.wasted then
        line1 = with_loc("Wasted")
        if eff_character and v.protagonist ~= "Unknown" then
            line1 = line1 .. " as " .. (if v.together then "Jason & Lucia" else v.protagonist)
        end
    elseif cfg.show_activity and v.busted then
        line1 = with_loc("Busted")
        if eff_character and v.protagonist ~= "Unknown" then
            line1 = line1 .. " as " .. (if v.together then "Jason & Lucia" else v.protagonist)
        end
    elseif cfg.show_activity and v.minigame ~= "" then
        line1 = v.minigame
    elseif cfg.show_activity and v.in_shootout then
        line1 = with_loc("In a Shootout")
        if eff_character and v.protagonist ~= "Unknown" then
            line1 = line1 .. " as " .. (if v.together then "Jason & Lucia" else v.protagonist)
        end
    elseif cfg.show_activity and v.in_melee then
        line1 = with_loc("In a Fight")
        if eff_character and v.protagonist ~= "Unknown" then
            line1 = line1 .. " as " .. (if v.together then "Jason & Lucia" else v.protagonist)
        end
    elseif cfg.show_activity and v.on_call then
        line1 = with_loc("On a Phone Call")
        if eff_character and v.protagonist ~= "Unknown" then
            line1 = line1 .. " as " .. (if v.together then "Jason & Lucia" else v.protagonist)
        end
    elseif cfg.show_activity and v.phone_ringing then
        line1 = with_loc("Incoming Call")
        if eff_character and v.protagonist ~= "Unknown" then
            line1 = line1 .. " as " .. (if v.together then "Jason & Lucia" else v.protagonist)
        end
    elseif cfg.show_activity and v.phone_open then
        local p_lbl = if v.phone_app ~= "" then ("Using " .. v.phone_app) else "On the Phone"
        line1 = with_loc(p_lbl)
        if eff_character and v.protagonist ~= "Unknown" then
            line1 = line1 .. " as " .. (if v.together then "Jason & Lucia" else v.protagonist)
        end
    elseif cfg.show_activity and v.mod_activity ~= "" then
        line1 = with_loc(v.mod_activity)
        if eff_character and v.protagonist ~= "Unknown" then
            line1 = line1 .. " as " .. (if v.together then "Jason & Lucia" else v.protagonist)
        end
    elseif cfg.show_activity and v.in_race then
        local r_base = if veh_name ~= nil then ("Racing " .. veh_article(veh_name)) else "Racing"
        line1 = with_loc(r_base)
        if eff_character and v.protagonist ~= "Unknown" then
            line1 = line1 .. " as " .. (if v.together then "Jason & Lucia" else v.protagonist)
        end
    elseif cfg.show_activity and (v :: any).in_mod_shop == true then
        local m_base = if veh_name ~= nil then ("Customizing " .. veh_article(veh_name)) else "Customizing a Vehicle"
        line1 = with_loc(m_base)
        if eff_character and v.protagonist ~= "Unknown" then
            line1 = line1 .. " as " .. (if v.together then "Jason & Lucia" else v.protagonist)
        end
    else
        if cfg.show_mission and v.in_mission then
            line1 = with_loc("On a Mission")
        elseif cfg.show_activity then
            if v.in_vehicle and veh_name ~= nil then
                local vbase: string
                if (v :: any).is_passenger == true then
                    vbase = "Riding in " .. veh_article(veh_name)
                elseif v.activity == "Flying" or veh_verb == "Flying" then
                    vbase = "Flying " .. veh_article(veh_name)
                elseif v.activity == "Boating" or veh_verb == "Boating" then
                    vbase = "Boating in " .. veh_article(veh_name)
                elseif veh_verb == "Riding" then
                    vbase = "Riding " .. veh_article(veh_name)
                else
                    vbase = "Driving " .. veh_article(veh_name)
                end
                if cfg.show_location and v.region ~= "" then
                    local vp = if v.activity == "Flying" or veh_verb == "Flying" then " over " else " in "
                    line1 = vbase .. vp .. v.region
                else
                    line1 = vbase
                end
            elseif cfg.show_location and loc_name ~= "" then
                if v.activity == "Flying" then
                    line1 = "Flying over " .. v.region
                elseif v.activity == "Skydiving" then
                    line1 = "Skydiving over " .. v.region
                elseif v.activity == "Parachuting" then
                    line1 = "Parachuting over " .. v.region
                elseif v.activity == "Boating" then
                    line1 = "Boating in " .. v.region
                elseif v.activity == "Diving" then
                    line1 = if v.region == "Leonida" then "Diving in the Ocean" else ("Diving in " .. v.region)
                elseif v.activity == "Swimming" then
                    line1 = if v.region == "Leonida" then "Swimming in the Ocean" else ("Swimming in " .. v.region)
                elseif v.activity == "Driving" then
                    line1 = "Driving in " .. v.region
                elseif loc_prep == "at " then
                    line1 = "Hanging Out at " .. loc_name
                else
                    line1 = "Exploring " .. loc_name
                end
            else
                line1 = if v.activity == "On Foot" then "Exploring Leonida" else v.activity
            end
        elseif cfg.show_location and loc_name ~= "" then
            line1 = (if loc_prep == "at " then "At " else "In ") .. loc_name
        end
        if eff_character and v.protagonist ~= "Unknown" then
            line1 = line1 .. " as " .. (if v.together then "Jason & Lucia" else v.protagonist)
        end
    end
    if not is_menu_override and not v.wasted and not v.busted and eff_speed and cfg.show_activity and v.in_vehicle then
        local spd = if cfg.use_mph then (tostring(v.speed_mph) .. " MPH") else (tostring(v.speed_kph) .. " KM/H")
        line1 = line1 .. " (" .. spd .. ")"
    end

    local bot_parts: { string } = {}
    if not is_menu_override and cfg.show_activity and v.mod_state ~= "" then
        table.insert(bot_parts, v.mod_state)
    end
    local money_str = ""
    if v.online and not v.initial_loading and not v.loading and cfg.show_money and type(v.money) == "number" and v.money >= 0 then
        local digits = tostring(math.floor(v.money))
        local with_commas = string.reverse((string.gsub(string.reverse(digits), "(%d%d%d)", "%1,")))
        if string.sub(with_commas, 1, 1) == "," then
            with_commas = string.sub(with_commas, 2)
        end
        money_str = "$" .. with_commas
    end
    local m_txt = if cfg.show_mission then (if v.in_mission and v.active_mission ~= "" then v.active_mission elseif v.last_mission ~= "" then v.last_mission else "") else ""
    if cfg.show_chapter and v.story_chapter >= 1 and v.story_chapter <= 5 then
        local ch_prefix = if (#bot_parts > 0 or m_txt ~= "" or money_str ~= "") then "Ch. " else "Chapter "
        table.insert(bot_parts, ch_prefix .. tostring(v.story_chapter))
    end
    if m_txt ~= "" then
        table.insert(bot_parts, m_txt)
    end
    if not is_menu_override and cfg.show_wanted and v.wanted_level > 0 then
        table.insert(bot_parts, string.rep("*", math.min(5, v.wanted_level)) .. " Wanted")
    end
    if not is_menu_override and not v.wasted and not v.busted and eff_radio and v.radio_station ~= "" then
        table.insert(bot_parts, "Radio: " .. v.radio_station)
    end
    if eff_clock then
        table.insert(bot_parts, format_clock(v.clock_h, v.clock_m, cfg.use_12h_clock))
    end
    if not is_menu_override and eff_weather and v.weather_hash ~= 0 then
        table.insert(bot_parts, "Weather")
    end
    if money_str ~= "" then
        local cand_l2 = if #bot_parts > 0 then (table.concat(bot_parts, " | ") .. " | " .. money_str) else money_str
        local cand_l1 = line1 .. " | " .. money_str
        if #cand_l2 > 34 and #cand_l1 <= 33 then
            line1 = cand_l1
        else
            table.insert(bot_parts, money_str)
        end
    end
    local line2 = if #bot_parts > 0 then table.concat(bot_parts, " | ") else "Story Progress"
    return line1, line2
end

local function write_live_snapshot()
    live.seq += 1
    live.uptime_s = math.floor(uptime_s)
    local v = current_view()
    local demo_p = if demo_preset_index >= 1 and demo_preset_index <= #DEMO_PRESETS then DEMO_PRESETS[demo_preset_index] else nil
    vise.storage.set("live", {
        active = live.active,
        demo = demo_p ~= nil,
        demo_hide_buttons = demo_p ~= nil and demo_p.hide_buttons == true,
        demo_show_runner_logo = demo_p ~= nil and demo_p.show_runner_logo == true,
        demo_show_button_2 = demo_p ~= nil and demo_p.show_button_2 == true,
        demo_show_character = demo_p ~= nil and demo_p.show_character == true,
        demo_show_progress = demo_p ~= nil and demo_p.show_progress == true,
        demo_icon_option = if demo_p ~= nil then (demo_icon_override or cfg.icon_option) else 0,
        demo_show_clock = demo_p ~= nil and demo_p.show_clock == true,
        demo_show_weather = demo_p ~= nil and demo_p.show_weather == true,
        demo_show_speed = demo_p ~= nil and demo_p.show_speed == true,
        demo_show_radio = demo_p ~= nil and demo_p.show_radio == true,
        demo_listening_mode = demo_p ~= nil and demo_p.listening_mode == true,
        demo_radio_station_icon = demo_p ~= nil and (if demo_radio_icon_override ~= nil then demo_radio_icon_override else (demo_p.radio_station_icon == true)),
        online = v.online,
        protagonist = v.protagonist,
        together = v.together,
        together_in_vehicle = v.together_in_vehicle,
        in_mission = v.in_mission,
        active_mission = v.active_mission,
        last_mission = v.last_mission,
        story_chapter = v.story_chapter,
        save_write_count = v.save_write_count,
        in_vehicle = v.in_vehicle,
        is_passenger = v.is_passenger,
        in_cutscene = v.in_cutscene,
        vehicle_model = v.vehicle_model,
        vehicle_addon_name = v.vehicle_addon_name,
        vehicle_addon_maker = v.vehicle_addon_maker,
        vehicle_addon_category = v.vehicle_addon_category,
        paused = v.paused,
        loading = v.loading,
        initial_loading = v.initial_loading,
        phone_open = v.phone_open,
        on_call = v.on_call,
        phone_ringing = v.phone_ringing,
        phone_app = v.phone_app,
        switching_char = v.switching_char,
        wasted = v.wasted,
        busted = v.busted,
        in_shootout = v.in_shootout,
        in_melee = v.in_melee,
        in_race = v.in_race,
        in_mod_shop = (v :: any).in_mod_shop == true,
        minigame = v.minigame,
        mod_source = v.mod_source,
        mod_details = v.mod_details,
        mod_state = v.mod_state,
        mod_activity = v.mod_activity,
        mod_song = v.mod_song,
        mod_artist = v.mod_artist,
        mod_station = v.mod_station,
        mod_song_elapsed = math.floor(v.mod_song_elapsed * 10.0 + 0.5) / 10.0,
        mod_song_duration = math.floor(v.mod_song_duration * 10.0 + 0.5) / 10.0,
        mod_song_url = v.mod_song_url,
        vise_luau_version = vise_luau_version_str,
        vise_abi = vise_abi_str,
        vise_platform = vise_platform_str,
        script_avg_ms = script_avg_ms,
        script_max_ms = script_max_ms,
        script_mem_kb = script_mem_kb,
        script_sprites = sprite_cur,
        script_sprites_peak = sprite_peak,
        script_sprites_cap = sprite_cap,
        weather_hash = v.weather_hash,
        radio_station = v.radio_station,
        radio_hash = v.radio_hash,
        radio_track_hash = v.radio_track_hash,
        radio_song_text_hash = v.radio_song_text_hash,
        radio_track_time = math.floor(v.radio_track_time * 10.0 + 0.5) / 10.0,
        radio_track_duration = math.floor(v.radio_track_duration * 10.0 + 0.5) / 10.0,
        activity = v.activity,
        region = v.region,
        landmark = v.landmark,
        interior_id = v.interior_id,
        x = math.floor(v.x * 10.0 + 0.5) / 10.0,
        y = math.floor(v.y * 10.0 + 0.5) / 10.0,
        z = math.floor(v.z * 10.0 + 0.5) / 10.0,
        wanted_level = v.wanted_level,
        money = v.money,
        clock_h = v.clock_h,
        clock_m = v.clock_m,
        speed_mph = v.speed_mph,
        speed_kph = v.speed_kph,
        seq = live.seq,
        uptime_s = live.uptime_s,
        update_check_req = live.update_check_req,
        feedback_req = live.feedback_req,
        feedback_cat = live.feedback_cat,
        custom_img_req = live.custom_img_req,
        custom_img_action = live.custom_img_action,
        heartbeat_s = HEARTBEAT_INTERVAL_S,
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

local ICON_LABELS: { string } = { "Full Logo", "VI Logo", "Cover Art", "Mono VI", "Postcard", "Custom" }
local CHARACTER_ICON_LABELS: { string } = { "Default", "Alternate", "Cutesie", "Mog", "Aesthetic", "Custom" }
local SONG_SERVICE_LABELS: { string } = { "Spotify", "YouTube Music", "Apple Music", "YouTube", "SoundCloud" }

local function demo_label(): string
    if demo_preset_index >= 1 and demo_preset_index <= #DEMO_PRESETS then
        return DEMO_PRESETS[demo_preset_index].label
    end
    return "Off (Live Game)"
end

local last_synced_locked: boolean? = nil
local all_menu_items: { any } = {}
local locked_menu_items: { any } = {}
local sync_native_ui: (() -> ())? = nil
local invalidate_phone_preview: (() -> ())? = nil

local function sync_menu_bridge()
    menu_page:set_toggle("enabled", cfg.enabled)
    menu_page:set_toggle("show_mission", cfg.show_mission)
    menu_page:set_toggle("show_chapter", cfg.show_chapter)
    menu_page:set_toggle("show_progress", cfg.show_progress)
    menu_page:set_toggle("show_location", cfg.show_location)
    menu_page:set_toggle("show_precise_location", cfg.show_precise_location)
    menu_page:set_toggle("show_character", cfg.show_character)
    menu_page:set_toggle("show_character_icon", cfg.show_character_icon)
    menu_page:set_toggle("solo_character_icon", cfg.solo_character_icon)
    menu_page:set_toggle("use_official_app_id", cfg.use_official_app_id)
    menu_page:set_toggle("show_runner_logo", cfg.show_runner_logo)
    menu_page:set_label("cycle_preset", "Settings Preset: " .. active_preset_label() .. " (Cycle)")
    menu_page:set_label("preset_locked_notice", "[Locked: " .. active_preset_label() .. " — Switch to Default to edit]")
    menu_page:set_label(
        "restore_factory",
        if reset_confirm_s > 0.0 then "CONFIRM: Click Again to Reset All Defaults" else "Restore Factory Defaults..."
    )
    menu_page:set_label("cycle_icon", "GTA VI Icon: " .. (ICON_LABELS[cfg.icon_option] or ("Option " .. tostring(cfg.icon_option))) .. " (Cycle)")
    menu_page:set_label("cycle_char_icon", "Character Portrait: " .. (CHARACTER_ICON_LABELS[cfg.character_icon_style] or "Default") .. " (Cycle)")
    menu_page:set_label("cycle_demo", "Demo / Test Mode: " .. demo_label())
    menu_page:set_toggle("show_activity", cfg.show_activity)
    menu_page:set_toggle("show_vehicle", cfg.show_vehicle)
    menu_page:set_toggle("show_menu_state", cfg.show_menu_state)
    menu_page:set_toggle("show_button_1", cfg.show_button_1)
    menu_page:set_toggle("show_button_2", cfg.show_button_2)
    menu_page:set_toggle("button_2_use_runner", cfg.button_2_use_runner)
    menu_page:set_toggle("show_wanted", cfg.show_wanted)
    menu_page:set_toggle("show_radio", cfg.show_radio)
    menu_page:set_toggle("radio_listening_mode", cfg.radio_listening_mode)
    menu_page:set_toggle("radio_station_icon", cfg.radio_station_icon)
    menu_page:set_toggle("show_song_cover_art", cfg.show_song_cover_art)
    menu_page:set_toggle("show_song_button", cfg.show_song_button)
    menu_page:set_label("cycle_song_service", "Song Button Service: " .. (SONG_SERVICE_LABELS[cfg.song_button_service] or "Spotify") .. " (Cycle)")
    menu_page:set_toggle("show_clock", cfg.show_clock)
    menu_page:set_toggle("use_12h_clock", cfg.use_12h_clock)
    menu_page:set_toggle("show_weather", cfg.show_weather)
    menu_page:set_toggle("show_money", cfg.show_money)
    menu_page:set_toggle("show_speed", cfg.show_speed)
    menu_page:set_toggle("show_elapsed", cfg.show_elapsed)
    menu_page:set_toggle("use_mph", cfg.use_mph)
    menu_page:set_toggle("check_updates", cfg.check_updates)
    menu_page:set_toggle("show_phone_app", cfg.show_phone_app)
    local is_locked = active_preset ~= "default"
    local force_sync = false
    if #all_menu_items > 0 and last_synced_locked ~= is_locked then
        last_synced_locked = is_locked
        ;(menu_page :: any)._items = if is_locked then locked_menu_items else all_menu_items
        force_sync = true
    end
    bridge:sync(force_sync)
    if sync_native_ui ~= nil then
        sync_native_ui()
    end
end

local function make_toggle(id: string, label: string, desc: string, field: string)
    menu_page:add_toggle(id, label, desc, (cfg :: any)[field] == true, function(on: boolean)
        if field == "enabled" or field == "use_official_app_id" or field == "check_updates" or field == "show_phone_app" or field == "solo_character_icon" then
            (cfg :: any)[field] = on
            pending_save_cfg = true
        elseif active_preset == "default" then
            (cfg :: any)[field] = on
            on_manual_cfg_change()
        end
        sync_menu_bridge()
    end)
end

local function make_section(id: string, title: string, desc: string)
    menu_page:add_action(id, "--- " .. title .. " ---", desc, function() end)
end

make_toggle("enabled", "Enable Discord RPC", "Master switch for Discord / Equibop Rich Presence.", "enabled")
make_toggle("use_official_app_id", "Official Discord GTA VI Entry", "Use Discord's official Grand Theft Auto VI game entry (for Recent Activity & Library; hides custom icons/portraits, keeps all live text & Song Cover Art).", "use_official_app_id")
make_toggle("check_updates", "Auto-Check for Updates", "Quietly check GitHub Releases for new mod updates every 12 hours.", "check_updates")
make_toggle("show_phone_app", "In-Game Phone App", "Show the Discord RPC app on Jason & Lucia's smartphone (on by default; disable to free a phone grid slot).", "show_phone_app")
menu_page:add_action(
    "cycle_preset",
    "Settings Preset: " .. active_preset_label() .. " (Cycle)",
    "Switch between Default (editable), Minimal, Max, and Streamer presets without overwriting your Default settings.",
    function()
        local cur_idx = 0
        for i = 1, #PRESET_ORDER do
            if PRESET_ORDER[i].id == active_preset then
                cur_idx = i
                break
            end
        end
        local next_entry = PRESET_ORDER[(cur_idx % #PRESET_ORDER) + 1]
        apply_settings_preset(next_entry.id)
        sync_menu_bridge()
    end
)

make_section("sec_core", "CORE DISPLAY", "Mission, location, character, vehicle, and activity settings.")
make_toggle("show_mission", "Show Mission / Free Roam", "Show live active mission title (via VISE Story Flow) and latest story mission.", "show_mission")
make_toggle("show_chapter", "Show Story Chapter", "Show current GTA VI story chapter (Chapter 1-5) live from VISE Story Flow (spoiler-free).", "show_chapter")
make_toggle("show_progress", "Show Story Progress %", "Show story completion percentage from save header.", "show_progress")
make_toggle("show_location", "Show World Location", "Show current Leonida region (Vice City, Vice Keys, etc.).", "show_location")
make_toggle("show_precise_location", "Precise Location (Houses & Shops)", "Show exact safehouses, shops, and landmarks when nearby (e.g. Jason's House).", "show_precise_location")
make_toggle("show_character", "Show Character Text", "Show whether you are playing as Jason or Lucia in text.", "show_character")
make_toggle("show_character_icon", "Character Small Icon (Jason/Lucia)", "Show Jason or Lucia in the Discord RPC small image badge.", "show_character_icon")
make_toggle("show_activity", "Show Activity", "Show On Foot / Driving / Flying / Minigames state.", "show_activity")
make_toggle("show_vehicle", "Show Vehicle Name", "Show the exact vehicle you are driving, riding, flying, or boating (e.g. Driving a Banshee).", "show_vehicle")
make_toggle("show_menu_state", "Show Paused / Loading State", "Show when you are paused, in the main menu, or on a loading screen.", "show_menu_state")

make_section("sec_buttons", "ICONS & BUTTONS", "Large icon style, runner branding, and clickable profile buttons.")
menu_page:add_action(
    "cycle_icon",
    "GTA VI Icon: " .. (ICON_LABELS[cfg.icon_option] or ("Option " .. tostring(cfg.icon_option))) .. " (Cycle)",
    "Cycle GTA VI Large Icon styles: Full Logo, VI Logo, Cover Art, Mono VI, Postcard, Custom.",
    function()
        if active_preset ~= "default" then
            return
        end
        cfg.icon_option = (cfg.icon_option % #ICON_LABELS) + 1
        on_manual_cfg_change()
        sync_menu_bridge()
    end
)
menu_page:add_action(
    "cycle_char_icon",
    "Character Portrait: " .. (CHARACTER_ICON_LABELS[cfg.character_icon_style] or "Default") .. " (Cycle)",
    "Cycle Jason, Lucia & Together portrait style: Default, Alternate, Cutesie, Mog, Aesthetic, Custom.",
    function()
        cfg.character_icon_style = (cfg.character_icon_style % #CHARACTER_ICON_LABELS) + 1
        pending_save_cfg = true
        sync_menu_bridge()
    end
)
menu_page:add_action(
    "open_custom_studio",
    "Custom Images Studio (Browser)",
    "Open the local drag-and-drop Custom Image Studio in your browser to upload or paste custom Discord RPC art.",
    function()
        pending_custom_img_action = "open_studio"
    end
)
make_toggle("solo_character_icon", "Solo Portrait Only", "Always show your active character's portrait instead of the Jason & Lucia Together badge.", "solo_character_icon")
make_toggle("show_runner_logo", "Use Runner Logo as Big Icon (If Available)", "Show the detected runner's logo (LarpCity, VODKA, Project ReVIve, PengVIn) as the main Discord image when available; otherwise uses your GTA VI icon.", "show_runner_logo")
make_toggle("show_button_1", "Show Button 1 (Mod Link)", "Show the first clickable profile button on your Discord card.", "show_button_1")
make_toggle("show_button_2", "Show Button 2 (Runner / VISE)", "Show the second clickable profile button on your Discord card.", "show_button_2")
make_toggle("button_2_use_runner", "Button 2: Link to Runner", "Automatically link Button 2 to the detected runner (falls back to VISE when off or unknown).", "button_2_use_runner")

make_section("sec_extras", "RADIO & EXTRAS", "Wanted stars, radio listening mode, timer, clock, weather, and speed.")
make_toggle("show_wanted", "Show Wanted Stars", "Show active wanted level stars when pursued by police.", "show_wanted")
make_toggle("show_radio", "Show Radio Station", "Show the currently playing Leonida radio station when tuned in.", "show_radio")
make_toggle("radio_listening_mode", "Listening To Radio Song", "Switch Discord status to 'Listening to <Song>' with a progress bar when music plays on the radio.", "radio_listening_mode")
make_toggle("radio_station_icon", "Radio Station as Big Icon", "Show the active radio station logo as the big Discord image while listening (falls back to your GTA VI icon if not uploaded).", "radio_station_icon")
make_toggle("show_song_cover_art", "Song Cover Art as Big Icon", "Look up and display the playing radio song's album cover art on Discord (default off; falls back to radio station logo).", "show_song_cover_art")
make_toggle("show_song_button", "Show Song Link Button (Radio)", "Show a clickable search button on Discord while a radio song is playing (separate from Button 2; default off).", "show_song_button")
menu_page:add_action(
    "cycle_song_service",
    "Song Button Service: " .. (SONG_SERVICE_LABELS[cfg.song_button_service] or "Spotify") .. " (Cycle)",
    "Choose which music platform the Song Link Button opens: Spotify, YouTube Music, Apple Music, YouTube, or SoundCloud.",
    function()
        if active_preset ~= "default" then
            return
        end
        cfg.song_button_service = (cfg.song_button_service % #SONG_SERVICE_LABELS) + 1
        on_manual_cfg_change()
        sync_menu_bridge()
    end
)
make_toggle("show_elapsed", "Show Elapsed Timer", "Show live session elapsed time on Discord.", "show_elapsed")
make_toggle("show_clock", "Show In-Game Clock", "Show current Leonida in-game time.", "show_clock")
make_toggle("use_12h_clock", "Clock Format: 12h (off = 24h)", "Switch displayed in-game clock between 12-hour (6:45 PM) and 24-hour (18:45).", "use_12h_clock")
make_toggle("show_weather", "Show Leonida Weather", "Show current in-game weather (e.g. Clear, Rain, Thunderstorm).", "show_weather")
make_toggle("show_money", "Show Cash / Money", "Show your current cash balance (wallet + bank) on Discord (default off).", "show_money")
make_toggle("show_speed", "Show Vehicle Speed", "Show live speed while in a vehicle.", "show_speed")
make_toggle("use_mph", "Speed Units: MPH (off = KM/H)", "Switch displayed vehicle speed between MPH and KM/H.", "use_mph")

make_section("sec_demo", "DEMO & RESET", "Screenshot presets and factory reset.")
menu_page:add_action(
    "cycle_demo",
    "Demo / Test Mode: " .. demo_label(),
    "Push sample RPC presets to Discord/Equibop for testing & screenshots (cycles back to Live Game).",
    function()
        demo_preset_index = (demo_preset_index + 1) % (#DEMO_PRESETS + 1)
        if demo_preset_index > 0 then
            demo_icon_override = DEMO_PRESETS[demo_preset_index].icon_option or cfg.icon_option
            demo_radio_icon_override = DEMO_PRESETS[demo_preset_index].radio_station_icon == true
        else
            demo_icon_override = nil
            demo_radio_icon_override = nil
        end
        pending_save_cfg = true
        sync_menu_bridge()
    end
)
menu_page:add_action(
    "check_updates_now",
    "Check for Updates Now",
    "Ask the companion bridge to check GitHub Releases & data hotfixes right now (shows result on desktop).",
    function()
        pending_manual_update_check = true
    end
)
menu_page:add_action(
    "test_update_popup",
    "Test Update Notification Popup",
    "Show a sample native GTA VI update notification card with the mod icon right now.",
    function()
        pending_test_update_popup = true
    end
)
menu_page:add_action(
    "restore_factory",
    "Restore Factory Defaults...",
    "Requires clicking twice within 5 seconds to reset all Default settings back to factory defaults.",
    function()
        if active_preset ~= "default" then
            return
        end
        if reset_confirm_s > 0.0 then
            restore_factory_defaults()
        else
            reset_confirm_s = 5.0
        end
        sync_menu_bridge()
    end
)
menu_page:add_action(
    "preset_locked_notice",
    "[Locked: " .. active_preset_label() .. " — Switch to Default to edit]",
    "Individual display settings are hidden while using Minimal, Max, or Streamer. Cycle Settings Preset back to Default to customize.",
    function() end
)

-- Build full (Default) vs locked (Minimal/Max/Streamer) item lists for vise-menu
do
    local by_id = (menu_page :: any)._items_by_id
    for _, item in ipairs((menu_page :: any)._items) do
        if item.id ~= "preset_locked_notice" then
            table.insert(all_menu_items, item)
        end
    end
    local locked_ids = { "enabled", "use_official_app_id", "check_updates", "show_phone_app", "cycle_preset", "cycle_char_icon", "solo_character_icon", "preset_locked_notice", "sec_demo", "cycle_demo", "check_updates_now", "test_update_popup" }
    for _, id in ipairs(locked_ids) do
        if by_id[id] ~= nil then
            table.insert(locked_menu_items, by_id[id])
        end
    end
    local is_locked = active_preset ~= "default"
    last_synced_locked = is_locked
    ;(menu_page :: any)._items = if is_locked then locked_menu_items else all_menu_items
end

-- Only persist defaults on first-ever run (single atomic write)
if saved_cfg_tbl == nil and vise.storage.get("cfg_enabled") == nil then
    persist_config()
end
bridge:sync(true)

-- ---------------------------------------------------------------------------
-- 5. Safe native sampling (ONLY inside vise.on_tick)
-- ---------------------------------------------------------------------------

local function sample_state()
    if not cfg.enabled then
        return
    end
    if not vise.native.available() then
        live.online = false
        return
    end

    -- Loading / initial main-menu / pause checks (binary-verified 1.0.2.1 signatures)
    local ok_init, init_load = pcall(vise.native.call, "DLC::GET_IS_INITIAL_LOADING_SCREEN_ACTIVE", "->b")
    live.initial_loading = ok_init and init_load == true
    local ok_ld, is_load = pcall(vise.native.call, "DLC::GET_IS_LOADING_SCREEN_ACTIVE", "->b")
    live.loading = ok_ld and is_load == true
    if live.initial_loading or live.loading then
        cached_ped = nil
        shootout_timer_s = 0.0
        basketball_timer_s = 0.0
        workout_timer_s = 0.0
        interaction_timer_s = 0.0
        last_interaction_label = ""
        call_state_stale = false
        reset_story_flow_tracking(true)
        if live.initial_loading then
            live.online = false
            live.activity = "Main Menu / Loading"
        else
            live.activity = "Loading Screen"
        end
        live.interior_id = 0
        live.in_vehicle = false
        live.is_passenger = false
        live.in_cutscene = false
        live.vehicle_model = ""
        live.vehicle_addon_name = ""
        live.vehicle_addon_maker = ""
        live.vehicle_addon_category = ""
        live.phone_ringing = false
        live.phone_app = ""
        live.in_shootout = false
        live.in_melee = false
        live.in_race = false
        live.in_mod_shop = false
        live.minigame = ""
        live.radio_station = ""
        live.radio_track_hash = 0
        live.radio_song_text_hash = 0
        return
    end
    local ok_p, is_paused = pcall(vise.native.call, "MISC::_GET_PAUSE_STATE_FLAGS", "->b")
    live.paused = ok_p and is_paused == true

    local ped = ViseHelpers.player_ped()
    if not ped then
        cached_ped = nil
        shootout_timer_s = 0.0
        basketball_timer_s = 0.0
        workout_timer_s = 0.0
        interaction_timer_s = 0.0
        last_interaction_label = ""
        call_state_stale = false
        reset_story_flow_tracking(true)
        live.online = false
        live.interior_id = 0
        live.in_vehicle = false
        live.is_passenger = false
        live.in_cutscene = false
        live.vehicle_model = ""
        live.vehicle_addon_name = ""
        live.vehicle_addon_maker = ""
        live.vehicle_addon_category = ""
        live.phone_ringing = false
        live.phone_app = ""
        live.in_shootout = false
        live.in_melee = false
        live.in_race = false
        live.in_mod_shop = false
        live.minigame = ""
        live.activity = "Main Menu / Loading"
        return
    end
    cached_ped = ped

    live.online = true

    -- Protagonist (Jason / Lucia)
    local ok_ch, char_hash = pcall(vise.native.call, "PLAYER::_GET_PLAYER_CHARACTER_HASH", "i32->u32", 0)
    if ok_ch and type(char_hash) == "number" then
        live.protagonist = resolve_protagonist(char_hash)
    end

    -- Coordinates, interior ID & Leonida region
    local ok_pos, x, y, z = ViseHelpers.entity_coords(ped, true)
    if ok_pos then
        live.x, live.y, live.z = x, y, z
        live.region, live.landmark = resolve_region(x, y, z)
    end
    local ok_int, int_id = pcall(vise.native.call, "INTERIOR::GET_INTERIOR_FROM_ENTITY", "h->i32", ped)
    live.interior_id = if ok_int and type(int_id) == "number" and int_id > 0 then int_id else 0

    -- Vehicle, seat, water & air activity detection (binary-verified 1.0.2.1 natives)
    local ok_cut, in_cut = pcall(vise.native.call, "ANIMSCENE::_IS_CUTSCENE_PLAYING", "->b")
    live.in_cutscene = ok_cut and in_cut == true

    local veh = ViseHelpers.current_vehicle(ped)
    if veh ~= nil then
        live.in_vehicle = true
        live.is_passenger = false
        if cfg.show_vehicle then
            local ok_vm, vmodel = pcall(vise.native.call, "ENTITY::GET_ENTITY_MODEL", "h->u64", veh)
            live.vehicle_model = if ok_vm and type(vmodel) == "string" then string.upper(vmodel) else ""
            local aname, amaker, acat = lookup_addon_vehicle(live.vehicle_model)
            live.vehicle_addon_name = aname
            live.vehicle_addon_maker = amaker
            live.vehicle_addon_category = acat
        else
            live.vehicle_model = ""
            live.vehicle_addon_name = ""
            live.vehicle_addon_maker = ""
            live.vehicle_addon_category = ""
        end
        local ok_sp, spd = pcall(vise.native.call, "ENTITY::GET_ENTITY_SPEED", "h->f32", veh)
        local mps = if ok_sp and type(spd) == "number" then math.max(0.0, spd) else 0.0
        live.speed_mph = math.floor(VehicleHelpers.mps_to_mph(mps) + 0.5)
        live.speed_kph = math.floor(VehicleHelpers.mps_to_kmh(mps) + 0.5)

        local ok_dr, driver_ped = pcall(vise.native.call, "VEHICLE::GET_PED_IN_VEHICLE_SEAT", "h,i32->h", veh, -1)
        if ok_dr and driver_ped ~= nil and driver_ped ~= ped and ViseHelpers.entity_exists(driver_ped) then
            live.is_passenger = true
            live.activity = "Riding as Passenger"
        else
            local ok_vc, vclass = pcall(vise.native.call, "VEHICLE::GET_VEHICLE_CLASS", "h->i32", veh)
            local vc = if ok_vc and type(vclass) == "number" then vclass else -1
            local ok_bt, in_boat = pcall(vise.native.call, "PED::IS_PED_IN_ANY_BOAT", "h->b", ped)
            local ok_bk, on_bike = pcall(vise.native.call, "PED::IS_PED_ON_ANY_BIKE", "h->b", ped)
            if vc == 15 or vc == 16 then
                live.activity = "Flying"
            elseif vc == 14 or (ok_bt and in_boat == true) then
                live.activity = "Boating"
            elseif vc == 13 then
                live.activity = "Cycling"
            elseif vc == 8 or (ok_bk and on_bike == true) then
                live.activity = "Riding"
            elseif live.z > 95.0 and live.speed_mph >= 25 then
                live.activity = "Flying"
            else
                live.activity = "Driving"
            end
        end
    else
        live.in_vehicle = false
        live.is_passenger = false
        live.vehicle_model = ""
        live.vehicle_addon_name = ""
        live.vehicle_addon_maker = ""
        live.vehicle_addon_category = ""
        live.speed_mph = 0
        live.speed_kph = 0
        local ok_uw, is_uw = pcall(vise.native.call, "PED::IS_PED_SWIMMING_UNDER_WATER", "h->b", ped)
        if ok_uw and is_uw == true then
            live.activity = "Diving"
        else
            local ok_sw, is_sw = pcall(vise.native.call, "PED::IS_PED_SWIMMING", "h->b", ped)
            if ok_sw and is_sw == true then
                live.activity = "Swimming"
            else
                local ok_ff, is_ff = pcall(vise.native.call, "PED::IS_PED_IN_PARACHUTE_FREE_FALL", "h->b", ped)
                if ok_ff and is_ff == true then
                    live.activity = "Skydiving"
                else
                    local ok_ps, pstate = pcall(vise.native.call, "PED::GET_PED_PARACHUTE_STATE", "h->i32", ped)
                    if ok_ps and type(pstate) == "number" and pstate == 2 then
                        live.activity = "Parachuting"
                    else
                        live.activity = "On Foot"
                    end
                end
            end
        end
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

    -- Wanted stars (only query when enabled)
    if cfg.show_wanted then
        local ok_w, wlvl = ViseHelpers.get_wanted_level(ped)
        if ok_w and type(wlvl) == "number" then
            live.wanted_level = math.max(0, math.floor(wlvl))
        else
            live.wanted_level = 0
        end
    else
        live.wanted_level = 0
    end

    -- In-game clock (only query when enabled)
    if cfg.show_clock then
        local ok_clk, ch, cm = ViseHelpers.get_clock()
        if ok_clk then
            live.clock_h = ch
            live.clock_m = cm
        end
    end

    -- Optional Cash / Money balance (wallet + BuckMe bank in whole dollars; only queried when enabled)
    if cfg.show_money and not live.paused and not live.loading and not live.initial_loading then
        local wallet: number? = nil
        local bank: number? = nil
        local inv_id = ViseHelpers.get_inventory_id_from_ped(ped)
        if inv_id ~= nil then
            local ok_w, w_val = ViseHelpers.get_currency_balance(inv_id, ViseHelpers.CURRENCY_HASHES.PATHSET_PLAYER_CURRENCY)
            if ok_w and type(w_val) == "number" and w_val >= 0 then
                wallet = math.floor(w_val)
            end
        end
        if wallet == nil then
            local ok_aw, aw_val = pcall(vise.native.call, "VISE::_ADD_CASH", "u32,i64->i64", ViseHelpers.CURRENCY_HASHES.PATHSET_PLAYER_CURRENCY, 0)
            if ok_aw and type(aw_val) == "number" and aw_val >= 0 then
                wallet = math.floor(aw_val)
            end
        end
        local ok_bb, bb_val = pcall(vise.native.call, "VISE::_GET_BANK_BALANCE", "u32->i64", 0)
        if ok_bb and type(bb_val) == "number" and bb_val >= 0 then
            bank = math.floor(bb_val)
        elseif inv_id ~= nil then
            local ok_b, b_val = ViseHelpers.get_currency_balance(inv_id, ViseHelpers.CURRENCY_HASHES.PATHSET_PLAYER_CURRENCY_BANK)
            if ok_b and type(b_val) == "number" and b_val >= 0 then
                bank = math.floor(b_val)
            end
        end
        if wallet ~= nil or bank ~= nil then
            live.money = (wallet or 0) + (bank or 0)
        end
    elseif not cfg.show_money then
        live.money = -1
    end

    -- Live weather hash (only query when enabled; off by default)
    if cfg.show_weather then
        local ok_wh, w_hash = pcall(vise.native.call, "MISC::GET_PREV_WEATHER_TYPE_HASH_NAME", "->u32")
        live.weather_hash = if ok_wh and type(w_hash) == "number" then w_hash else 0
    else
        live.weather_hash = 0
    end

    -- Live mission status: prefer VISE 0.6.0+ verified story-flow check (`vise.story.is_mission_active()`),
    -- falling back cleanly to `vise.gameui.mission_flag()` on older VISE builds or before Story Flow binds.
    local mission_resolved = false
    local story_api = (vise :: any).story
    if type(story_api) == "table" and type(story_api.is_mission_active) == "function" then
        local ok_sm, sm_active = pcall(story_api.is_mission_active)
        if ok_sm and type(sm_active) == "boolean" then
            live.in_mission = sm_active
            mission_resolved = true
        end
    end
    if not mission_resolved and vise.gameui and vise.gameui.mission_flag then
        local ok_m, mflag = pcall(vise.gameui.mission_flag)
        if ok_m and type(mflag) == "boolean" then
            live.in_mission = mflag
        end
    end

    -- Save write counter (lets companion bridge re-read ASAV completion % immediately on autosave)
    if cfg.show_progress or cfg.show_mission then
        local ok_sw, sw_cnt = pcall(vise.native.call, "VISE::_STORY_SAVE_WRITE_COUNT", "->u64")
        if ok_sw and sw_cnt ~= nil then
            live.save_write_count = tostring(sw_cnt)
        end
    end

    -- Live active mission name & story chapter via VISE Story Flow (zero mission titles hardcoded)
    if (cfg.show_mission or cfg.show_chapter) and not live.paused and not live.loading and not live.initial_loading then
        ensure_story_catalog(story_api)
        local flow_cnt = 0
        if type(story_api) == "table" and type(story_api.flow_active_count) == "function" then
            local ok_fc, fc = pcall(story_api.flow_active_count)
            if ok_fc and type(fc) == "number" and fc > 0 then
                flow_cnt = math.floor(fc)
            end
        else
            local ok_fc, fc = pcall(vise.native.call, "VISE::_FLOW_ACTIVE_COUNT", "->u32")
            if ok_fc and type(fc) == "number" and fc > 0 then
                flow_cnt = math.floor(fc)
            end
        end

        if flow_cnt == 0 then
            if (uptime_s - last_flow_refresh_s) >= 10.0 then
                last_flow_refresh_s = uptime_s
                if type(story_api) == "table" and type(story_api.flow_refresh) == "function" then
                    pcall(story_api.flow_refresh)
                else
                    pcall(vise.native.call, "VISE::_FLOW_REFRESH", "->b")
                end
            end
        elseif live.in_mission ~= last_flow_in_mission and (uptime_s - last_flow_refresh_s) >= 2.0 then
            last_flow_refresh_s = uptime_s
            if type(story_api) == "table" and type(story_api.flow_refresh) == "function" then
                pcall(story_api.flow_refresh)
            else
                pcall(vise.native.call, "VISE::_FLOW_REFRESH", "->b")
            end
        end

        if flow_cnt > 0 then
            local need_chapter = cfg.show_chapter and live.story_chapter == 0
            local need_mission_title = cfg.show_mission and live.in_mission and live.active_mission == ""
            local need_flow_scan = (
                flow_cnt ~= last_flow_cnt
                or live.in_mission ~= last_flow_in_mission
                or not has_freeroam_baseline
                or need_chapter
                or need_mission_title
                or (uptime_s - last_flow_scan_s) >= 30.0
            )
            if not need_flow_scan then
                if not cfg.show_chapter then
                    live.story_chapter = 0
                end
                if not cfg.show_mission then
                    live.active_mission = ""
                    live.last_mission = ""
                end
            else
                last_flow_cnt = flow_cnt
                last_flow_in_mission = live.in_mission
                last_flow_scan_s = uptime_s
                local current_nodes: { [number]: boolean } = {}
                local best_story_chapter = 0
                local best_any_chapter = 0
                local best_new_title = ""
                local best_new_prio = -1
                local best_new_order = -1
                local best_any_title = ""
                local best_any_prio = -1
                local best_any_order = -1

                local flow_node_fn: any = nil
                if type(story_api) == "table" and type(story_api.flow_active_node) == "function" then
                    flow_node_fn = story_api.flow_active_node
                end
                local native_call = vise.native.call
                local catalog = story_catalog_by_node
                local prio_table = STORY_CATEGORY_PRIORITY
                local check_mission = cfg.show_mission
                local check_baseline = has_freeroam_baseline
                local baseline_nodes = freeroam_flow_nodes
                -- Late-game saves can have 900+ active flow nodes (oldest Ch.1-2 entries first),
                -- so scan up to 2048 nodes with a single hoisted pcall to stay well under VISE's tick budget.
                local lim = math.min(flow_cnt, 2048)
                pcall(function()
                    for idx = 0, lim - 1 do
                        local node_hash = if flow_node_fn ~= nil
                            then flow_node_fn(idx)
                            else native_call("VISE::_FLOW_ACTIVE_NODE", "u32->u32", idx)
                        if type(node_hash) == "number" and node_hash ~= 0 then
                            current_nodes[node_hash] = true
                            local info = catalog[node_hash]
                            if info ~= nil then
                                local ch = info.chapter
                                if ch >= 1 and ch <= 5 then
                                    if info.category == "Story" and ch > best_story_chapter then
                                        best_story_chapter = ch
                                    end
                                    if ch > best_any_chapter then
                                        best_any_chapter = ch
                                    end
                                end
                                if check_mission and info.title ~= "" then
                                    local prio = prio_table[info.category] or 0
                                    if prio > best_any_prio or (prio == best_any_prio and info.order > best_any_order) then
                                        best_any_prio = prio
                                        best_any_order = info.order
                                        best_any_title = info.title
                                    end
                                    if check_baseline and not baseline_nodes[node_hash] then
                                        if prio > best_new_prio or (prio == best_new_prio and info.order > best_new_order) then
                                            best_new_prio = prio
                                            best_new_order = info.order
                                            best_new_title = info.title
                                        end
                                    end
                                end
                            end
                        end
                    end
                end)

                if cfg.show_chapter then
                    local resolved_ch = if best_story_chapter > 0 then best_story_chapter else best_any_chapter
                    if resolved_ch > 0 then
                        live.story_chapter = resolved_ch
                    end
                else
                    live.story_chapter = 0
                end

                if cfg.show_mission then
                    if live.in_mission then
                        local picked = if best_new_title ~= "" then best_new_title else best_any_title
                        if picked ~= "" then
                            live.active_mission = picked
                            prev_active_mission = picked
                        elseif prev_active_mission ~= "" then
                            live.active_mission = prev_active_mission
                        end
                        was_in_mission = true
                    else
                        if was_in_mission then
                            if prev_active_mission ~= "" then
                                live.last_mission = prev_active_mission
                            end
                            prev_active_mission = ""
                            was_in_mission = false
                        end
                        live.active_mission = ""
                        freeroam_flow_nodes = current_nodes
                        has_freeroam_baseline = true
                    end
                else
                    live.active_mission = ""
                    live.last_mission = ""
                    prev_active_mission = ""
                    was_in_mission = false
                end
            end
        else
            last_flow_cnt = 0
            last_flow_in_mission = live.in_mission
            if not cfg.show_chapter then
                live.story_chapter = 0
            end
            if not cfg.show_mission then
                live.active_mission = ""
                live.last_mission = ""
                prev_active_mission = ""
                was_in_mission = false
            elseif not live.in_mission then
                if was_in_mission then
                    if prev_active_mission ~= "" then
                        live.last_mission = prev_active_mission
                    end
                    prev_active_mission = ""
                    was_in_mission = false
                end
                live.active_mission = ""
            end
        end
    elseif not cfg.show_mission and not cfg.show_chapter then
        live.active_mission = ""
        live.last_mission = ""
        live.story_chapter = 0
        prev_active_mission = ""
        was_in_mission = false
    end

    -- In-game phone open, active phone call, and character switching
    -- Guard against VISE's UiCallScreen hook staying stale when a call is cancelled before connecting
    -- (Issue #2): cross-check the game's live ped mobile phone state/task, which resets to -1/false
    -- immediately when the phone is put away.
    live.phone_open = false
    live.on_call = false
    live.phone_ringing = false
    live.phone_app = ""
    local ped_phone_active = false
    local ped_phone_checked = false
    do
        local ok_ps, p_state = pcall(vise.native.call, "MOBILE::_GET_MOBILE_PHONE_STATE_FOR_PED", "h->i32", ped)
        if ok_ps and type(p_state) == "number" then
            ped_phone_checked = true
            if p_state >= 0 then
                ped_phone_active = true
            end
        end
        if not ped_phone_active then
            local ok_pa, p_act = pcall(vise.native.call, "MOBILE::_IS_PED_MOBILE_PHONE_ACTIVE", "h->b", ped)
            if ok_pa and type(p_act) == "boolean" then
                ped_phone_checked = true
                if p_act == true then
                    ped_phone_active = true
                end
            end
        end
        if not ped_phone_active then
            local ok_pt, p_task = pcall(vise.native.call, "PED::IS_PED_RUNNING_MOBILE_PHONE_TASK", "h,b->b", ped, false)
            if ok_pt and type(p_task) == "boolean" then
                ped_phone_checked = true
                if p_task == true then
                    ped_phone_active = true
                end
            end
        end
    end
    if vise.gameui and vise.gameui.phone then
        if type(vise.gameui.phone.is_open) == "function" then
            local ok_ph, ph_open = pcall(vise.gameui.phone.is_open)
            if ok_ph and ph_open == true then
                live.phone_open = true
            end
        end
        if type(vise.gameui.phone.call_state) == "function" then
            local ok_cs, cs = pcall(vise.gameui.phone.call_state)
            local cs_state = if ok_cs and type(cs) == "table" and type((cs :: any).state) == "string" then string.lower((cs :: any).state) else ""
            local cs_registered = ok_cs and type(cs) == "table" and (cs :: any).screen_registered ~= false
            local raw_on_call = cs_registered and (cs :: any).is_on_call == true
            if cs_registered and cs_state == "ringing" then
                call_state_stale = false
                live.phone_ringing = true
            elseif not raw_on_call then
                call_state_stale = false
            elseif ped_phone_checked and not ped_phone_active and not live.phone_open then
                -- Phone was closed while VISE's cached call_state stayed true (cancelled pre-connect call).
                call_state_stale = true
            elseif call_state_stale then
                -- If VISE's call_state stayed stuck true across a later real call, re-enable once the ped is actively conversing on the phone.
                if ped_phone_active then
                    local ok_cv, in_cv = pcall(vise.native.call, "AUDIO::_IS_PED_IN_ANY_CONVERSATION", "h,b->b", ped, false)
                    if ok_cv and in_cv == true then
                        call_state_stale = false
                        live.on_call = true
                    end
                end
            else
                live.on_call = true
            end
        end
        if live.phone_open and not live.on_call and not live.phone_ringing and type((vise.gameui.phone :: any).screen_state) == "function" then
            local ok_ss, ss = pcall((vise.gameui.phone :: any).screen_state)
            if ok_ss and type(ss) == "table" and (ss :: any).native_overlay_busy == true and type((ss :: any).overlay_label) == "string" then
                local lbl = sanitize_mod_text((ss :: any).overlay_label, 40)
                if lbl ~= "Discord RPC" then
                    live.phone_app = lbl
                end
            end
        end
    end
    -- Real character-switch detection: RAGE also sets IS_PLAYER_SWITCH_IN_PROGRESS during short camera/repair/garage
    -- transitions (e.g. Pay 'n' Spray car repair). Filter by switch type (1=long, 2=multi, 4=inter-char, 5=handoff,
    -- or 3=short only when Jason & Lucia are together) and ignore active animscene cutscenes.
    local sw_active = ViseHelpers.is_player_switch_in_progress()
    if sw_active then
        if live.in_cutscene then
            live.switching_char = false
        else
            local ok_st, sw_type = pcall(vise.native.call, "STREAMING::GET_PLAYER_SWITCH_TYPE", "->i32")
            if ok_st and type(sw_type) == "number" then
                if sw_type == 1 or sw_type == 2 or sw_type == 4 or sw_type == 5 then
                    live.switching_char = true
                elseif sw_type == 3 and live.together then
                    live.switching_char = true
                else
                    live.switching_char = false
                end
            else
                live.switching_char = true
            end
        end
    else
        live.switching_char = false
    end

    -- Wasted / Busted detection (binary-verified 1.0.2.1 natives)
    local ok_ed, ent_dead = pcall(vise.native.call, "ENTITY::IS_ENTITY_DEAD", "h->b", ped)
    local ok_pd, plr_dead = pcall(vise.native.call, "PLAYER::IS_PLAYER_DEAD", "i32->b", 0)
    live.wasted = (ok_ed and ent_dead == true) or (ok_pd and plr_dead == true)
    if live.wasted then
        live.busted = false
    else
        local ok_ar, is_arr = pcall(vise.native.call, "PLAYER::IS_PLAYER_BEING_ARRESTED", "i32,b->b", 0, true)
        live.busted = ok_ar and is_arr == true
    end

    -- Live race detection (read-only verified GTA VI 1.0.2.1 script-hash checks; zero thread-iterator mutation)
    -- 0x3B87E6A5 = vehicleracing (only active while in a vehicle to prevent start-marker false positives on foot)
    if live.paused or not cfg.show_activity or live.loading or live.initial_loading or live.wasted or live.busted or veh == nil then
        live.in_race = false
    else
        local ok_vr, vr_loaded = pcall(vise.native.call, "SCRIPT::HAS_SCRIPT_WITH_NAME_HASH_LOADED", "u32->b", 0x3B87E6A5)
        if ok_vr and vr_loaded == true then
            live.in_race = true
        else
            local ok_es, ent_scr = pcall(vise.native.call, "ENTITY::GET_ENTITY_SCRIPT", "h->u32", veh)
            live.in_race = ok_es and type(ent_scr) == "number" and ent_scr == 0x3B87E6A5
        end
    end

    -- Live mod shop detection (VISE v1.1.0+ `vise:vehicle_shop` host event; stays active while parked in shop bay)
    if live.in_mod_shop then
        if not cfg.show_activity or live.loading or live.initial_loading or live.wasted or live.busted or veh == nil then
            live.in_mod_shop = false
        else
            local dx = live.x - mod_shop_x
            local dy = live.y - mod_shop_y
            local dist_sq = dx * dx + dy * dy
            local age = uptime_s - mod_shop_last_ts
            if live.speed_mph > 12 or dist_sq > 484.0 or age > 300.0 or (age > 8.0 and live.speed_mph > 6) then
                live.in_mod_shop = false
            end
        end
    end

    -- Minigame, JoySystem, sports, workouts, grooming & shop interaction detection (read-only; never mutates global script iterators)
    -- Preserves grace timers across brief pauses so pausing/alt-tabbing never cancels a workout or basketball safe window.
    if live.paused then
        live.minigame = ""
    elseif cfg.show_activity and not live.loading and not live.initial_loading and not live.wasted and not live.busted then
        live.minigame = ""
        -- Detect playable JoySystem/arcade minigames via swapped player ped model
        if veh == nil then
            local ok_pm, ped_model = pcall(vise.native.call, "ENTITY::GET_ENTITY_MODEL", "h->u64", ped)
            if ok_pm and type(ped_model) == "string" then
                local pm_lbl = MINIGAME_PED_MODEL_BY_HASH[string.upper(ped_model)]
                if pm_lbl ~= nil then
                    live.minigame = pm_lbl
                end
            end
            -- Guard Tenebrae Lux enter/exit fade-out: the game swaps the ped back to Jason/Lucia for ~1-2s
            -- while still parked in the off-map Gulf arcade pocket (x < -8800, y in [-4500, -1500]).
            if live.minigame == "" and live.x < -8800.0 and live.y > -4500.0 and live.y < -1500.0 then
                live.minigame = "Playing Tenebrae Lux (JoySystem)"
            end
            -- Verified GTA VI 1.0.2.1 drone racing script (0x77F08DCA = dronerace)
            if live.minigame == "" then
                local ok_dr, dr_loaded = pcall(vise.native.call, "SCRIPT::HAS_SCRIPT_WITH_NAME_HASH_LOADED", "u32->b", 0x77F08DCA)
                if ok_dr and dr_loaded == true then
                    live.minigame = "Drone Racing"
                end
            end
        end
        if live.minigame == "" and veh == nil then
            local ok_wp, wp_hash = pcall(vise.native.call, "WEAPON::GET_SELECTED_PED_WEAPON", "h->u32", ped)
            if ok_wp and type(wp_hash) == "number" then
                local wp_lbl = SPORTS_WEAPON_BY_HASH[wp_hash]
                if wp_lbl ~= nil then
                    live.minigame = wp_lbl
                end
            end
        end
        local function check_prop_entity(ent: any)
            if live.minigame ~= "" or ent == nil or not ViseHelpers.entity_exists(ent) then
                return
            end
            local ok_m, m_hash = pcall(vise.native.call, "ENTITY::GET_ENTITY_MODEL", "h->u64", ent)
            if ok_m and type(m_hash) == "string" then
                local up = string.upper(m_hash)
                local sp_lbl = CARRIED_SPORT_MODEL_BY_HASH[up]
                if sp_lbl ~= nil then
                    live.minigame = sp_lbl
                elseif WORKOUT_PROP_MODEL_BY_HASH[up] then
                    live.minigame = "Working Out"
                end
            end
        end
        if live.minigame == "" and veh == nil then
            local ok_we, we_ent = pcall(vise.native.call, "WEAPON::GET_CURRENT_PED_WEAPON_ENTITY_INDEX", "h,i32->h", ped, 0)
            if ok_we then
                check_prop_entity(we_ent)
            end
        end
        if live.minigame == "" and veh == nil then
            local ok_ce, carried = pcall(vise.native.call, "PED::_GET_FIRST_ENTITY_PED_IS_CARRYING", "h->h", ped)
            if ok_ce then
                check_prop_entity(carried)
            end
        end
        if live.minigame == "" and veh == nil then
            local ok_lh, lh_ent = pcall(vise.native.call, "ENTITY::_GET_ENTITY_ATTACHED_TO_PED_LEFT_HAND", "h->h", ped)
            if ok_lh then
                check_prop_entity(lh_ent)
            end
        end
        if live.minigame == "" and veh == nil then
            local ok_rh, rh_ent = pcall(vise.native.call, "ENTITY::_GET_ENTITY_ATTACHED_TO_PED_RIGHT_HAND", "h->h", ped)
            if ok_rh then
                check_prop_entity(rh_ent)
            end
        end
        if live.minigame == "" and veh == nil then
            local ok_at, is_att = pcall(vise.native.call, "ENTITY::IS_ENTITY_ATTACHED", "h->b", ped)
            if ok_at and is_att == true then
                local ok_ae, att_ent = pcall(vise.native.call, "ENTITY::GET_ENTITY_ATTACHED_TO", "h->h", ped)
                if ok_ae then
                    check_prop_entity(att_ent)
                end
            end
        end
        if live.minigame == "" and veh == nil then
            local ok_sc, using_sc = pcall(vise.native.call, "PED::IS_PED_USING_ANY_SCENARIO", "h,b->b", ped, false)
            local in_sc = ok_sc and using_sc == true
            if not in_sc then
                local ok_as, act_sc = pcall(vise.native.call, "TASK::IS_PED_ACTIVE_IN_SCENARIO", "h,b->b", ped, false)
                in_sc = ok_as and act_sc == true
            end
            if not in_sc then
                local ok_ts, has_sc = pcall(vise.native.call, "TASK::PED_HAS_USE_SCENARIO_TASK", "h->b", ped)
                in_sc = ok_ts and has_sc == true
            end
            if in_sc then
                local ok_st, sc_hash = pcall(vise.native.call, "TASK::_GET_SCENARIO_TYPE_OF_POINT_PED_IS_USING", "h->u32", ped)
                if ok_st and type(sc_hash) == "number" then
                    local sc_lbl = SCENARIO_ACTIVITY_BY_HASH[sc_hash]
                    if sc_lbl ~= nil then
                        live.minigame = sc_lbl
                    end
                end
            end
        end
        local ped_moving_fast = false
        if live.minigame == "" and veh == nil and live.activity == "On Foot" and not live.phone_open and not live.on_call then
            local ok_spd, ped_spd = pcall(vise.native.call, "ENTITY::GET_ENTITY_SPEED", "h->f32", ped)
            ped_moving_fast = ok_spd and type(ped_spd) == "number" and ped_spd > 1.8
            if not ped_moving_fast then
                -- Playable gym, home workout & punching bag animations (skipped while moving fast or on phone)
                if is_playing_anim_group(ped, GYM_WORKOUT_ANIMS) or is_playing_anim_group(ped, PUNCHING_BAG_ANIMS) then
                    live.minigame = "Working Out"
                end
            end
        end
        local matched_interaction: string? = nil
        if live.minigame == "" and veh == nil and live.activity == "On Foot" and not ped_moving_fast and not live.phone_open and not live.on_call and shootout_timer_s <= 0.0 and not live.in_melee then
            matched_interaction = find_playing_interaction(ped)
            if matched_interaction ~= nil then
                live.minigame = matched_interaction
            end
        end
        if live.minigame == "Playing Basketball" then
            basketball_timer_s = 15.0
            workout_timer_s = 0.0
            interaction_timer_s = 0.0
        elseif live.minigame == "Working Out" then
            workout_timer_s = 20.0
            basketball_timer_s = 0.0
            interaction_timer_s = 0.0
        elseif matched_interaction ~= nil then
            last_interaction_label = matched_interaction
            interaction_timer_s = 4.0
            last_interaction_x = live.x
            last_interaction_y = live.y
            basketball_timer_s = 0.0
            workout_timer_s = 0.0
        elseif live.minigame ~= "" or veh ~= nil or live.phone_open or live.on_call or shootout_timer_s > 0.0 then
            basketball_timer_s = 0.0
            workout_timer_s = 0.0
            interaction_timer_s = 0.0
            last_interaction_label = ""
        elseif basketball_timer_s > 0.0 then
            live.minigame = "Playing Basketball"
        elseif workout_timer_s > 0.0 then
            live.minigame = "Working Out"
        elseif interaction_timer_s > 0.0 and last_interaction_label ~= "" then
            local dx_i = live.x - last_interaction_x
            local dy_i = live.y - last_interaction_y
            if (dx_i * dx_i + dy_i * dy_i) <= 36.0 then
                live.minigame = last_interaction_label
            else
                interaction_timer_s = 0.0
                last_interaction_label = ""
            end
        end
    else
        live.minigame = ""
        basketball_timer_s = 0.0
        workout_timer_s = 0.0
        interaction_timer_s = 0.0
        last_interaction_label = ""
    end

    -- Combat / Shootout / Melee detection (lightweight 0.25s shooting timer + 2s melee check)
    if live.paused then
        live.in_shootout = false
        live.in_melee = false
    elseif live.loading or live.initial_loading or live.wasted or live.busted or live.minigame ~= "" then
        shootout_timer_s = 0.0
        live.in_shootout = false
        live.in_melee = false
    else
        live.in_shootout = shootout_timer_s > 0.0
        if cfg.show_activity and veh == nil and not live.in_shootout then
            local ok_mc, in_mc = pcall(vise.native.call, "PED::IS_PED_IN_MELEE_COMBAT", "h->b", ped)
            live.in_melee = ok_mc and in_mc == true
        else
            live.in_melee = false
        end
    end

    -- Radio station & currently playing track detection (query when radio display, listening mode, cover art, or song button is enabled)
    live.radio_station = ""
    live.radio_hash = 0
    live.radio_track_hash = 0
    live.radio_song_text_hash = 0
    live.radio_track_time = 0.0
    live.radio_track_duration = 0.0
    if not cfg.show_radio and not cfg.radio_listening_mode and not cfg.show_song_cover_art and not cfg.show_song_button then
        return
    end
    local active_station_hash = 0
    local radio_ent: any = veh
    if veh ~= nil then
        -- Check whether the vehicle's radio is actually ON (or personal headphones on a radio-less bike/boat).
        -- When the player switches the car radio OFF, GET_PLAYER_RADIO_STATION_INDEX / HASH can still retain
        -- the last tuned station, so gate on _GET_ENTITY_RADIO_IS_ON / _GET_LOCAL_PLAYER_RADIO_IS_ON first.
        local ok_vr, has_veh_radio = pcall(vise.native.call, "AUDIO::DOES_PLAYER_VEH_HAVE_RADIO", "->b")
        local ok_eon, ent_radio_on = pcall(vise.native.call, "AUDIO::_GET_ENTITY_RADIO_IS_ON", "h,b->b", veh, false)
        local ok_lon, loc_radio_on = pcall(vise.native.call, "AUDIO::_GET_LOCAL_PLAYER_RADIO_IS_ON", "->b")
        local veh_radio_active = false
        if ok_vr and has_veh_radio == false then
            veh_radio_active = ok_lon and loc_radio_on == true
        elseif ok_eon then
            veh_radio_active = ent_radio_on == true
        else
            veh_radio_active = not (ok_lon and loc_radio_on == false)
        end
        local ok_ri, r_idx = pcall(vise.native.call, "AUDIO::GET_PLAYER_RADIO_STATION_INDEX", "->i32")
        local radio_off = (not veh_radio_active) or (ok_ri and type(r_idx) == "number" and (r_idx == 255 or r_idx < 0))
        if not radio_off then
            local ok_er, er_hash = pcall(vise.native.call, "AUDIO::_GET_ENTITY_RADIO_STATION", "h->u32", veh)
            local ok_rh, p_hash = pcall(vise.native.call, "AUDIO::_GET_PLAYER_RADIO_STATION_HASH", "->u32")
            local r_hash = if ok_er and type(er_hash) == "number" and er_hash ~= 0 then er_hash elseif ok_rh and type(p_hash) == "number" then p_hash else 0
            local st_name = if r_hash ~= 0 then RADIO_STATION_BY_HASH[r_hash] else nil
            if st_name ~= nil then
                live.radio_station = st_name
                active_station_hash = r_hash
            elseif ok_ri and type(r_idx) == "number" then
                local by_idx = RADIO_STATION_BY_INDEX[r_idx]
                if by_idx ~= nil then
                    live.radio_station = by_idx
                    active_station_hash = r_hash
                end
            end
        end
    else
        -- On foot: activate for personal radio (headphones) OR a picked-up / carried portable radio turned on by the player,
        -- never ambient/world radios sitting nearby.
        local ok_ron, radio_on = pcall(vise.native.call, "AUDIO::_GET_LOCAL_PLAYER_RADIO_IS_ON", "->b")
        local ok_ri, r_idx = pcall(vise.native.call, "AUDIO::GET_PLAYER_RADIO_STATION_INDEX", "->i32")
        local valid_personal_idx = ok_ri and type(r_idx) == "number" and r_idx >= 0 and r_idx <= 24
        if ok_ron and radio_on == true and valid_personal_idx then
            local ok_rh, r_hash = pcall(vise.native.call, "AUDIO::_GET_PLAYER_RADIO_STATION_HASH", "->u32")
            local st_name = if ok_rh and type(r_hash) == "number" then RADIO_STATION_BY_HASH[r_hash] else nil
            if st_name ~= nil and type(r_hash) == "number" then
                live.radio_station = st_name
                active_station_hash = r_hash
            elseif type(r_idx) == "number" then
                local by_idx = RADIO_STATION_BY_INDEX[r_idx]
                if by_idx ~= nil then
                    live.radio_station = by_idx
                    if ok_rh and type(r_hash) == "number" then
                        active_station_hash = r_hash
                    end
                end
            end
        end
        if live.radio_station == "" then
            local function check_held_radio(ent: any)
                if live.radio_station ~= "" or ent == nil or not ViseHelpers.entity_exists(ent) then
                    return
                end
                local ok_on, is_on = pcall(vise.native.call, "AUDIO::_GET_ENTITY_RADIO_IS_ON", "h,b->b", ent, false)
                if not ok_on or is_on ~= true then
                    return
                end
                local ok_st, st_hash = pcall(vise.native.call, "AUDIO::_GET_ENTITY_RADIO_STATION", "h->u32", ent)
                local r_hash = if ok_st and type(st_hash) == "number" then st_hash else 0
                if r_hash == 0 or RADIO_STATION_BY_HASH[r_hash] == nil then
                    local ok_tu, tu_hash = pcall(vise.native.call, "AUDIO::_GET_ENTITY_TUNED_RADIO_STATION", "h->u32", ent)
                    if ok_tu and type(tu_hash) == "number" and tu_hash ~= 0 then
                        r_hash = tu_hash
                    end
                end
                local st_name = if r_hash ~= 0 then RADIO_STATION_BY_HASH[r_hash] else nil
                if st_name ~= nil then
                    live.radio_station = st_name
                    active_station_hash = r_hash
                    radio_ent = ent
                end
            end
            local ok_ce, carried = pcall(vise.native.call, "PED::_GET_FIRST_ENTITY_PED_IS_CARRYING", "h->h", ped)
            if ok_ce then
                check_held_radio(carried)
            end
            if live.radio_station == "" then
                local ok_lh, lh_ent = pcall(vise.native.call, "ENTITY::_GET_ENTITY_ATTACHED_TO_PED_LEFT_HAND", "h->h", ped)
                if ok_lh then
                    check_held_radio(lh_ent)
                end
            end
            if live.radio_station == "" then
                local ok_rh, rh_ent = pcall(vise.native.call, "ENTITY::_GET_ENTITY_ATTACHED_TO_PED_RIGHT_HAND", "h->h", ped)
                if ok_rh then
                    check_held_radio(rh_ent)
                end
            end
            if live.radio_station == "" then
                local ok_we, we_ent = pcall(vise.native.call, "WEAPON::GET_CURRENT_PED_WEAPON_ENTITY_INDEX", "h,i32->h", ped, 0)
                if ok_we then
                    check_held_radio(we_ent)
                end
            end
        end
    end

    if live.radio_station ~= "" then
        live.radio_hash = active_station_hash
        if active_station_hash ~= 0 then
            local sh_i32 = if active_station_hash >= 0x80000000 then (active_station_hash - 0x100000000) else active_station_hash
            local ok_tr, tr_hash = pcall(vise.native.call, "AUDIO::GET_CURRENT_TRACK_SOUND_NAME", "i32->u32", sh_i32)
            if ok_tr and type(tr_hash) == "number" and tr_hash ~= 0 then
                live.radio_track_hash = tr_hash
            end
            local ok_tt, tr_time = pcall(vise.native.call, "AUDIO::_GET_CURRENT_TRACK_TIME", "u32->f32", active_station_hash)
            if ok_tt and type(tr_time) == "number" and tr_time >= 0.0 and tr_time < 86400.0 then
                live.radio_track_time = tr_time
            end
            local ok_td, tr_dur = pcall(vise.native.call, "AUDIO::_GET_CURRENT_TRACK_DURATION", "u32->f32", active_station_hash)
            if ok_td and type(tr_dur) == "number" and tr_dur > 0.0 and tr_dur < 86400.0 then
                live.radio_track_duration = tr_dur
            end
        end
        if radio_ent ~= nil then
            local ok_st, st_hash = pcall(vise.native.call, "AUDIO::_FIND_ENTITY_RADIO_SONG_TEXT", "h->u32", radio_ent)
            if ok_st and type(st_hash) == "number" and st_hash ~= 0 then
                live.radio_song_text_hash = st_hash
            end
        end
    end
end

vise.on_tick(function(dt: number)
    local safe_dt = ViseHelpers.safe_dt(dt, 0.25)
    uptime_s += safe_dt
    poll_accum_s += safe_dt
    heartbeat_accum_s += safe_dt
    if live.online and not live.loading and not live.initial_loading and not live.paused then
        online_uptime_s += safe_dt
        if not update_toast_checked and online_uptime_s >= 6.0 then
            update_toast_checked = true
            if cfg.check_updates and pending_update_ver ~= "" and pending_update_ver ~= toasted_update_ver then
                if show_update_notice(pending_update_ver) then
                    toasted_update_ver = pending_update_ver
                    vise.storage.set("bridge_update_toasted", pending_update_ver)
                end
            end
        end
        if pending_manual_update_check then
            pending_manual_update_check = false
            live.update_check_req += 1
            write_live_snapshot()
            heartbeat_accum_s = 0.0
            if pending_update_ver ~= "" then
                show_update_notice(pending_update_ver)
            else
                show_card_notice("Checking for updates... Result on desktop.", 5.0)
            end
        end
        if pending_test_update_popup then
            pending_test_update_popup = false
            local demo_ver = if pending_update_ver ~= "" then pending_update_ver else "1.3.0"
            show_update_notice(demo_ver)
        end
        if pending_feedback_cat ~= "" then
            local cat = pending_feedback_cat
            pending_feedback_cat = ""
            live.feedback_req += 1
            live.feedback_cat = cat
            write_live_snapshot()
            heartbeat_accum_s = 0.0
            if cat == "copy_debug" then
                show_card_notice("Debug snapshot copied & saved locally!", 5.0)
            else
                show_card_notice("Sending report... Confirmation on desktop.", 5.0)
            end
        end
        if pending_custom_img_action ~= "" then
            local cact = pending_custom_img_action
            pending_custom_img_action = ""
            live.custom_img_req += 1
            live.custom_img_action = cact
            write_live_snapshot()
            heartbeat_accum_s = 0.0
            if cact == "open_studio" then
                show_card_notice("Custom Image Studio opened on desktop.", 5.0)
            elseif string.sub(cact, 1, 10) == "paste_url:" then
                show_card_notice("Applying URL from clipboard...", 5.0)
            elseif string.sub(cact, 1, 6) == "clear:" then
                show_card_notice("Custom image cleared.", 4.5)
            elseif string.sub(cact, 1, 12) == "upload_snap:" then
                show_card_notice("Uploading GTA VI photo to Discord RPC...", 5.5)
            end
        end
    end
    -- Freeze activity grace timers while paused so pausing/alt-tabbing never expires a safe window
    if not live.paused then
        if shootout_timer_s > 0.0 then
            shootout_timer_s = math.max(0.0, shootout_timer_s - safe_dt)
        end
        if basketball_timer_s > 0.0 then
            basketball_timer_s = math.max(0.0, basketball_timer_s - safe_dt)
        end
        if workout_timer_s > 0.0 then
            workout_timer_s = math.max(0.0, workout_timer_s - safe_dt)
        end
        if interaction_timer_s > 0.0 then
            interaction_timer_s = math.max(0.0, interaction_timer_s - safe_dt)
        end
    end
    if reset_confirm_s > 0.0 then
        reset_confirm_s = math.max(0.0, reset_confirm_s - safe_dt)
        if reset_confirm_s == 0.0 then
            sync_menu_bridge()
        end
    end

    -- Ultra-light 4 Hz check (only while active & unpaused) so brief bursts and punching-bag jabs aren't missed.
    -- Excludes sports equipment (e.g. shooting a basketball uses WEAPON_SPORTS_BASKETBALL!) and unarmed.
    shoot_check_accum_s += safe_dt
    if shoot_check_accum_s >= 0.25 then
        shoot_check_accum_s = 0.0
        if cfg.enabled and cfg.show_activity and live.online and not live.paused and not live.loading and not live.wasted and not live.busted and cached_ped ~= nil and vise.native.available() then
            if not live.in_vehicle and not live.phone_open and not live.on_call and (live.minigame == "" or live.minigame == "Working Out") then
                if is_playing_anim_group(cached_ped, PUNCHING_BAG_ANIMS) then
                    workout_timer_s = 20.0
                    basketball_timer_s = 0.0
                    interaction_timer_s = 0.0
                    live.minigame = "Working Out"
                    live.in_melee = false
                end
            end
            if live.minigame == "" then
                local ok_sh, shooting = pcall(vise.native.call, "PED::IS_PED_SHOOTING", "h->b", cached_ped)
                if ok_sh and shooting == true then
                    local ok_wp, wp_hash = pcall(vise.native.call, "WEAPON::GET_SELECTED_PED_WEAPON", "h->u32", cached_ped)
                    local sport_lbl = if ok_wp and type(wp_hash) == "number" then SPORTS_WEAPON_BY_HASH[wp_hash] else nil
                    if sport_lbl == "Playing Basketball" then
                        basketball_timer_s = 15.0
                        live.minigame = "Playing Basketball"
                    elseif sport_lbl == nil and ok_wp and type(wp_hash) == "number" and wp_hash ~= 0 and wp_hash ~= 0xA2719263 then
                        shootout_timer_s = 12.0
                    end
                end
            end
        end
    end

    if not live.initial_loading and not live.loading then
        bridge:poll()
    end

    if pending_save_cfg then
        pending_save_cfg = false
        persist_config()
        write_live_snapshot()
        heartbeat_accum_s = 0.0
    end

    perf_sample_accum_s += safe_dt
    if perf_sample_accum_s >= 10.0 then
        perf_sample_accum_s = 0.0
        sample_script_perf()
    end

    if mod_activity_dirty then
        mod_activity_dirty = false
        poll_accum_s = POLL_INTERVAL_S
    end

    if poll_accum_s >= POLL_INTERVAL_S then
        poll_accum_s = 0.0
        sample_state()
        local ms, md, mst, ma, msong, mart, mstat, melap, mdur, murl = resolve_active_mod_activity()
        live.mod_source = ms
        live.mod_details = md
        live.mod_state = mst
        live.mod_activity = ma
        live.mod_song = msong
        live.mod_artist = mart
        live.mod_station = mstat
        live.mod_song_elapsed = melap
        live.mod_song_duration = mdur
        live.mod_song_url = murl
        if invalidate_phone_preview ~= nil then
            invalidate_phone_preview()
        end

        -- Coarser 200m grid step while driving above 5 mph or when precise places are disabled,
        -- and omit x/y entirely when locations are off (Issue #8).
        local pos_x = 0
        local pos_y = 0
        if cfg.show_location then
            local pos_step = if (live.in_vehicle and live.speed_mph > 5) or not cfg.show_precise_location then 200.0 else 20.0
            pos_x = math.floor(live.x / pos_step)
            pos_y = math.floor(live.y / pos_step)
        end
        local sig = string.format(
            "%s|%s|%s|%s|%s|%s|%d|%s|%s|%s|%s|%s|%s|%s|%s|%s|%s|%s|%s|%s|%s|%s|%s|%s|%s|%s|%s|%s|%s|%s|%s|%s|%u|%s|%s|%s|%u|%u|%s|%s|%d|%d|%d|%d|%d|%d|%d|%d",
            tostring(live.online),
            live.protagonist,
            tostring(live.together),
            tostring(live.in_mission),
            if cfg.show_mission then live.active_mission else "",
            if cfg.show_mission then live.last_mission else "",
            if cfg.show_chapter then live.story_chapter else 0,
            live.save_write_count,
            tostring(live.paused),
            tostring(live.loading),
            tostring(live.initial_loading),
            tostring(live.in_cutscene),
            tostring(live.is_passenger),
            tostring(live.phone_open),
            tostring(live.on_call),
            tostring(live.phone_ringing),
            live.phone_app,
            tostring(live.switching_char),
            tostring(live.wasted),
            tostring(live.busted),
            tostring(live.in_shootout),
            tostring(live.in_melee),
            tostring(live.in_race),
            tostring(live.in_mod_shop),
            live.minigame,
            live.mod_source,
            live.mod_details,
            live.mod_state,
            live.mod_activity,
            live.mod_song,
            live.mod_artist,
            live.mod_station,
            if cfg.show_weather then live.weather_hash else 0,
            if cfg.show_vehicle then live.vehicle_model else "",
            if cfg.show_vehicle then live.vehicle_addon_name else "",
            if cfg.show_radio or cfg.radio_listening_mode or cfg.show_song_cover_art or cfg.show_song_button then live.radio_station else "",
            if cfg.radio_listening_mode or cfg.show_song_cover_art or cfg.show_song_button then live.radio_track_hash else 0,
            if cfg.radio_listening_mode or cfg.show_song_cover_art or cfg.show_song_button then live.radio_song_text_hash else 0,
            live.activity,
            live.region,
            live.interior_id,
            pos_x,
            pos_y,
            live.wanted_level,
            if cfg.show_money then live.money else -1,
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
        if field == "enabled" or field == "use_official_app_id" or field == "check_updates" or field == "show_phone_app" or field == "solo_character_icon" then
            pending_save_cfg = true
        else
            on_manual_cfg_change()
        end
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
            ui_toggle("Official Discord GTA VI Entry (Recent Activity)", "use_official_app_id")
            ui_toggle("Auto-Check for Updates (GitHub)", "check_updates")
            ui_toggle("In-Game Phone App", "show_phone_app")
            if vise.ui.button("Check for Updates") then
                pending_manual_update_check = true
            end
            vise.ui.same_line()
            if vise.ui.button("Test Update Popup") then
                pending_test_update_popup = true
            end
            vise.ui.separator()

            vise.ui.text("Settings Preset: " .. active_preset_label())
            for i = 1, #PRESET_ORDER do
                if i > 1 then
                    vise.ui.same_line()
                end
                local entry = PRESET_ORDER[i]
                local lbl = if active_preset == entry.id then ("[" .. entry.label .. "]") else entry.label
                if vise.ui.button(lbl) then
                    apply_settings_preset(entry.id)
                    sync_menu_bridge()
                end
            end
            vise.ui.separator()

            if active_preset == "default" then
                vise.ui.text("Core Display:")
                ui_toggle("Mission / Free Roam", "show_mission")
                ui_toggle("Story Chapter (Chapter 1-5)", "show_chapter")
                ui_toggle("Story Progress % (from save)", "show_progress")
                ui_toggle("World Location (Leonida Region)", "show_location")
                ui_toggle("Precise Location (Houses & Shops)", "show_precise_location")
                ui_toggle("Character Text (Jason / Lucia)", "show_character")
                ui_toggle("Character Small Icon (Jason / Lucia)", "show_character_icon")
                ui_toggle("Activity & Minigames", "show_activity")
                ui_toggle("Vehicle Name (e.g. Driving a Banshee)", "show_vehicle")
                ui_toggle("Paused / Main Menu / Loading State", "show_menu_state")

                vise.ui.separator()
                vise.ui.text("Icons & Buttons:")
                local shown_icon = if demo_preset_index > 0 and demo_icon_override ~= nil then demo_icon_override else cfg.icon_option
                vise.ui.text("GTA VI Large Icon: " .. (ICON_LABELS[shown_icon] or ("Option " .. tostring(shown_icon))))
                for opt = 1, 5 do
                    if opt > 1 and opt ~= 4 then
                        vise.ui.same_line()
                    end
                    local name = ICON_LABELS[opt] or ("Icon " .. tostring(opt))
                    local label = if shown_icon == opt then ("[" .. name .. "]") else name
                    if vise.ui.button(label) then
                        if demo_preset_index > 0 then
                            demo_icon_override = opt
                            demo_radio_icon_override = false
                        end
                        if cfg.icon_option ~= opt or demo_preset_index > 0 then
                            cfg.icon_option = opt
                            on_manual_cfg_change()
                            sync_menu_bridge()
                        end
                    end
                end
                vise.ui.text("Character Portrait: " .. (CHARACTER_ICON_LABELS[cfg.character_icon_style] or "Default"))
                for c_idx = 1, #CHARACTER_ICON_LABELS do
                    if c_idx > 1 then
                        vise.ui.same_line()
                    end
                    local cname = CHARACTER_ICON_LABELS[c_idx]
                    local clbl = if cfg.character_icon_style == c_idx then ("[" .. cname .. "]") else cname
                    if vise.ui.button(clbl) then
                        if cfg.character_icon_style ~= c_idx then
                            cfg.character_icon_style = c_idx
                            pending_save_cfg = true
                            sync_menu_bridge()
                        end
                    end
                end
                ui_toggle("Solo Portrait Only (Hide Together Badge)", "solo_character_icon")
                ui_toggle("Use Runner Logo as Big Icon (If Available)", "show_runner_logo")
                ui_toggle("Profile Button 1 (Mod Link)", "show_button_1")
                ui_toggle("Profile Button 2 (Runner / VISE Link)", "show_button_2")
                if cfg.show_button_2 then
                    ui_toggle("Button 2: Link to Detected Runner", "button_2_use_runner")
                end

                vise.ui.separator()
                vise.ui.text("Radio & Extras:")
                ui_toggle("Wanted Stars", "show_wanted")
                ui_toggle("Radio Station (When Playing)", "show_radio")
                ui_toggle("Listening To Radio Song (Discord)", "radio_listening_mode")
                if cfg.radio_listening_mode then
                    ui_toggle("Use Radio Station Logo as Big Icon", "radio_station_icon")
                end
                ui_toggle("Song Cover Art as Big Icon (Radio)", "show_song_cover_art")
                ui_toggle("Song Link Button (When Playing)", "show_song_button")
                if cfg.show_song_button then
                    vise.ui.text("Song Link Platform: " .. (SONG_SERVICE_LABELS[cfg.song_button_service] or "Spotify"))
                    for s_idx = 1, #SONG_SERVICE_LABELS do
                        if s_idx > 1 and s_idx ~= 4 then
                            vise.ui.same_line()
                        end
                        local sname = SONG_SERVICE_LABELS[s_idx]
                        local slabel = if cfg.song_button_service == s_idx then ("[" .. sname .. "]") else sname
                        if vise.ui.button(slabel) then
                            if cfg.song_button_service ~= s_idx then
                                cfg.song_button_service = s_idx
                                on_manual_cfg_change()
                                sync_menu_bridge()
                            end
                        end
                    end
                end
                ui_toggle("Elapsed Session Timer", "show_elapsed")
                ui_toggle("In-Game Clock", "show_clock")
                if cfg.show_clock then
                    ui_toggle("Use 12-Hour Clock (unchecked = 24h)", "use_12h_clock")
                end
                ui_toggle("Live Leonida Weather", "show_weather")
                ui_toggle("Cash / Money Balance", "show_money")
                ui_toggle("Vehicle Speed", "show_speed")
                if cfg.show_speed then
                    ui_toggle("Use MPH (unchecked = KM/H)", "use_mph")
                end
            else
                vise.ui.text("Preset locked (" .. active_preset_label() .. ").")
                vise.ui.text("Switch to [Default] to edit individual settings.")
            end

            vise.ui.separator()
            vise.ui.text("Demo / Screenshot Presets: " .. demo_label())
            local live_btn = if demo_preset_index == 0 then "[Live]" else "Live"
            if vise.ui.button(live_btn) then
                if demo_preset_index ~= 0 then
                    demo_preset_index = 0
                    demo_icon_override = nil
                    demo_radio_icon_override = nil
                    pending_save_cfg = true
                    sync_menu_bridge()
                end
            end
            for i = 1, #DEMO_PRESETS do
                if i ~= 4 and i ~= 8 then
                    vise.ui.same_line()
                end
                local p = DEMO_PRESETS[i]
                local lbl = if demo_preset_index == i then ("[" .. p.short .. "]") else p.short
                if vise.ui.button(lbl) then
                    if demo_preset_index ~= i then
                        demo_preset_index = i
                        demo_icon_override = p.icon_option or cfg.icon_option
                        demo_radio_icon_override = p.radio_station_icon == true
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
            if active_preset == "default" then
                vise.ui.separator()
                if reset_confirm_s > 0.0 then
                    vise.ui.text("Reset ALL Default settings to factory values?")
                    if vise.ui.button("Cancel") then
                        reset_confirm_s = 0.0
                        sync_menu_bridge()
                    end
                    vise.ui.same_line()
                    if vise.ui.button("Yes, Reset All") then
                        restore_factory_defaults()
                        sync_menu_bridge()
                    end
                else
                    if vise.ui.button("Restore Factory Defaults...") then
                        reset_confirm_s = 5.0
                        sync_menu_bridge()
                    end
                end
            end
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

-- ---------------------------------------------------------------------------
-- 7. In-Game 3D Smartphone App (On by default; toggleable via VISE F4 / System)
-- ---------------------------------------------------------------------------

local UIKitDraw: any = nil
do
    local ok_ud, mod_ud = pcall(require, "ui_kit_draw")
    if ok_ud and type(mod_ud) == "table" and type(mod_ud.begin_frame) == "function" then
        UIKitDraw = mod_ud
    end
end

-- Renders directly onto GTA VI's 3D in-hand phone display via a 690x1206 script render target
-- (GRAPHICS::_ALLOCATE_RENDER_TARGET / _UPDATE_RENDER_TARGET_ON_ENTITY / HUD::SET_TEXT_RENDER_ID,
-- technique pioneered by vise-trailer & Palmshift) so it moves/tilts naturally with the handset
-- and aligns identically on 16:9, 21:9 ultrawide, and 4K displays with zero extra mods required.
-- Isolated in its own function frame so top-level chunk registers stay well below Luau's 200 limit.
local PhoneAppRT = (function()
local PHONE_OVERLAY_TOKEN = 0x52504301 -- "RPC\x01"
local PHONE_RT_W = 690
local PHONE_RT_H = 1206
local PHONE_FALLBACK_ICON_KEY = "0x6FC7906F07CE87BA" -- Stock GTA VI phone icon fallback if PNG is missing -- vise-validate: ignore
local phone_app_tile_id: number? = nil
local phone_app_using_fallback_icon = false
local phone_app_diag_logged = false
local phone_app_add_err_logged = ""
local phone_app_overlay_active = false
local phone_app_block_grace_s = 0.0
local phone_app_block_max_s = 0.0

-- Render target display lifecycle state
local phone_rt_active = false
local phone_rt_closing = false
local phone_rt_id: number? = nil
local phone_rt_entity: string? = nil
local phone_rt_original: number? = nil
local phone_rt_reset: number? = nil
local phone_rt_attached = false
local phone_rt_confirmed = false
local phone_rt_restoring = false
local phone_rt_restore_ticks = 0
local phone_rt_age = 0.0
local phone_rt_warm = 0
local phone_rt_open_settle = false
local phone_rt_err_logged = false

-- Phone app navigation state (Home + category subpages + Phone Settings)
local phone_rt_mode = "home"
local phone_rt_row = 1
local phone_rt_scroll = 0
local phone_rt_home_row = 1
local phone_rt_home_scroll = 0

-- Only block hidden phone navigation + actions directly bound to D-Pad / A / B
-- (sprint, jump, melee, reload, radio, character wheel, phone close) so players
-- can still walk, drive, steer, look around, and move freely like a stock phone app!
local PHONE_APP_BLOCK_CONTROLS: { number } = if PreviewData ~= nil and type(PreviewData.PHONE_APP_BLOCK_CONTROLS) == "table"
    then PreviewData.PHONE_APP_BLOCK_CONTROLS
    else { 0x4CF871D0, 0x911CB09E, 0x4403F97F, 0xAD7FCC5B, 0x65F9EC5B, 0x43DBF61F, 0x308588E6 }

local PHONE_NAV_PAD_HASHES: { [string]: { number } } = {
    up = { 0x911CB09E, 0x0DC15ADD, 0x6319DB71 },
    down = { 0x4403F97F, 0xB1DA5574, 0x05CA7C52 },
    left = { 0xAD7FCC5B, 0x1AF81D9E, 0xA65EBAB4 },
    right = { 0x65F9EC5B, 0x82A9B758, 0xDEB34313 },
    accept = { 0x43DBF61F, 0x37933367, 0xC7B5340A },
    back = { 0x308588E6, 0x22A3B800, 0x156F7119 },
}
local PHONE_NAV_KEYS: { [string]: { string } } = {
    up = { "UP" },
    down = { "DOWN" },
    left = { "LEFT" },
    right = { "RIGHT" },
    accept = { "ENTER", "RETURN" },
    back = { "BACKSPACE", "BACK", "ESCAPE" },
}
local PHONE_NAV_PADS: { [string]: { string } } = {
    up = { "DPAD_UP" },
    down = { "DPAD_DOWN" },
    left = { "DPAD_LEFT" },
    right = { "DPAD_RIGHT" },
    accept = { "A", "CROSS" },
    back = { "B", "CIRCLE" },
}
local PHONE_NAV_ORDER = { "up", "down", "left", "right", "accept", "back" }
local PHONE_NAV_REPEATS: { [string]: boolean } = { up = true, down = true, left = true, right = true }
local phone_nav_held: { [string]: number } = {}
local phone_nav_next: { [string]: number } = {}
local phone_nav_pressed: { [string]: boolean } = {}
local phone_nav_last_kb = false
local phone_sfx_prefix: string? = nil
local phone_sfx_probed = false
local hide_confirm_s = 0.0
local report_confirm_cat = ""
local report_confirm_s = 0.0
local phone_rt_app_row = 1

-- Light, brief micro-pulses tuned to match GTA VI's built-in phone menu haptics
local PHONE_HAPTICS: { [string]: { number } } = {
    nav = { 20, 32 },
    select = { 28, 48 },
    toggle_on = { 28, 48 },
    toggle_off = { 24, 38 },
    back = { 24, 42 },
    locked = { 45, 72 },
}

local PHONE_SFX_CUE: { [string]: string } = {
    nav = "nav",
    select = "select",
    toggle_on = "select",
    toggle_off = "toggle_off",
    back = "back",
    locked = "back",
}

local PHONE_SFX_OPTS = { volume = 0.65, near = 100.0, far = 200.0 }

local function phone_rt_feedback(kind: string)
    if cfg.phone_vibrate and not phone_nav_last_kb and vise.native.available() then
        local h = PHONE_HAPTICS[kind]
        if h ~= nil then
            pcall(vise.native.call, "PAD::SET_CONTROL_SHAKE", "i32,i32,i32->", 0, h[1], h[2])
        end
    end
    if not cfg.phone_sounds then
        return
    end
    local cue = PHONE_SFX_CUE[kind]
    if cue == nil then
        return
    end
    local audio = (vise :: any).audio
    -- Use XAudio2 (play_at, 32 overlapping voices, zero winmm/PlaySoundW thread stall).
    -- With no listener set on this script, play_at plays centered at full volume.
    if type(audio) ~= "table" or type(audio.play_at) ~= "function" then
        return
    end
    if phone_sfx_prefix ~= nil then
        pcall(audio.play_at, phone_sfx_prefix .. cue .. ".wav", 0.0, 0.0, 0.0, PHONE_SFX_OPTS)
    elseif not phone_sfx_probed then
        phone_sfx_probed = true
        local prefixes = if type((vise :: any).mod) == "table"
            then { "@/assets/discord_rpc_sfx/", "discord_rpc_sfx/" }
            else { "discord_rpc_sfx/", "@/assets/discord_rpc_sfx/" }
        for i = 1, #prefixes do
            local ok_s, sid = pcall(audio.play_at, prefixes[i] .. cue .. ".wav", 0.0, 0.0, 0.0, PHONE_SFX_OPTS)
            if ok_s and type(sid) == "number" then
                phone_sfx_prefix = prefixes[i]
                break
            end
        end
    end
end

local function enable_phone_nav_controls()
    if not vise.native.available() then
        return
    end
    for i = 1, #PHONE_NAV_ORDER do
        local hashes = PHONE_NAV_PAD_HASHES[PHONE_NAV_ORDER[i]]
        if hashes ~= nil then
            for j = 1, #hashes do
                pcall(vise.native.call, "PAD::ENABLE_CONTROL_ACTION", "i32,u32->", 0, hashes[j])
            end
        end
    end
end

local function enable_all_phone_blocked_controls()
    if not vise.native.available() then
        return
    end
    for i = 1, #PHONE_APP_BLOCK_CONTROLS do
        pcall(vise.native.call, "PAD::ENABLE_CONTROL_ACTION", "i32,u32->", 0, PHONE_APP_BLOCK_CONTROLS[i])
    end
end

local function phone_action_is_down(action: string): boolean
    if vise.input ~= nil then
        if type(vise.input.is_down) == "function" then
            local keys = PHONE_NAV_KEYS[action]
            if keys ~= nil then
                for i = 1, #keys do
                    local ok, d = pcall(vise.input.is_down, keys[i])
                    if ok and d == true then
                        phone_nav_last_kb = true
                        return true
                    end
                end
            end
        end
        if type(vise.input.pad_is_down) == "function" or type(vise.input.pad_just_pressed) == "function" then
            local pads = PHONE_NAV_PADS[action]
            if pads ~= nil then
                for i = 1, #pads do
                    if type(vise.input.pad_is_down) == "function" then
                        local ok, d = pcall(vise.input.pad_is_down, pads[i])
                        if ok and d == true then
                            phone_nav_last_kb = false
                            return true
                        end
                    end
                    if type(vise.input.pad_just_pressed) == "function" then
                        local ok_j, dj = pcall(vise.input.pad_just_pressed, pads[i])
                        if ok_j and dj == true then
                            phone_nav_last_kb = false
                            return true
                        end
                    end
                end
            end
        end
    end
    if vise.native.available() then
        local hashes = PHONE_NAV_PAD_HASHES[action]
        if hashes ~= nil then
            for i = 1, #hashes do
                local ok, d = pcall(vise.native.call, "PAD::IS_CONTROL_PRESSED", "i32,u32->b", 0, hashes[i])
                if ok and d == true then
                    phone_nav_last_kb = false
                    return true
                end
            end
        end
    end
    return false
end

local function sample_phone_nav(dt: number)
    table.clear(phone_nav_pressed)
    for i = 1, #PHONE_NAV_ORDER do
        local action = PHONE_NAV_ORDER[i]
        if phone_action_is_down(action) then
            local t = phone_nav_held[action]
            if t == nil then
                phone_nav_held[action] = 0.0
                phone_nav_pressed[action] = true
                phone_nav_next[action] = 0.36
            else
                t += dt
                phone_nav_held[action] = t
                if PHONE_NAV_REPEATS[action] and t >= (phone_nav_next[action] or 0.36) then
                    phone_nav_pressed[action] = true
                    phone_nav_next[action] = t + 0.09
                end
            end
        else
            phone_nav_held[action] = nil
            phone_nav_next[action] = nil
        end
    end
end

-- Lightweight check via vise.input only (does not re-enable disabled PAD controls during close grace)
local function any_phone_close_input_held(): boolean
    if vise.input == nil then
        return false
    end
    if type(vise.input.is_down) == "function" then
        local keys = PHONE_NAV_KEYS.back
        for i = 1, #keys do
            local ok, d = pcall(vise.input.is_down, keys[i])
            if ok and d == true then
                return true
            end
        end
    end
    if type(vise.input.pad_is_down) == "function" then
        local pads = PHONE_NAV_PADS.back
        for i = 1, #pads do
            local ok, d = pcall(vise.input.pad_is_down, pads[i])
            if ok and d == true then
                return true
            end
        end
    end
    return false
end

local function debounce_phone_close_controls()
    if not vise.native.available() then
        return
    end
    pcall(vise.native.call, "PAD::_DEBOUNCE_CONTROL_ACTION", "i32,u32->", 0, 0x4CF871D0) -- phone open/close
    local back_hashes = PHONE_NAV_PAD_HASHES.back
    for i = 1, #back_hashes do
        pcall(vise.native.call, "PAD::_DEBOUNCE_CONTROL_ACTION", "i32,u32->", 0, back_hashes[i])
    end
end

local function block_phone_app_controls()
    if not vise.native.available() then
        return
    end
    for i = 1, #PHONE_APP_BLOCK_CONTROLS do
        pcall(vise.native.call, "PAD::DISABLE_CONTROL_ACTION", "i32,u32,b->", 0, PHONE_APP_BLOCK_CONTROLS[i], false)
    end
end

local function set_phone_app_overlay(active: boolean, force_send: boolean?)
    if active == phone_app_overlay_active and not force_send then
        return
    end
    phone_app_overlay_active = active
    local gui = (vise :: any).gameui
    local phone = if type(gui) == "table" then gui.phone else nil
    if type(phone) == "table" and type(phone.overlay_set) == "function" then
        if active then
            pcall(phone.overlay_set, PHONE_OVERLAY_TOKEN, true, "Discord RPC")
        else
            pcall(phone.overlay_set, PHONE_OVERLAY_TOKEN, false)
        end
    end
end

local function phone_rt_valid_entity(e: any): boolean
    return type(e) == "string" and vise.native.available() and vise.native.handle_valid(e)
end

local PHONE_HAND_NATIVES: { string } = {
    "ENTITY::_GET_ENTITY_ATTACHED_TO_PED_RIGHT_HAND",
    "ENTITY::_GET_ENTITY_ATTACHED_TO_PED_LEFT_HAND",
}

local function phone_rt_get_id(e: string): number?
    local ok, id = pcall(vise.native.call, "HUD::_GET_ENTITY_RENDER_TARGET_ID", "h,i32->i32", e, 0)
    return if ok and type(id) == "number" then id else nil
end

local function phone_rt_get_handset(): string?
    if not vise.native.available() then
        return nil
    end
    local ok_p, ped = pcall(vise.native.call, "PLAYER::PLAYER_PED_ID", "->h")
    if not ok_p or not phone_rt_valid_entity(ped) then
        return nil
    end
    local ok_m, model = pcall(vise.native.call, "MOBILE::_GET_MOBILE_PHONE_MODEL_FOR_PED", "h->u32", ped)
    local expected_model = if ok_m and type(model) == "number" and model ~= 0 then model else 0
    local rt_fallback: string? = nil
    for i = 1, #PHONE_HAND_NATIVES do
        local ok_e, ent = pcall(vise.native.call, PHONE_HAND_NATIVES[i], "h->h", ped)
        if ok_e and phone_rt_valid_entity(ent) then
            if expected_model ~= 0 then
                local ok_em, em = pcall(vise.native.call, "ENTITY::GET_ENTITY_MODEL", "h->u32", ent)
                if ok_em and em == expected_model then
                    return ent :: string
                end
            end
            if rt_fallback == nil then
                local rid = phone_rt_get_id(ent :: string)
                if rid ~= nil and rid > 0 then
                    rt_fallback = ent :: string
                end
            end
        end
    end
    return rt_fallback
end

local function phone_rt_put_id(e: string, id: number): number?
    -- Calls impl 0x143C21A80 and returns hardcoded 1 in 1.0.2.1
    local ok, res = pcall(vise.native.call, "GRAPHICS::_UPDATE_RENDER_TARGET_ON_ENTITY", "h,i32,i32->i32", e, 0, id) -- vise-validate: ignore
    return if ok and type(res) == "number" then res else nil
end

local function phone_rt_select(id: number)
    pcall(vise.native.call, "HUD::SET_TEXT_RENDER_ID", "i32->", id)
end

local function phone_rt_clean(force_now: boolean?)
    if phone_rt_reset ~= nil then
        phone_rt_select(phone_rt_reset)
        phone_rt_reset = nil
    end
    if phone_rt_id ~= nil then
        if phone_rt_attached and phone_rt_entity ~= nil and phone_rt_original ~= nil and phone_rt_valid_entity(phone_rt_entity) then
            local current = phone_rt_get_id(phone_rt_entity)
            if not phone_rt_restoring and (current == phone_rt_id or current == phone_rt_original or type(current) ~= "number" or current <= 0) then
                phone_rt_put_id(phone_rt_entity, phone_rt_original)
                phone_rt_restoring = true
                current = phone_rt_get_id(phone_rt_entity)
            end
            if phone_rt_restoring and not force_now then
                phone_rt_restore_ticks += 1
                if current ~= phone_rt_original and phone_rt_restore_ticks < 30 then
                    return
                end
            end
        end
        pcall(vise.native.call, "GRAPHICS::_DEALLOCATE_RENDER_TARGET", "i32->", phone_rt_id)
    end
    phone_rt_confirmed = false
    phone_rt_restoring = false
    phone_rt_restore_ticks = 0
    phone_rt_id = nil
    phone_rt_entity = nil
    phone_rt_original = nil
    phone_rt_attached = false
    phone_rt_closing = false
end

local function close_phone_app(force_now: boolean?)
    local was_open = phone_rt_active
    phone_rt_active = false
    phone_rt_open_settle = false
    hide_confirm_s = 0.0
    reset_confirm_s = 0.0
    report_confirm_cat = ""
    report_confirm_s = 0.0
    table.clear(phone_nav_held)
    table.clear(phone_nav_next)
    table.clear(phone_nav_pressed)
    if was_open or phone_rt_id ~= nil then
        phone_rt_closing = true
        if vise.native.available() then
            pcall(phone_rt_clean, force_now)
        else
            phone_rt_closing = false
        end
    end
    if was_open and not force_now then
        -- Hold phone overlay + block B/phone-close until B is released so closing the app
        -- returns cleanly to the stock phone home screen instead of putting the phone away.
        debounce_phone_close_controls()
        block_phone_app_controls()
        phone_app_block_grace_s = 0.22
        phone_app_block_max_s = 0.55
    else
        phone_app_block_grace_s = 0.0
        phone_app_block_max_s = 0.0
        set_phone_app_overlay(false, true)
        enable_all_phone_blocked_controls()
    end
end

local PHONE_THEME_NAMES: { string } = { "Raindrops", "Dark", "Light", "Vice Sunset", "Discord", "Custom Photo" }
local rain_bg_attempts = 0
local rain_bg_next_try_s = 0.0
local rain_bg_pic_key: string? = nil
local rain_blur_pic_key: string? = nil
local custom_wp_pic_key: string? = nil
local custom_wp_tex_name = "gta6_discord_rpc_wp"
local custom_wp_loaded_file = ""
local custom_wp_attempts = 0
local custom_wp_next_try_s = 0.0
local pending_wp_snap = false
local pending_rpc_snap_slot = ""
local prt_custom_slot_idx = 1
local preview_atlas_attempts = 0
local preview_atlas_next_try_s = 0.0
local preview_atlas_key: string? = nil
local phone_app_add_next_try_s = 0.0

local function load_pkg_or_flat_pic(gui: any, filename: string, tex_name: string): string?
    local paths = if (vise :: any).mod ~= nil
        then { "@/assets/" .. filename, filename, "assets/" .. filename }
        else { filename, "@/assets/" .. filename, "assets/" .. filename }
    for _, bp in ipairs(paths) do
        local ok_pl, key = pcall(gui.picture_load, bp, tex_name)
        if ok_pl and type(key) == "string" and key ~= "" then
            return key
        end
    end
    return nil
end

local function ensure_rain_bg_keys(): (string?, string?)
    if rain_bg_pic_key ~= nil and rain_blur_pic_key ~= nil then
        return rain_bg_pic_key, rain_blur_pic_key
    end
    if rain_bg_attempts >= 3 or uptime_s < rain_bg_next_try_s then
        return rain_bg_pic_key, rain_blur_pic_key
    end
    if not live.online or live.initial_loading or live.loading then
        return nil, nil
    end
    rain_bg_attempts += 1
    rain_bg_next_try_s = uptime_s + 5.0
    local gui = (vise :: any).gameui
    if type(gui) == "table" and type(gui.picture_load) == "function" then
        if rain_bg_pic_key == nil then
            rain_bg_pic_key = load_pkg_or_flat_pic(gui, "discord_rpc_bg_rain.png", "gta6_discord_rpc_rain")
        end
        if rain_blur_pic_key == nil then
            rain_blur_pic_key = load_pkg_or_flat_pic(gui, "discord_rpc_bg_rain_blur.png", "gta6_discord_rpc_rain_blur")
        end
    end
    return rain_bg_pic_key, rain_blur_pic_key
end

local function ensure_preview_atlas_key(): string?
    if preview_atlas_key ~= nil then
        return preview_atlas_key
    end
    if preview_atlas_attempts >= 3 or uptime_s < preview_atlas_next_try_s then
        return nil
    end
    if not live.online or live.initial_loading or live.loading then
        return nil
    end
    preview_atlas_attempts += 1
    preview_atlas_next_try_s = uptime_s + 5.0
    local gui = (vise :: any).gameui
    if type(gui) == "table" and type(gui.picture_load) == "function" then
        preview_atlas_key = load_pkg_or_flat_pic(gui, "discord_rpc_preview.png", "gta6_discord_rpc_preview")
    end
    return preview_atlas_key
end

local function ensure_custom_wp_key(): (string?, string)
    local fname = cfg.phone_wp_file
    if type(fname) ~= "string" or fname == "" then
        return nil, custom_wp_tex_name
    end
    if custom_wp_pic_key ~= nil and custom_wp_loaded_file == fname then
        return custom_wp_pic_key, custom_wp_tex_name
    end
    if custom_wp_attempts >= 3 or uptime_s < custom_wp_next_try_s then
        return custom_wp_pic_key, custom_wp_tex_name
    end
    if not live.online or live.initial_loading or live.loading then
        return nil, custom_wp_tex_name
    end
    custom_wp_attempts += 1
    custom_wp_next_try_s = uptime_s + 5.0
    local gui = (vise :: any).gameui
    if type(gui) == "table" and type(gui.picture_load) == "function" then
        if custom_wp_pic_key ~= nil and type(gui.picture_release) == "function" then
            pcall(gui.picture_release, custom_wp_pic_key)
            custom_wp_pic_key = nil
        end
        local tname = "gta6_discord_rpc_wp_" .. tostring(cfg.phone_wp_seq)
        local ok_pl, key = pcall(gui.picture_load, "vise_exports/" .. fname, tname)
        if ok_pl and type(key) == "string" and key ~= "" then
            custom_wp_pic_key = key
            custom_wp_tex_name = tname
            custom_wp_loaded_file = fname
        end
    end
    return custom_wp_pic_key, custom_wp_tex_name
end

local function capture_custom_phone_wallpaper()
    local scr = (vise :: any).screen
    if type(scr) ~= "table" or type(scr.capture_png) ~= "function" then
        show_card_notice("Update to VISE v1.1.0+ to snap a custom photo wallpaper.", 6.0)
        return
    end
    local sw, sh = 1920, 1080
    if UIKitDraw ~= nil and type(UIKitDraw.state) == "table" then
        local dw = tonumber(UIKitDraw.state.screen_w)
        local dh = tonumber(UIKitDraw.state.screen_h)
        if dw ~= nil and dh ~= nil and dw >= 640 and dh >= 360 then
            sw = math.floor(dw)
            sh = math.floor(dh)
        end
    end
    -- Left-center 9:16 crop avoids the 3D handset on the right side of the screen
    local crop_w = math.max(320, math.min(sw, math.floor(sh * 9 / 16)))
    local crop_x = math.max(0, math.floor((sw - crop_w) * 0.24))
    cfg.phone_wp_seq += 1
    local salt = math.floor(uptime_s * 10) % 100000
    local fname = "discord_rpc_wp_" .. tostring(cfg.phone_wp_seq) .. "_" .. tostring(salt) .. ".png"
    local ok_c, res1, res2 = pcall(scr.capture_png, fname, {
        x = crop_x,
        y = 0,
        w = crop_w,
        h = sh,
        max_width = 512,
        max_height = 896,
    })
    -- Fallback if window frame / DPI scaling makes explicit crop exceed captured bounds
    if ok_c and res1 == false and type(res2) == "string" and string.find(string.lower(res2), "crop", 1, true) ~= nil then
        cfg.phone_wp_seq += 1
        fname = "discord_rpc_wp_" .. tostring(cfg.phone_wp_seq) .. "_" .. tostring(salt) .. ".png"
        ok_c, res1, res2 = pcall(scr.capture_png, fname, { max_width = 896, max_height = 896 })
    end
    if not ok_c or res1 ~= true then
        local err_txt = if not ok_c then tostring(res1) else tostring(res2 or "unavailable")
        vise.log("discord_rpc: custom wallpaper capture failed: " .. err_txt)
        show_card_notice("Photo capture requires Windows + VISE v1.1.0+.", 6.0)
        return
    end
    cfg.phone_wp_file = fname
    cfg.phone_theme = 6
    custom_wp_attempts = 0
    custom_wp_next_try_s = 0.0
    custom_wp_loaded_file = ""
    ensure_custom_wp_key()
    pending_save_cfg = true
    phone_rt_rows_dirty = true
    sync_menu_bridge()
    show_card_notice("Custom Phone Wallpaper captured & applied!", 5.0)
end

local function capture_custom_rpc_image(slot: string)
    local scr = (vise :: any).screen
    if type(scr) ~= "table" or type(scr.capture_png) ~= "function" then
        show_card_notice("Update to VISE v1.1.0+ to snap in-game photos.", 6.0)
        return
    end
    local sw, sh = 1920, 1080
    if UIKitDraw ~= nil and type(UIKitDraw.state) == "table" then
        local dw = tonumber(UIKitDraw.state.screen_w)
        local dh = tonumber(UIKitDraw.state.screen_h)
        if dw ~= nil and dh ~= nil and dw >= 640 and dh >= 360 then
            sw, sh = math.floor(dw), math.floor(dh)
        end
    end
    local sq = math.max(320, math.min(sw, math.floor(sh * 0.78)))
    local cx = math.max(0, math.min(sw - sq, math.floor((sw - sq) * 0.28)))
    local cy = math.max(0, math.floor((sh - sq) * 0.5))
    cfg.phone_wp_seq += 1
    local salt = math.floor(uptime_s * 10) % 100000
    local fname = "discord_rpc_custom_" .. slot .. "_" .. tostring(cfg.phone_wp_seq) .. "_" .. tostring(salt) .. ".png"
    local ok_c, res1, res2 = pcall(scr.capture_png, fname, {
        x = cx, y = cy, w = sq, h = sq, max_width = 512, max_height = 512,
    })
    if ok_c and res1 == false and type(res2) == "string" and string.find(string.lower(res2), "crop", 1, true) ~= nil then
        cfg.phone_wp_seq += 1
        fname = "discord_rpc_custom_" .. slot .. "_" .. tostring(cfg.phone_wp_seq) .. "_" .. tostring(salt) .. ".png"
        ok_c, res1, res2 = pcall(scr.capture_png, fname, { max_width = 512, max_height = 512 })
    end
    if not ok_c or res1 ~= true then
        local err_txt = if not ok_c then tostring(res1) else tostring(res2 or "unavailable")
        show_card_notice("Could not snap photo (" .. err_txt .. ").", 5.5)
        return
    end
    if slot == "large" then
        cfg.icon_option = 6
    else
        cfg.character_icon_style = 6
        cfg.show_character_icon = true
    end
    pending_save_cfg = true
    sync_menu_bridge()
    pending_custom_img_action = "upload_snap:" .. slot .. ":" .. fname
end

local function release_phone_rt_assets()
    local gui = (vise :: any).gameui
    local can_rel = type(gui) == "table" and type(gui.picture_release) == "function"
    if rain_bg_pic_key ~= nil then
        if can_rel then
            pcall(gui.picture_release, rain_bg_pic_key)
        end
        rain_bg_pic_key = nil
    end
    if rain_blur_pic_key ~= nil then
        if can_rel then
            pcall(gui.picture_release, rain_blur_pic_key)
        end
        rain_blur_pic_key = nil
    end
    if custom_wp_pic_key ~= nil then
        if can_rel then
            pcall(gui.picture_release, custom_wp_pic_key)
        end
        custom_wp_pic_key = nil
    end
    if preview_atlas_key ~= nil then
        if can_rel then
            pcall(gui.picture_release, preview_atlas_key)
        end
        preview_atlas_key = nil
    end
    rain_bg_attempts = 0
    rain_bg_next_try_s = 0.0
    custom_wp_attempts = 0
    custom_wp_next_try_s = 0.0
    custom_wp_loaded_file = ""
    preview_atlas_attempts = 0
    preview_atlas_next_try_s = 0.0
end

local function teardown_phone_app()
    close_phone_app(true)
    enable_all_phone_blocked_controls()
    if phone_app_tile_id ~= nil then
        local gui = (vise :: any).gameui
        local phone = if type(gui) == "table" then gui.phone else nil
        if type(phone) == "table" and type(phone.app_remove) == "function" then
            pcall(phone.app_remove, phone_app_tile_id)
        end
        phone_app_tile_id = nil
        phone_app_using_fallback_icon = false
    end
end

type PhoneRtRow = {
    kind: "toggle" | "choice" | "sub" | "action" | "danger",
    label: string,
    desc: string?,
    field: string?,
    unlocked: boolean?,
    target: string?,
    value_text: string?,
    toggle_val: boolean?,
    preview: string?,
    on_delta: ((number) -> ())?,
    on_select: (() -> ())?,
}

local PHONE_RT_PAGE_TITLES: { [string]: string } = {
    story = "Story & Character",
    world = "World & Action",
    radio = "Radio & Music",
    icons = "Icons & Links",
    custom_img = "Custom Images",
    extra = "HUD & Extras",
    app = "System",
    phone = "Phone Settings",
    report = "Report Issue",
}

local PHONE_RT_ICON_SHORT: { string } = { "Full", "VI", "Cover", "Mono", "Cards", "Custom" }

local PRT_GROUP_FIELDS: { [string]: { string } } = {
    story = { "show_mission", "show_chapter", "show_progress", "show_character", "show_character_icon", "show_menu_state" },
    world = { "show_location", "show_precise_location", "show_activity", "show_vehicle", "show_wanted", "show_weather" },
    radio = { "show_radio", "radio_listening_mode", "radio_station_icon", "show_song_cover_art", "show_song_button" },
    icons = { "show_runner_logo", "show_button_1", "show_button_2" },
    extra = { "show_clock", "use_12h_clock", "show_money", "show_speed", "use_mph", "show_elapsed" },
}

local function prt_count_on(fields: { string }): (number, number)
    local on_n = 0
    for i = 1, #fields do
        if (cfg :: any)[fields[i]] == true then
            on_n += 1
        end
    end
    return on_n, #fields
end

local function prt_page_subtitle(mode: string): string
    if mode == "home" then
        if not cfg.enabled then
            return "Rich Presence Paused"
        end
        if cfg.use_official_app_id then
            return active_preset_label() .. "  |  Official GTA VI"
        end
        return active_preset_label() .. " Preset"
    elseif mode == "app" then
        return "Mod, Updates & Danger Zone"
    elseif mode == "phone" then
        return "Theme, Sound & Haptics"
    elseif mode == "report" then
        return "Send coords & hashes (no personal info)"
    elseif mode == "custom_img" then
        return "Upload, snap, or paste Discord RPC art"
    elseif active_preset ~= "default" then
        return "Locked by " .. active_preset_label()
    end
    local list = PRT_GROUP_FIELDS[mode]
    if list ~= nil then
        local on_n, tot = prt_count_on(list)
        return tostring(on_n) .. " of " .. tostring(tot) .. " enabled"
    end
    return "Settings"
end

local function build_phone_rt_rows(mode: string): { PhoneRtRow }
    local locked = active_preset ~= "default"
    local function mk_toggle(label: string, field: string, unlocked: boolean, desc: string, preview: string?): PhoneRtRow
        local on = (cfg :: any)[field] == true
        return {
            kind = "toggle",
            label = label,
            desc = desc,
            field = field,
            unlocked = unlocked,
            toggle_val = on,
            preview = preview,
            on_select = function()
                if not unlocked and active_preset ~= "default" then
                    return
                end
                (cfg :: any)[field] = not ((cfg :: any)[field] == true)
                if unlocked then
                    pending_save_cfg = true
                else
                    on_manual_cfg_change()
                end
                sync_menu_bridge()
            end,
        }
    end

    if mode == "home" then
        local preset_idx = 1
        for i = 1, #PRESET_ORDER do
            if PRESET_ORDER[i].id == active_preset then
                preset_idx = i
                break
            end
        end
        local function cycle_preset(delta: number)
            local next_i = ((preset_idx - 1 + delta) % #PRESET_ORDER) + 1
            local p = PRESET_ORDER[next_i]
            if p ~= nil then
                apply_settings_preset(p.id)
                sync_menu_bridge()
            end
        end
        local st_on, st_tot = prt_count_on(PRT_GROUP_FIELDS.story)
        local wo_on, wo_tot = prt_count_on(PRT_GROUP_FIELDS.world)
        local ra_on, ra_tot = prt_count_on(PRT_GROUP_FIELDS.radio)
        local ex_on, ex_tot = prt_count_on(PRT_GROUP_FIELDS.extra)
        local icon_short = PHONE_RT_ICON_SHORT[math.clamp(cfg.icon_option, 1, #PHONE_RT_ICON_SHORT)] or "Full"
        local theme_idx = math.clamp(math.floor(tonumber(cfg.phone_theme) or 1), 1, #PHONE_THEME_NAMES)
        return {
            mk_toggle("Discord RPC", "enabled", true, "Master switch for Discord Rich Presence"),
            {
                kind = "choice",
                label = "Preset",
                desc = "Switch between Default, Minimal, Detailed & Streamer",
                unlocked = true,
                value_text = active_preset_label(),
                on_delta = cycle_preset,
                on_select = function()
                    cycle_preset(1)
                end,
            },
            { kind = "sub", label = "Story & Character", unlocked = true, target = "story", value_text = tostring(st_on) .. "/" .. tostring(st_tot) },
            { kind = "sub", label = "World & Action", unlocked = true, target = "world", value_text = tostring(wo_on) .. "/" .. tostring(wo_tot) },
            { kind = "sub", label = "Radio & Music", unlocked = true, target = "radio", value_text = tostring(ra_on) .. "/" .. tostring(ra_tot) },
            { kind = "sub", label = "Icons & Links", unlocked = true, target = "icons", value_text = icon_short },
            { kind = "sub", label = "HUD & Extras", unlocked = true, target = "extra", value_text = tostring(ex_on) .. "/" .. tostring(ex_tot) },
            { kind = "sub", label = "Phone Settings", unlocked = true, target = "phone", value_text = PHONE_THEME_NAMES[theme_idx] or "Raindrops" },
            { kind = "sub", label = "System", unlocked = true, target = "app", value_text = if demo_preset_index > 0 then (DEMO_PRESETS[demo_preset_index].short or "Test") else "" },
        }
    elseif mode == "story" then
        return {
            mk_toggle("Mission Name", "show_mission", false, "Live active mission via VISE Story Flow"),
            mk_toggle("Story Chapter", "show_chapter", false, "Shows Chapter 1-5 on your Discord card"),
            mk_toggle("Progress %", "show_progress", false, "Story completion percentage from save"),
            mk_toggle("Character Text", "show_character", false, "Show Jason or Lucia name in status line"),
            mk_toggle("Portrait Badge", "show_character_icon", false, "Small corner portrait of active character", "portrait_badge"),
            mk_toggle("Menu / Loading", "show_menu_state", false, "Show In Menu & Loading Screen states"),
        }
    elseif mode == "world" then
        return {
            mk_toggle("Leonida Region", "show_location", false, "Show current neighborhood or waterway"),
            mk_toggle("Precise Places", "show_precise_location", false, "Nearby safehouses, shops, gyms & spots"),
            mk_toggle("Activities", "show_activity", false, "Combat, sports, workouts & minigames"),
            mk_toggle("Vehicle Name", "show_vehicle", false, "Exact car, bike, boat or aircraft model"),
            mk_toggle("Wanted Stars", "show_wanted", false, "Live police wanted level on your card"),
            mk_toggle("Live Weather", "show_weather", false, "Current Leonida sky & storm conditions"),
        }
    elseif mode == "radio" then
        local svc_idx = math.clamp(cfg.song_button_service, 1, #SONG_SERVICE_LABELS)
        local function cycle_svc(delta: number)
            if active_preset ~= "default" then
                return
            end
            cfg.song_button_service = ((svc_idx - 1 + delta) % #SONG_SERVICE_LABELS) + 1
            on_manual_cfg_change()
            sync_menu_bridge()
        end
        return {
            mk_toggle("Radio Station", "show_radio", false, "Show active Leonida radio station name"),
            mk_toggle("Listening Mode", "radio_listening_mode", false, "Discord Listening card + song progress"),
            mk_toggle("Station Logo", "radio_station_icon", false, "Show station art as the big Discord icon", "radio_logos"),
            mk_toggle("Song Cover Art", "show_song_cover_art", false, "Show track album art when music plays"),
            mk_toggle("Song Link Button", "show_song_button", false, "Clickable link to playing track on card"),
            {
                kind = "choice",
                label = "Music App",
                desc = "Service opened by the Song Link button",
                unlocked = false,
                value_text = SONG_SERVICE_LABELS[svc_idx] or "Spotify",
                on_delta = cycle_svc,
                on_select = function()
                    cycle_svc(1)
                end,
            },
        }
    elseif mode == "icons" then
        local icon_idx = math.clamp(cfg.icon_option, 1, #ICON_LABELS)
        local function cycle_icon(delta: number)
            if active_preset ~= "default" then
                return
            end
            cfg.icon_option = ((icon_idx - 1 + delta) % #ICON_LABELS) + 1
            on_manual_cfg_change()
            sync_menu_bridge()
        end
        local cstyle_idx = math.clamp(cfg.character_icon_style, 1, #CHARACTER_ICON_LABELS)
        local function cycle_cstyle(delta: number)
            cfg.character_icon_style = ((cstyle_idx - 1 + delta) % #CHARACTER_ICON_LABELS) + 1
            pending_save_cfg = true
            sync_menu_bridge()
        end
        local btn2_idx = if not cfg.show_button_2 then 1 elseif cfg.button_2_use_runner then 2 else 3
        local BTN2_LABELS = { "Off", "Runner", "VISE" }
        local function cycle_btn2(delta: number)
            if active_preset ~= "default" then
                return
            end
            local next_i = ((btn2_idx - 1 + delta) % 3) + 1
            if next_i == 1 then
                cfg.show_button_2 = false
            elseif next_i == 2 then
                cfg.show_button_2 = true
                cfg.button_2_use_runner = true
            else
                cfg.show_button_2 = true
                cfg.button_2_use_runner = false
            end
            on_manual_cfg_change()
            sync_menu_bridge()
        end
        return {
            {
                kind = "choice",
                label = "GTA VI Icon",
                desc = if cfg.icon_option == 6
                    then "Uses your Custom Large Image from Custom Images (falls back to Full Logo if unset)"
                    else "Large Discord artwork (Full, VI, Cover, Mono, Postcards, Custom)",
                unlocked = false,
                value_text = ICON_LABELS[icon_idx] or "Full Logo",
                preview = "gtavi_icon",
                on_delta = cycle_icon,
                on_select = function()
                    cycle_icon(1)
                end,
            },
            {
                kind = "choice",
                label = "Character Portrait",
                desc = if cfg.character_icon_style == 6
                    then "Uses your Custom Jason, Lucia & Together images (falls back to Default if unset)"
                    else "Jason, Lucia & Together portrait badge style",
                unlocked = true,
                value_text = CHARACTER_ICON_LABELS[cstyle_idx] or "Default",
                preview = "char_portrait",
                on_delta = cycle_cstyle,
                on_select = function()
                    cycle_cstyle(1)
                end,
            },
            {
                kind = "sub",
                label = "Custom Images",
                desc = "Upload PNG/JPG/GIF in browser Studio, snap GTA VI photos, or paste image URLs",
                unlocked = true,
                target = "custom_img",
                value_text = "Setup",
            },
            mk_toggle("Solo Portrait Only", "solo_character_icon", true, "Always show your active character instead of the Together portrait", "solo_portrait"),
            mk_toggle("Runner Logo", "show_runner_logo", false, "Use detected runner logo as main icon", "runner_logo"),
            mk_toggle("Mod Link Button", "show_button_1", false, "Show Get GTA VI RPC Mod button on Discord"),
            {
                kind = "choice",
                label = "Runner / VISE",
                desc = "2nd Discord button: Off, your Runner, or VISE (separate from Song Link)",
                unlocked = false,
                value_text = BTN2_LABELS[btn2_idx] or "Off",
                on_delta = cycle_btn2,
                on_select = function()
                    cycle_btn2(1)
                end,
            },
        }
    elseif mode == "custom_img" then
        local SLOT_IDS = { "large", "jason", "lucia", "together" }
        local SLOT_NAMES = { "Large Icon", "Jason", "Lucia", "Together" }
        local s_idx = math.clamp(prt_custom_slot_idx, 1, 4)
        local s_id = SLOT_IDS[s_idx]
        local s_name = SLOT_NAMES[s_idx]
        local function cycle_slot(delta: number)
            prt_custom_slot_idx = ((s_idx - 1 + delta) % 4) + 1
        end
        return {
            {
                kind = "action",
                label = "Open Upload Studio",
                desc = "Opens drag-and-drop uploader, square cropper & live preview in your PC browser",
                unlocked = true,
                value_text = "Open",
                on_select = function()
                    pending_custom_img_action = "open_studio"
                end,
            },
            {
                kind = "choice",
                label = "Target Slot",
                desc = "Choose which Discord image slot Snap, Paste URL, and Clear apply to",
                unlocked = true,
                value_text = s_name,
                on_delta = cycle_slot,
                on_select = function()
                    cycle_slot(1)
                end,
            },
            {
                kind = "action",
                label = "Snap In-Game Photo",
                desc = "Capture a 512x512 GTA VI screenshot for " .. s_name .. " & upload to Discord (catbox.moe)",
                unlocked = true,
                value_text = "Snap",
                on_select = function()
                    pending_rpc_snap_slot = s_id
                end,
            },
            {
                kind = "action",
                label = "Paste URL (Clipboard)",
                desc = "Apply an https:// image link from your PC clipboard to " .. s_name,
                unlocked = true,
                value_text = "Paste",
                on_select = function()
                    pending_custom_img_action = "paste_url:" .. s_id
                end,
            },
            {
                kind = "action",
                label = "Clear Slot Image",
                desc = "Reset " .. s_name .. " back to built-in GTA VI Rich Presence artwork",
                unlocked = true,
                value_text = "Clear",
                on_select = function()
                    pending_custom_img_action = "clear:" .. s_id
                end,
            },
        }
    elseif mode == "extra" then
        return {
            mk_toggle("In-Game Clock", "show_clock", false, "Show current Leonida time of day"),
            mk_toggle("12-Hour Clock", "use_12h_clock", false, "Use AM/PM format instead of 24-hour"),
            mk_toggle("Cash Balance", "show_money", false, "Show active character wallet cash"),
            mk_toggle("Vehicle Speed", "show_speed", false, "Show live driving speed on Discord"),
            mk_toggle("Use MPH", "use_mph", false, "Display speed in MPH instead of KM/H"),
            mk_toggle("Elapsed Timer", "show_elapsed", false, "Show total session play timer"),
        }
    elseif mode == "phone" then
        local theme_idx = math.clamp(math.floor(tonumber(cfg.phone_theme) or 1), 1, #PHONE_THEME_NAMES)
        local function cycle_theme(delta: number)
            cfg.phone_theme = ((theme_idx - 1 + delta) % #PHONE_THEME_NAMES) + 1
            pending_save_cfg = true
            sync_menu_bridge()
        end
        return {
            {
                kind = "choice",
                label = "App Theme",
                desc = "Switch look: Raindrops, Dark, Light, Vice Sunset, Discord, Custom Photo",
                unlocked = true,
                value_text = PHONE_THEME_NAMES[theme_idx] or "Raindrops",
                preview = "phone_theme",
                on_delta = cycle_theme,
                on_select = function()
                    cycle_theme(1)
                end,
            },
            {
                kind = "action",
                label = "Snap Photo Wallpaper",
                desc = if cfg.phone_wp_file ~= ""
                    then "Capture a new live GTA VI photo as your 3D phone wallpaper (VISE 1.1.0+)"
                    else "Snap a live GTA VI photo as your custom 3D phone wallpaper (VISE 1.1.0+)",
                unlocked = true,
                value_text = "Snap",
                on_select = function()
                    pending_wp_snap = true
                end,
            },
            mk_toggle("App Sounds", "phone_sounds", true, "Play subtle click and toggle sounds inside the phone app"),
            mk_toggle("App Vibration", "phone_vibrate", true, "Subtle controller haptic pulses when navigating the phone app"),
        }
    elseif mode == "report" then
        local function mk_report(cat: string, label: string, confirm_lbl: string, desc: string): PhoneRtRow
            local confirming = report_confirm_s > 0.0 and report_confirm_cat == cat
            return {
                kind = "action",
                label = if confirming then confirm_lbl else label,
                desc = if confirming
                    then "Sends coords, hashes & versions only (no personal info). Press A to send"
                    else desc,
                unlocked = true,
                value_text = if confirming then "Send" else "Report",
                on_select = function()
                    if report_confirm_s > 0.0 and report_confirm_cat == cat then
                        report_confirm_cat = ""
                        report_confirm_s = 0.0
                        pending_feedback_cat = cat
                    else
                        report_confirm_cat = cat
                        report_confirm_s = 5.0
                    end
                end,
            }
        end
        return {
            mk_report("wrong_location", "Wrong / Missing Location", "Send Location Report?", "Report an incorrect or missing Leonida place at your current coords"),
            mk_report("missing_vehicle", "Missing / Wrong Vehicle", "Send Vehicle Report?", "Report an unnamed or mislabeled vehicle hash you are currently in"),
            mk_report("missing_song", "Missing / Wrong Song", "Send Radio Report?", "Report a missing or mismatched radio station or track hash"),
            mk_report("wrong_activity", "Wrong / Stuck Activity", "Send Activity Report?", "Report an incorrect or stuck Discord activity status"),
            {
                kind = "action",
                label = "Copy & Save Debug Info",
                desc = "Copy coords, hashes & versions to clipboard and save locally (offline)",
                unlocked = true,
                value_text = "Copy",
                on_select = function()
                    report_confirm_cat = ""
                    report_confirm_s = 0.0
                    pending_feedback_cat = "copy_debug"
                end,
            },
        }
    else -- "app" (System)
        local function cycle_demo(delta: number)
            local total = #DEMO_PRESETS + 1
            demo_preset_index = (demo_preset_index + delta) % total
            if demo_preset_index > 0 then
                demo_icon_override = DEMO_PRESETS[demo_preset_index].icon_option or cfg.icon_option
                demo_radio_icon_override = DEMO_PRESETS[demo_preset_index].radio_station_icon == true
            else
                demo_icon_override = nil
                demo_radio_icon_override = nil
            end
            pending_save_cfg = true
            sync_menu_bridge()
        end
        local demo_short = if demo_preset_index > 0 and DEMO_PRESETS[demo_preset_index] ~= nil
            then DEMO_PRESETS[demo_preset_index].short
            else "Live"
        return {
            mk_toggle("Official GTA VI", "use_official_app_id", true, "Use Discord verified GTA VI entry (hides art)"),
            mk_toggle("Auto Updates", "check_updates", true, "Check GitHub every 12h for mod updates"),
            {
                kind = "action",
                label = "Check for Updates",
                desc = "Check GitHub for new releases & hotfixes now",
                unlocked = true,
                value_text = "Check",
                on_select = function()
                    pending_manual_update_check = true
                end,
            },
            {
                kind = "choice",
                label = "Test Presence",
                desc = if demo_preset_index == 0
                    then "Cycle sample Discord cards (Live = off)"
                    else demo_label(),
                unlocked = true,
                value_text = demo_short,
                preview = "test_presence",
                on_delta = cycle_demo,
                on_select = function()
                    cycle_demo(1)
                end,
            },
            {
                kind = "action",
                label = "Test Update Popup",
                desc = "Preview the native GTA VI update notification card",
                unlocked = true,
                value_text = "Show",
                on_select = function()
                    pending_test_update_popup = true
                end,
            },
            {
                kind = "sub",
                label = "Report Issue & Debug",
                desc = "Report wrong location, vehicle, song, or copy debug info",
                unlocked = true,
                target = "report",
                value_text = "",
            },
            {
                kind = "danger",
                label = if reset_confirm_s > 0.0 then "Are you sure?" else "Reset Defaults",
                desc = if locked then "Switch Preset to Default to reset"
                    elseif reset_confirm_s > 0.0 then "Press A again within 5s to reset all Default toggles"
                    else "Restore factory Default display toggles (asks to confirm)",
                unlocked = false,
                value_text = if locked then "" elseif reset_confirm_s > 0.0 then "Reset" else "",
                on_select = function()
                    if active_preset ~= "default" then
                        return
                    end
                    hide_confirm_s = 0.0
                    if reset_confirm_s > 0.0 then
                        restore_factory_defaults()
                    else
                        reset_confirm_s = 5.0
                    end
                    sync_menu_bridge()
                end,
            },
            {
                kind = "danger",
                label = if hide_confirm_s > 0.0 then "Are you sure?" else "Hide Phone App",
                desc = if hide_confirm_s > 0.0
                    then "Press A again within 5s to hide (re-enable in VISE F4)"
                    else "Remove tile from phone (asks to confirm; re-enable in F4)",
                unlocked = true,
                value_text = if hide_confirm_s > 0.0 then "Hide" else "",
                on_select = function()
                    reset_confirm_s = 0.0
                    if hide_confirm_s > 0.0 then
                        hide_confirm_s = 0.0
                        cfg.show_phone_app = false
                        pending_save_cfg = true
                        teardown_phone_app()
                    else
                        hide_confirm_s = 5.0
                    end
                    sync_menu_bridge()
                end,
            },
        }
    end
end

local phone_rt_rows_cache: { PhoneRtRow } = {}
local phone_rt_rows_mode = ""
local phone_rt_rows_dirty = true
local prt_preview_dirty = true
local prt_prev_l1 = "Exploring Leonida"
local prt_prev_l2 = ""
local prt_prev_large = 0
local prt_prev_small: number? = nil
local prt_prev_listening = false
local prt_prev_elapsed_sec = -1
local prt_prev_elapsed_str = "00:00"

local function get_phone_rt_rows(mode: string): { PhoneRtRow }
    if phone_rt_rows_dirty or phone_rt_rows_mode ~= mode then
        phone_rt_rows_cache = build_phone_rt_rows(mode)
        phone_rt_rows_mode = mode
        phone_rt_rows_dirty = false
    end
    return phone_rt_rows_cache
end

local function invalidate_prt_preview()
    prt_preview_dirty = true
end

local function refresh_phone_app_rows()
    phone_rt_rows_dirty = true
    prt_preview_dirty = true
    if not phone_rt_active then
        return
    end
    local rows = get_phone_rt_rows(phone_rt_mode)
    if #rows > 0 then
        phone_rt_row = math.clamp(phone_rt_row, 1, #rows)
    end
end

local function handle_phone_rt_input()
    local rows = get_phone_rt_rows(phone_rt_mode)
    local count = #rows
    if count == 0 then
        return
    end
    phone_rt_row = math.clamp(phone_rt_row, 1, count)
    if phone_nav_pressed.up then
        phone_rt_row = if phone_rt_row <= 1 then count else (phone_rt_row - 1)
        if reset_confirm_s > 0.0 or hide_confirm_s > 0.0 or report_confirm_s > 0.0 then
            reset_confirm_s = 0.0
            hide_confirm_s = 0.0
            report_confirm_cat = ""
            report_confirm_s = 0.0
            phone_rt_rows_dirty = true
        end
        if count > 1 then
            phone_rt_feedback("nav")
        end
    elseif phone_nav_pressed.down then
        phone_rt_row = if phone_rt_row >= count then 1 else (phone_rt_row + 1)
        if reset_confirm_s > 0.0 or hide_confirm_s > 0.0 or report_confirm_s > 0.0 then
            reset_confirm_s = 0.0
            hide_confirm_s = 0.0
            report_confirm_cat = ""
            report_confirm_s = 0.0
            phone_rt_rows_dirty = true
        end
        if count > 1 then
            phone_rt_feedback("nav")
        end
    end
    local r = rows[phone_rt_row]
    if r ~= nil then
        local row_locked = (r.unlocked ~= true) and (active_preset ~= "default")
        local function fire_toggle()
            if row_locked then
                phone_rt_feedback("locked")
                return
            end
            if r.on_select ~= nil then
                r.on_select()
                phone_rt_rows_dirty = true
                prt_preview_dirty = true
                local is_on = if r.field ~= nil then ((cfg :: any)[r.field] == true) else true
                phone_rt_feedback(if is_on then "toggle_on" else "toggle_off")
            end
        end
        if phone_nav_pressed.left then
            if r.kind == "choice" and r.on_delta ~= nil then
                if row_locked then
                    phone_rt_feedback("locked")
                else
                    r.on_delta(-1)
                    phone_rt_rows_dirty = true
                    prt_preview_dirty = true
                    phone_rt_feedback("select")
                end
            elseif r.kind == "toggle" then
                fire_toggle()
            end
        elseif phone_nav_pressed.right then
            if r.kind == "choice" and r.on_delta ~= nil then
                if row_locked then
                    phone_rt_feedback("locked")
                else
                    r.on_delta(1)
                    phone_rt_rows_dirty = true
                    prt_preview_dirty = true
                    phone_rt_feedback("select")
                end
            elseif r.kind == "sub" and r.target ~= nil then
                if phone_rt_mode == "app" or phone_rt_mode == "icons" then
                    phone_rt_app_row = phone_rt_row
                else
                    phone_rt_home_row = phone_rt_row
                end
                phone_rt_mode = r.target
                phone_rt_row = 1
                phone_rt_scroll = 0
                phone_rt_rows_dirty = true
                phone_rt_feedback("select")
            elseif r.kind == "toggle" then
                fire_toggle()
            end
        elseif phone_nav_pressed.accept then
            if r.kind == "sub" and r.target ~= nil then
                if phone_rt_mode == "app" or phone_rt_mode == "icons" then
                    phone_rt_app_row = phone_rt_row
                else
                    phone_rt_home_row = phone_rt_row
                end
                phone_rt_mode = r.target
                phone_rt_row = 1
                phone_rt_scroll = 0
                phone_rt_rows_dirty = true
                phone_rt_feedback("select")
            elseif r.kind == "toggle" then
                fire_toggle()
            elseif r.on_select ~= nil then
                if row_locked then
                    phone_rt_feedback("locked")
                else
                    r.on_select()
                    phone_rt_rows_dirty = true
                    prt_preview_dirty = true
                    phone_rt_feedback("select")
                end
            end
        end
    end
    if phone_nav_pressed.back then
        reset_confirm_s = 0.0
        hide_confirm_s = 0.0
        report_confirm_cat = ""
        report_confirm_s = 0.0
        phone_rt_rows_dirty = true
        if phone_rt_mode == "report" then
            phone_rt_mode = "app"
            phone_rt_row = phone_rt_app_row
            phone_rt_scroll = 0
        elseif phone_rt_mode == "custom_img" then
            phone_rt_mode = "icons"
            phone_rt_row = phone_rt_app_row
            phone_rt_scroll = 0
        elseif phone_rt_mode ~= "home" then
            phone_rt_mode = "home"
            phone_rt_row = phone_rt_home_row
            phone_rt_scroll = phone_rt_home_scroll
        else
            close_phone_app(false)
        end
        phone_rt_feedback("back")
    end
end

-- 6 native GTA VI phone app themes (loaded from discord_rpc_data; Raindrops fallback if unavailable)
local PHONE_THEMES: { { [string]: any } } = if PreviewData ~= nil and type(PreviewData.PHONE_THEMES) == "table" and #PreviewData.PHONE_THEMES >= 5
    then PreviewData.PHONE_THEMES
    else {
        {
            kind = "rain", bg = { 12, 8, 18, 1 }, gap = { 10, 7, 16, 1 }, top_fade = { 68, 44, 92, 0.55 },
            card = { 26, 18, 38, 0.58 }, card_sel = { 46, 30, 66, 0.72 }, border = { 252, 236, 248, 1 },
            card_danger = { 46, 18, 30, 0.64 }, card_danger_sel = { 68, 24, 38, 0.78 }, panel = { 18, 12, 28, 0.56 },
            ink = { 248, 246, 254, 1 }, muted = { 186, 174, 212, 1 }, accent = { 252, 142, 190, 1 },
            hdr_accent = { 252, 142, 190, 1 }, coral = { 255, 168, 118, 1 }, green = { 74, 226, 134, 1 },
            danger = { 255, 96, 112, 1 }, sw_on = { 64, 214, 128, 1 }, sw_off = { 46, 36, 62, 1 },
            sw_lock = { 36, 28, 48, 1 }, sw_knob = { 255, 255, 255, 1 }, white = { 255, 255, 255, 1 },
        },
    }

local function active_phone_theme(): { [string]: any }
    local idx = math.clamp(math.floor(tonumber(cfg.phone_theme) or 1), 1, #PHONE_THEMES)
    return PHONE_THEMES[idx]
end

local function prt_text(D: any, s: string, x: number, y: number, size: number, color: { number }, max_w: number, right: boolean?, bold: boolean?)
    D.text(s, x, y, {
        size = size,
        color = color,
        max_width = max_w,
        align = if right then "right" else "left",
        face = if bold then "bold" else "plain",
        capline = true,
    })
end

local function prt_text_wrap(D: any, s: string, x: number, y: number, size: number, color: { number }, wrap_w: number, line_gap: number?, bold: boolean?, measure: boolean?): (number, number)
    return D.text(s, x, y, {
        size = size,
        color = color,
        wrap = wrap_w,
        line_gap = line_gap or 3,
        align = "left",
        face = if bold then "bold" else "plain",
        capline = true,
        measure = measure == true,
    })
end

local function prt_text_center(D: any, s: string, cx: number, y: number, size: number, color: { number }, bold: boolean?)
    D.text(s, cx, y, {
        size = size,
        color = color,
        align = "center",
        face = if bold then "bold" else "plain",
        capline = true,
    })
end

local function prt_text_mid(D: any, s: string, x: number, mid_y: number, size: number, color: { number }, max_w: number, right: boolean?, bold: boolean?)
    local face = if bold then "bold" else "plain"
    local ch = D.cap_height(size, face)
    D.text(s, x, mid_y - ch / 2, {
        size = size,
        color = color,
        max_width = max_w,
        align = if right then "right" else "left",
        face = face,
        capline = true,
    })
end

local function prt_pill_switch(D: any, T: { [string]: any }, right_x: number, mid_y: number, on: boolean, locked_row: boolean)
    local h = 30
    local w = 54
    local x = right_x - w
    local y = mid_y - h / 2
    local track_col = if locked_row then T.sw_lock elseif on then T.sw_on else T.sw_off
    -- Opaque capsule: circles first, center bar on top -> zero alpha-overlap seams
    D.shape("circle", x, y, h, h, track_col)
    D.shape("circle", x + w - h, y, h, h, track_col)
    D.rect(x + h / 2, y, w - h, h, track_col)
    local knob_d = 22
    local pad = (h - knob_d) / 2
    local kx = if on then (x + w - pad - knob_d) else (x + pad)
    D.shape("circle", kx, y + pad, knob_d, knob_d, if locked_row then T.muted else T.sw_knob)
end

-- Pre-baked anti-aliased rounded card mask & hollow spaced focus ring in bottom strip of discord_rpc_preview.png (640x800)
-- Cuts per-row card + focus ring cost from 21 sprites down to 2 sprites and lets wallpaper show through the focus gap.
local PREVIEW_CARD_UV = { 43 / 640, 644 / 800, 597 / 640, 712 / 800 }
local PREVIEW_RING_UV = { 37 / 640, 716 / 800, 603 / 640, 796 / 800 }
local PREVIEW_SQ_RING_UV = { 324 / 640, 562 / 800, 400 / 640, 638 / 800 }
local PREVIEW_TH_RING_UV = { 408 / 640, 562 / 800, 506 / 640, 638 / 800 }
local PREVIEW_CIRC_RING_UV = { 516 / 640, 562 / 800, 592 / 640, 638 / 800 }

local PRT_TEX: { [string]: { key: string, name: string } } = {}
local function prt_tex(slot: string, key: string, name: string): { key: string, name: string }
    local t = PRT_TEX[slot]
    if t == nil or t.key ~= key or t.name ~= name then
        t = { key = key, name = name }
        PRT_TEX[slot] = t
    end
    return t
end

local PREVIEW_TILE_UVS: { [number]: { number } } = {}
for slot = 0, 63 do
    local col = slot % 8
    local row = math.floor(slot / 8)
    PREVIEW_TILE_UVS[slot] = { (col * 80 + 2) / 640, (row * 80 + 2) / 800, (col * 80 + 78) / 640, (row * 80 + 78) / 800 }
end

local PRT_UI = {
    char_labels = { "Jason", "Lucia", "Together" },
    dim_28 = { 255, 255, 255, 0.28 },
    dim_32 = { 255, 255, 255, 0.32 },
    dim_34 = { 255, 255, 255, 0.34 },
    dim_48 = { 255, 255, 255, 0.48 },
    light_dim_48 = { 28, 32, 42, 0.48 },
    photo_scrim = { 10, 10, 18, 0.24 },
    region_slots = { 8, 9, 10, 11, 12, 13 },
    region_labels = { "Vice", "Keys", "Grass", "Port", "Ambr.", "Kalaga" },
    icon_slots = { 0, 1, 2, 3, 8 },
    icon_labels = { "Full", "VI", "Cover", "Mono", "Cards" },
    runner_slots = { 14, 15, 16, 17 },
    runner_labels = { "Larp", "VODKA", "ReVIve", "PengVIn" },
    radio_slots = { 38, 34, 29, 28, 41, 32 },
    theme_labels = { "Rain", "Dark", "Light", "Sunset", "Discord", "Photo" },
    rain_thumb_uv = { 0.15, 0.12, 0.85, 0.52 },
    wp_thumb_uv = { 0.12, 0.10, 0.88, 0.55 },
}

-- Draws a rounded card with real screen-aligned Gaussian-blurred backdrop
local function prt_draw_card_box(D: any, T: { [string]: any }, blur_key: string?, p_key: string?, sw: number, cx: number, y: number, cw: number, h: number, rad: number, fill: { number }, use_mask: boolean)
    if blur_key ~= nil and sw > 0 then
        local ins = 3.5
        local bx, by, bw, bh = cx + ins, y + ins, cw - ins * 2, h - ins * 2
        D.image(
            prt_tex("rain_blur", blur_key, "gta6_discord_rpc_rain_blur"),
            bx, by, bw, bh,
            T.white,
            { bx / sw, by / 1080, (bx + bw) / sw, (by + bh) / 1080 }
        )
    end
    if use_mask and p_key ~= nil then
        D.image(prt_tex("preview", p_key, "gta6_discord_rpc_preview"), cx, y, cw, h, fill, PREVIEW_CARD_UV)
    else
        D.round_rect(cx, y, cw, h, rad, fill)
    end
end

-- Preview atlas (8x6 grid of 80x80 cells with 2px gutter in top 640x480 of 640x640 sheet)
local PREVIEW_RADIO_SLOT: { [string]: number } = {
    ["afrobank fm"] = 21, ["back country radio"] = 22, ["the chamber 106.6"] = 23,
    ["circoloco records radio"] = 24, ["cocoteo fm"] = 25, ["dirty south classics"] = 26,
    ["emotion 98.3"] = 27, ["flash fm"] = 28, ["gloriana blues radio"] = 29,
    ["honey fm"] = 30, ["kaleidoscope fm"] = 31, ["radio la ola"] = 32,
    ["leonida jazz radio"] = 33, ["thrillbilly mud club radio"] = 34, ["radio on-u"] = 35,
    ["stockyard fm"] = 36, ["symphony fm"] = 37, ["the vault"] = 38,
    ["the wipe"] = 39, ["vcrr"] = 40, ["vice city fm"] = 41,
    ["v-rock"] = 42, ["wktt"] = 43, ["worldwide fm"] = 44,
    ["media player"] = 45, ["the sniper of la perle"] = 45,
}

local PREVIEW_CHAR_SLOTS: { { number } } = {
    { 4, 5, 6 }, -- 1: Default (Jason, Lucia, Together)
    { 48, 49, 50 }, -- 2: Alternate
    { 51, 52, 53 }, -- 3: Cutesie
    { 54, 55, 56 }, -- 4: Mog
    { 57, 58, 59 }, -- 5: Aesthetic
}

local function prt_preview_slots(): (number, number?)
    local v = current_view()
    local eff_icon = if (v :: any).demo == true and demo_icon_override ~= nil then demo_icon_override else cfg.icon_option
    local eff_radio_icon = (cfg.show_radio and cfg.radio_listening_mode and cfg.radio_station_icon) or ((v :: any).demo_radio_station_icon == true)
    local eff_runner = cfg.show_runner_logo or ((v :: any).demo_show_runner_logo == true)
    local large = 0
    if cfg.use_official_app_id then
        return 7, nil
    end
    local mg = string.lower(tostring(v.minigame or ""))
    if cfg.show_activity and string.find(mg, "tenebrae lux", 1, true) ~= nil then
        large = 18
    elseif cfg.show_activity and string.find(mg, "street trash", 1, true) ~= nil then
        large = 19
    elseif cfg.show_activity and string.find(mg, "time jackers", 1, true) ~= nil then
        large = 20
    elseif eff_radio_icon and type(v.radio_station) == "string" and v.radio_station ~= "" then
        local rs = PREVIEW_RADIO_SLOT[string.lower(v.radio_station)]
        if rs ~= nil then
            large = rs
        end
    end
    if large == 0 then
        if eff_runner then
            large = 14 -- LarpCity runner badge
        elseif eff_icon == 5 then
            local rg = string.lower(tostring(v.region or ""))
            if string.find(rg, "key", 1, true) ~= nil then
                large = 9
            elseif string.find(rg, "grass", 1, true) ~= nil or string.find(rg, "swamp", 1, true) ~= nil then
                large = 10
            elseif string.find(rg, "gellhorn", 1, true) ~= nil or string.find(rg, "port", 1, true) ~= nil then
                large = 11
            elseif string.find(rg, "ambrosia", 1, true) ~= nil then
                large = 12
            elseif string.find(rg, "kalaga", 1, true) ~= nil or string.find(rg, "north", 1, true) ~= nil then
                large = 13
            else
                large = 8 -- Vice City postcard
            end
        else
            large = math.clamp(eff_icon, 1, 4) - 1
        end
    end
    local small: number? = nil
    if cfg.show_character_icon and v.online and not v.initial_loading and not v.loading then
        local cset = PREVIEW_CHAR_SLOTS[math.clamp(cfg.character_icon_style, 1, #PREVIEW_CHAR_SLOTS)] or PREVIEW_CHAR_SLOTS[1]
        if v.together and not cfg.solo_character_icon then
            small = cset[3]
        elseif v.protagonist == "Jason" then
            small = cset[1]
        elseif v.protagonist == "Lucia" then
            small = cset[2]
        end
    end
    return large, small
end

local function prt_ensure_preview_cache()
    if not prt_preview_dirty then
        return
    end
    prt_preview_dirty = false
    local l1, l2 = format_preview()
    prt_prev_l1 = l1
    prt_prev_l2 = string.gsub(l2, " | ", " \226\128\162 ")
    prt_prev_large, prt_prev_small = prt_preview_slots()
    local pv = current_view()
    local demo_listen = (pv :: any).demo_listening_mode == true
    prt_prev_listening = cfg.enabled
        and ((cfg.show_radio and cfg.radio_listening_mode) or demo_listen)
        and type(pv.radio_station) == "string"
        and pv.radio_station ~= ""
end

local function prt_draw_preview_tile(D: any, key: string, slot: number, x: number, y: number, sz: number, tint: { number })
    local uv = PREVIEW_TILE_UVS[slot]
    if uv == nil then
        local col = slot % 8
        local row = math.floor(slot / 8)
        uv = { (col * 80 + 2) / 640, (row * 80 + 2) / 800, (col * 80 + 78) / 640, (row * 80 + 78) / 800 }
    end
    D.image(prt_tex("preview", key, "gta6_discord_rpc_preview"), x, y, sz, sz, tint, uv)
end

local function prt_format_elapsed(secs: number): string
    local s = math.max(0, math.floor(secs))
    local h = math.floor(s / 3600)
    local m = math.floor((s % 3600) / 60)
    local r = s % 60
    if h > 0 then
        return string.format("%d:%02d:%02d", h, m, r)
    end
    return string.format("%02d:%02d", m, r)
end

local function draw_phone_rt_row(D: any, T: { [string]: any }, blur_key: string?, p_key: string?, sw: number, r: PhoneRtRow, y: number, row_h: number, is_sel: boolean, locked: boolean)
    local is_locked_row = locked and r.unlocked ~= true
    local is_danger = r.kind == "danger"
    local cx, cw, rad = 32, 554, 12
    local fill = if is_danger and not is_locked_row
        then (if is_sel then T.card_danger_sel else T.card_danger)
        else (if is_sel then T.card_sel else T.card)

    -- Spaced-out native GTA VI focus outline (2.5 px hollow ring with transparent 3.5 px gap)
    if is_sel then
        local border = if is_danger and not is_locked_row then T.danger else T.border
        if p_key ~= nil then
            D.image(prt_tex("preview", p_key, "gta6_discord_rpc_preview"), cx - 6, y - 6, cw + 12, row_h + 12, border, PREVIEW_RING_UV)
        else
            D.round_rect(cx - 6, y - 6, cw + 12, row_h + 12, rad + 6, border)
            D.round_rect(cx - 3.5, y - 3.5, cw + 7, row_h + 7, rad + 3.5, T.gap)
        end
    end
    prt_draw_card_box(D, T, blur_key, p_key, sw, cx, y, cw, row_h, rad, fill, true)

    local mid_y = y + row_h / 2
    local label_col = if is_locked_row then T.muted
        elseif is_danger then T.danger
        else T.ink
    local label_max_w = if r.kind == "choice" then 265 else 365
    prt_text_mid(D, r.label, cx + 22, mid_y, 24, label_col, label_max_w, false, true)

    local right_x = cx + cw - 22
    if is_locked_row then
        D.shape("lock", right_x - 20, mid_y - 10, 20, 20, T.muted)
        right_x -= 30
    end

    if r.kind == "toggle" then
        prt_pill_switch(D, T, right_x, mid_y, r.toggle_val == true, is_locked_row)
    elseif r.kind == "choice" then
        local arrow_col = if is_locked_row then T.muted elseif is_sel then T.border else T.accent
        local val_col = if is_locked_row then T.muted else T.ink
        local val_txt = r.value_text or ""
        D.shape("chevron_right", right_x - 18, mid_y - 9, 18, 18, arrow_col)
        local tw = D.measure(val_txt, 22, if is_sel then "bold" else "plain")
        local tx = right_x - 24
        prt_text_mid(D, val_txt, tx, mid_y, 22, val_col, 205, true, is_sel)
        D.shape("chevron_left", tx - math.min(tw, 205) - 24, mid_y - 9, 18, 18, arrow_col)
    elseif r.kind == "sub" then
        local chev_col = if is_sel then T.ink else T.muted
        D.shape("chevron_right", right_x - 18, mid_y - 9, 18, 18, chev_col)
        if r.value_text ~= nil and r.value_text ~= "" then
            prt_text_mid(D, r.value_text, right_x - 26, mid_y, 21, if is_sel then T.ink else T.muted, 150, true, is_sel)
        end
    elseif r.value_text ~= nil and r.value_text ~= "" then
        local val_col = if is_locked_row then T.muted elseif is_danger then T.danger else T.accent
        prt_text_mid(D, r.value_text, right_x, mid_y, 21, val_col, 150, true, true)
    end
end

local function prt_draw_footer_card(D: any, T: { [string]: any }, blur_key: string?, p_key: string?, sw: number, cur_row: PhoneRtRow)
    local desc = cur_row.desc or ""
    if desc == "" then
        return
    end
    local pv = cur_row.preview
    local title_col = if cur_row.kind == "danger" then T.danger else T.accent

    -- Compact side-by-side live demo Discord card preview on System -> Test Presence
    if pv == "test_presence" and demo_preset_index > 0 and p_key ~= nil then
        prt_ensure_preview_cache()
        local box_h = 118
        local box_y = 1034 - box_h
        prt_draw_card_box(D, T, blur_key, p_key, sw, 32, box_y, 554, box_h, 13, T.panel, false)
        prt_draw_preview_tile(D, p_key, prt_prev_large, 48, box_y + 18, 82, T.white)
        if prt_prev_small ~= nil then
            prt_draw_preview_tile(D, p_key, prt_prev_small, 102, box_y + 72, 32, T.white)
        end
        prt_text(D, "Test Preview", 148, box_y + 16, 17, T.coral, 240, false, true)
        if cur_row.value_text ~= nil and cur_row.value_text ~= "" then
            prt_text(D, cur_row.value_text, 564, box_y + 16, 17, T.ink, 180, true, true)
        end
        prt_text(D, prt_prev_l1, 148, box_y + 42, 20, T.ink, 418, false, true)
        prt_text(D, prt_prev_l2, 148, box_y + 72, 18, T.muted, 418, false, false)
        return
    end

    local has_strip = (pv == "phone_theme")
        or (p_key ~= nil and (
            ((pv == "char_portrait" or pv == "solo_portrait" or pv == "portrait_badge") and cfg.character_icon_style ~= 6)
            or (pv == "gtavi_icon" and cfg.icon_option ~= 6)
            or pv == "runner_logo"
            or pv == "radio_logos"
        ))
    if not has_strip then
        local _, desc_h = prt_text_wrap(D, desc, 54, 0, 20, T.muted, 510, 3, false, true)
        local box_h = math.max(102, math.ceil(56 + desc_h + 18))
        local box_y = 1034 - box_h
        prt_draw_card_box(D, T, blur_key, p_key, sw, 32, box_y, 554, box_h, 13, T.panel, false)
        prt_text(D, cur_row.label, 54, box_y + 22, 20, title_col, 510, false, true)
        prt_text_wrap(D, desc, 54, box_y + 56, 20, T.muted, 510, 3, false, false)
        return
    end

    local strip_h = if pv == "radio_logos" then 78
        elseif pv == "phone_theme" then 96
        elseif pv == "gtavi_icon" or pv == "runner_logo" then 106
        else 114
    local _, desc_h = prt_text_wrap(D, desc, 54, 0, 19, T.muted, 510, 2, false, true)
    local box_h = math.ceil(56 + strip_h + 12 + desc_h + 18)
    local box_y = 1034 - box_h
    prt_draw_card_box(D, T, blur_key, p_key, sw, 32, box_y, 554, box_h, 13, T.panel, false)
    prt_text(D, cur_row.label, 54, box_y + 20, 20, title_col, 340, false, true)
    if cur_row.value_text ~= nil and cur_row.value_text ~= "" then
        prt_text(D, cur_row.value_text, 564, box_y + 20, 18, T.ink, 190, true, true)
    end

    local sy = box_y + 56
    if pv == "char_portrait" or pv == "solo_portrait" or pv == "portrait_badge" then
        local cset = PREVIEW_CHAR_SLOTS[math.clamp(cfg.character_icon_style, 1, #PREVIEW_CHAR_SLOTS)] or PREVIEW_CHAR_SLOTS[1]
        local sz, gap = 84, 56
        local sx = 54 + (510 - (3 * sz + 2 * gap)) / 2
        local p_labels = PRT_UI.char_labels
        local solo_on = cfg.solo_character_icon
        local badge_on = cfg.show_character_icon
        for i = 1, 3 do
            local tx = sx + (i - 1) * (sz + gap)
            local is_dim = (pv == "portrait_badge" and not badge_on) or (i == 3 and solo_on)
            local is_hi = (pv == "solo_portrait") and ((solo_on and i <= 2) or (not solo_on and i == 3))
            if is_hi then
                D.image(prt_tex("preview", p_key :: string, "gta6_discord_rpc_preview"), tx - 6, sy - 6, sz + 12, sz + 12, T.border, PREVIEW_CIRC_RING_UV)
            end
            prt_draw_preview_tile(D, p_key :: string, cset[i], tx, sy, sz, if is_dim then PRT_UI.dim_28 else T.white)
            local lbl = if i == 3 and solo_on and pv == "solo_portrait" then "Hidden"
                elseif i == 3 and solo_on then "Solo On"
                else p_labels[i]
            prt_text_center(D, lbl, tx + sz / 2, sy + sz + 12, 17, if is_hi then T.ink elseif is_dim then T.muted else T.ink, is_hi)
        end
    elseif pv == "gtavi_icon" then
        if cfg.icon_option == 5 then
            local r_slots = PRT_UI.region_slots
            local r_labels = PRT_UI.region_labels
            local sz, gap = 74, 12
            local sx = 54 + (510 - (6 * sz + 5 * gap)) / 2
            for i = 1, 6 do
                local tx = sx + (i - 1) * (sz + gap)
                prt_draw_preview_tile(D, p_key :: string, r_slots[i], tx, sy, sz, T.white)
                prt_text_center(D, r_labels[i], tx + sz / 2, sy + sz + 12, 16, T.ink, false)
            end
        else
            local i_slots = PRT_UI.icon_slots
            local i_labels = PRT_UI.icon_labels
            local sz, gap = 76, 26
            local sx = 54 + (510 - (5 * sz + 4 * gap)) / 2
            local is_light = (T == PHONE_THEMES[3])
            for i = 1, 5 do
                local tx = sx + (i - 1) * (sz + gap)
                local is_sel = (i == cfg.icon_option)
                if is_sel then
                    D.image(prt_tex("preview", p_key :: string, "gta6_discord_rpc_preview"), tx - 6, sy - 6, sz + 12, sz + 12, T.border, PREVIEW_SQ_RING_UV)
                end
                local tile_tint = if i == 4 and is_light
                    then (if is_sel then T.ink else PRT_UI.light_dim_48)
                    elseif is_sel then T.white
                    else PRT_UI.dim_48
                prt_draw_preview_tile(D, p_key :: string, i_slots[i], tx, sy, sz, tile_tint)
                prt_text_center(D, i_labels[i], tx + sz / 2, sy + sz + 12, 17, if is_sel then T.ink else T.muted, is_sel)
            end
        end
    elseif pv == "runner_logo" then
        local r_slots = PRT_UI.runner_slots
        local r_labels = PRT_UI.runner_labels
        local sz, gap = 76, 38
        local sx = 54 + (510 - (4 * sz + 3 * gap)) / 2
        local on = cfg.show_runner_logo
        local tint = if on then T.white else PRT_UI.dim_34
        local lcol = if on then T.ink else T.muted
        for i = 1, 4 do
            local tx = sx + (i - 1) * (sz + gap)
            prt_draw_preview_tile(D, p_key :: string, r_slots[i], tx, sy, sz, tint)
            prt_text_center(D, r_labels[i], tx + sz / 2, sy + sz + 12, 17, lcol, false)
        end
    elseif pv == "radio_logos" then
        local st_slots = PRT_UI.radio_slots
        local sz, gap = 74, 12
        local sx = 54 + (510 - (6 * sz + 5 * gap)) / 2
        local on = cfg.radio_station_icon
        local tint = if on then T.white else PRT_UI.dim_32
        for i = 1, 6 do
            local tx = sx + (i - 1) * (sz + gap)
            prt_draw_preview_tile(D, p_key :: string, st_slots[i], tx, sy, sz, tint)
        end
    elseif pv == "phone_theme" then
        local cur_theme = math.clamp(math.floor(tonumber(cfg.phone_theme) or 1), 1, #PHONE_THEMES)
        local t_labels = PRT_UI.theme_labels
        local n_th = #PHONE_THEMES
        local tw, th, gap = if n_th >= 6 then 74 else 88, if n_th >= 6 then 58 else 66, if n_th >= 6 then 12 else 15
        local sx = 54 + (510 - (n_th * tw + (n_th - 1) * gap)) / 2
        local rain_thumb, _ = ensure_rain_bg_keys()
        local wp_thumb, wp_tname = ensure_custom_wp_key()
        for i = 1, n_th do
            local tx = sx + (i - 1) * (tw + gap)
            local is_sel = (i == cur_theme)
            local th_t = PHONE_THEMES[i]
            if is_sel then
                if p_key ~= nil then
                    D.image(prt_tex("preview", p_key, "gta6_discord_rpc_preview"), tx - 6, sy - 6, tw + 12, th + 12, T.border, PREVIEW_TH_RING_UV)
                else
                    D.round_rect(tx - 5, sy - 5, tw + 10, th + 10, 8, T.border)
                end
            end
            if i == 1 and rain_thumb ~= nil then
                D.image(prt_tex("rain", rain_thumb, "gta6_discord_rpc_rain"), tx, sy, tw, th, T.white, PRT_UI.rain_thumb_uv)
            elseif i == 6 and wp_thumb ~= nil then
                D.image(prt_tex("wp", wp_thumb, wp_tname), tx, sy, tw, th, T.white, PRT_UI.wp_thumb_uv)
            else
                D.rect(tx, sy, tw, th, th_t.bg)
                D.rect(tx, sy, tw, 16, th_t.top_fade)
            end
            D.rect(tx + 7, sy + 8, math.floor(tw * 0.42), 4, th_t.accent)
            D.rect(tx + 7, sy + 19, tw - 14, 13, th_t.card_sel)
            D.rect(tx + 7, sy + 36, tw - 14, 13, th_t.card)
            prt_text_center(D, t_labels[i] or PHONE_THEME_NAMES[i], tx + tw / 2, sy + th + 12, 15, if is_sel then T.ink else T.muted, is_sel)
        end
    end

    prt_text_wrap(D, desc, 54, sy + strip_h + 12, 19, T.muted, 510, 2, false, false)
end

local function draw_phone_rt_page(D: any, dt: number)
    local w = D.width()
    local T = active_phone_theme()
    local blur_key: string? = nil
    if T.kind == "rain" then
        local rain_key, b_key = ensure_rain_bg_keys()
        blur_key = b_key
        if rain_key ~= nil then
            D.image(prt_tex("rain", rain_key, "gta6_discord_rpc_rain"), 0, 0, w, 1080, T.white)
        else
            D.rect(0, 0, w, 1080, T.bg)
            D.shape("fade_down", 0, 0, w, 160, T.top_fade)
        end
    elseif T.kind == "photo" then
        local wp_key, wp_tname = ensure_custom_wp_key()
        if wp_key ~= nil then
            D.image(prt_tex("wp", wp_key, wp_tname), 0, 0, w, 1080, T.white)
            D.rect(0, 0, w, 1080, PRT_UI.photo_scrim)
            D.shape("fade_down", 0, 0, w, 180, T.top_fade)
        else
            local rain_key, b_key = ensure_rain_bg_keys()
            blur_key = b_key
            if rain_key ~= nil then
                D.image(prt_tex("rain", rain_key, "gta6_discord_rpc_rain"), 0, 0, w, 1080, T.white)
            else
                D.rect(0, 0, w, 1080, T.bg)
            end
            D.shape("fade_down", 0, 0, w, 175, T.top_fade)
        end
    elseif T.kind == "backdrop" then
        D.backdrop(0, 0, w, 1080)
        D.rect(0, 0, w, 1080, T.bg)
        D.shape("fade_down", 0, 0, w, 175, T.top_fade)
    else
        D.rect(0, 0, w, 1080, T.bg)
        D.shape("fade_down", 0, 0, w, 160, T.top_fade)
    end

    local logo_key = ensure_rpc_logo_key()
    local p_key = ensure_preview_atlas_key()
    local sub_txt = prt_page_subtitle(phone_rt_mode)
    if phone_rt_mode == "home" then
        prt_text(D, "Discord RPC", 32, 32, 34, T.ink, 445, false, true)
        local st_label = if not cfg.enabled then "Paused"
            elseif demo_preset_index > 0 then ("Test Mode \226\128\162 " .. (DEMO_PRESETS[demo_preset_index].short or "Demo"))
            else ("Live \226\128\162 " .. active_preset_label())
        local st_col = if not cfg.enabled then T.muted
            elseif demo_preset_index > 0 then T.coral
            else T.green
        prt_text(D, st_label, 32, 72, 22, st_col, 445, false, false)
        if logo_key ~= nil then
            D.image(prt_tex("logo", logo_key, "gta6_discord_rpc_logo"), 518, 26, 68, 68, T.white)
        end
    else
        D.shape("chevron_left", 24, 37, 24, 24, T.muted)
        prt_text(D, PHONE_RT_PAGE_TITLES[phone_rt_mode] or "Settings", 56, 32, 32, T.ink, 445, false, true)
        local sub_col = if active_preset ~= "default" and phone_rt_mode ~= "app" and phone_rt_mode ~= "phone" and phone_rt_mode ~= "report" then T.coral else T.muted
        prt_text(D, sub_txt, 56, 72, 21, sub_col, 445, false, false)
        if logo_key ~= nil then
            D.image(prt_tex("logo", logo_key, "gta6_discord_rpc_logo"), 528, 30, 58, 58, T.white)
        end
    end

    local rows = get_phone_rt_rows(phone_rt_mode)
    local count = #rows
    if count > 0 then
        phone_rt_row = math.clamp(phone_rt_row, 1, count)
    end
    local locked = active_preset ~= "default"

    if phone_rt_mode == "home" then
        -- Keep full-sized native cards and smoothly scroll when selecting the bottom row
        local target_sy = if phone_rt_row >= 9 then 84.0 else 0.0
        local lerp_k = math.min(1.0, math.max(0.0, dt) * 16.0)
        phone_rt_home_scroll += (target_sy - phone_rt_home_scroll) * lerp_k
        if math.abs(target_sy - phone_rt_home_scroll) < 0.5 then
            phone_rt_home_scroll = target_sy
        end
        local sy = math.floor(phone_rt_home_scroll + 0.5)
        D.clip({ 0, 108, w, 972 })

        -- Refresh cached preview text/slots only when telemetry or config changes
        prt_ensure_preview_cache()

        -- Frosted Discord Rich Presence live card with real artwork, character portrait badge & elapsed timer
        prt_draw_card_box(D, T, blur_key, p_key, w, 32, 118 - sy, 554, 116, 13, T.panel, false)
        local tx = 54
        local tw = 510
        if p_key ~= nil then
            prt_draw_preview_tile(D, p_key, prt_prev_large, 48, 134 - sy, 82, T.white)
            if prt_prev_small ~= nil then
                prt_draw_preview_tile(D, p_key, prt_prev_small, 102, 188 - sy, 32, T.white)
            end
            tx = 148
            tw = 420
        end
        local card_hdr = if not cfg.enabled then "Discord RPC Paused"
            elseif prt_prev_listening then "Listening on Discord"
            elseif demo_preset_index > 0 then "Test Presence Active"
            else "Playing Grand Theft Auto VI"
        local card_hdr_col = if not cfg.enabled then T.muted
            elseif prt_prev_listening then T.green
            elseif demo_preset_index > 0 then T.coral
            else T.hdr_accent
        prt_text(D, card_hdr, tx, 130 - sy, 16, card_hdr_col, tw, false, true)
        prt_text(D, prt_prev_l1, tx, 152 - sy, 21, T.ink, tw, false, true)
        prt_text(D, prt_prev_l2, tx, 180 - sy, 18, T.muted, tw, false, false)
        if cfg.enabled and cfg.show_elapsed then
            local cur_sec = math.max(0, math.floor(uptime_s))
            if cur_sec ~= prt_prev_elapsed_sec then
                prt_prev_elapsed_sec = cur_sec
                prt_prev_elapsed_str = prt_format_elapsed(cur_sec)
            end
            D.shape("circle", tx, 209 - sy, 8, 8, T.green)
            prt_text_mid(D, prt_prev_elapsed_str, tx + 15, 213 - sy, 16, T.green, tw - 20, false, true)
        end

        -- Section 1: Quick Controls (Rows 1-2; full 64 px height, 14 px vertical gap)
        prt_text(D, "Quick Controls", 32, 250 - sy, 23, T.ink, 360, false, true)
        for i = 1, math.min(2, count) do
            draw_phone_rt_row(D, T, blur_key, p_key, w, rows[i], 286 + (i - 1) * 78 - sy, 64, i == phone_rt_row, locked)
        end

        -- Section 2: Settings (Rows 3-9; full 70 px height, 14 px vertical gap)
        prt_text(D, "Settings", 32, 456 - sy, 23, T.ink, 360, false, true)
        for i = 3, count do
            draw_phone_rt_row(D, T, blur_key, p_key, w, rows[i], 492 + (i - 3) * 84 - sy, 70, i == phone_rt_row, locked)
        end
        D.clip(nil)
    elseif phone_rt_mode == "app" then
        prt_text(D, "General & Updates", 32, 120, 23, T.ink, 360, false, true)
        for i = 1, math.min(6, count) do
            draw_phone_rt_row(D, T, blur_key, p_key, w, rows[i], 152 + (i - 1) * 74, 62, i == phone_rt_row, locked)
        end
        if count > 6 then
            prt_text(D, "Danger Zone", 32, 610, 23, T.danger, 360, false, true)
            for i = 7, count do
                draw_phone_rt_row(D, T, blur_key, p_key, w, rows[i], 642 + (i - 7) * 74, 62, i == phone_rt_row, locked)
            end
        end
    else
        local list_top = 132
        if locked and phone_rt_mode ~= "phone" and phone_rt_mode ~= "report" and phone_rt_mode ~= "custom_img" then
            prt_draw_card_box(D, T, blur_key, p_key, w, 32, 122, 554, 52, 12, T.panel, true)
            D.shape("lock", 54, 138, 20, 20, T.coral)
            prt_text_mid(D, "Locked by " .. active_preset_label() .. " \226\128\162 switch Preset to Default", 84, 148, 19, T.coral, 480, false, false)
            list_top = 194
        end
        local row_h = if count >= 7 then 68 else 78
        local row_step = if count >= 7 then 80 else 94
        for i = 1, count do
            draw_phone_rt_row(D, T, blur_key, p_key, w, rows[i], list_top + (i - 1) * row_step, row_h, i == phone_rt_row, locked)
        end
    end

    if phone_rt_mode ~= "home" then
        local cur_row = rows[phone_rt_row]
        if cur_row ~= nil then
            prt_draw_footer_card(D, T, blur_key, p_key, w, cur_row)
        end
    end
end

local function render_phone_rt(dt: number)
    if UIKitDraw == nil then
        close_phone_app(true)
        return
    end
    local e = phone_rt_get_handset()
    if e == nil and phone_rt_entity == nil and phone_rt_age < 1.0 then
        return
    end
    if e == nil or (phone_rt_entity ~= nil and phone_rt_entity ~= e) then
        if not phone_rt_attached and not phone_rt_err_logged then
            phone_rt_err_logged = true
            vise.log("discord_rpc: phone RT handset missing before attach (age=" .. string.format("%.2f", phone_rt_age) .. ")")
        end
        close_phone_app(false)
        return
    end
    if phone_rt_id == nil then
        local ok_a, id = pcall(vise.native.call, "GRAPHICS::_ALLOCATE_RENDER_TARGET", "i32,i32,i32,b->i32", PHONE_RT_W, PHONE_RT_H, 28, false)
        if not ok_a or type(id) ~= "number" or id <= 0 then
            if not phone_rt_err_logged then
                phone_rt_err_logged = true
                vise.log("discord_rpc: phone RT allocation failed")
            end
            close_phone_app(true)
            return
        end
        phone_rt_id = id
        phone_rt_entity = e
    end
    if phone_rt_warm >= 3 then
        if not phone_rt_attached then
            local orig = phone_rt_get_id(e)
            if type(orig) ~= "number" or orig <= 0 or orig == phone_rt_id then
                if not phone_rt_err_logged then
                    phone_rt_err_logged = true
                    vise.log("discord_rpc: invalid original phone display RT (" .. tostring(orig) .. ")")
                end
                close_phone_app(true)
                return
            end
            phone_rt_original = orig
            phone_rt_attached = true
            phone_rt_put_id(e, phone_rt_id :: number)
        else
            local current = phone_rt_get_id(e)
            if current == phone_rt_id then
                phone_rt_confirmed = true
            elseif phone_rt_confirmed then
                -- Game switched away from our display (e.g. incoming story call)
                close_phone_app(false)
                return
            end
        end
    end

    -- Returns default HUD RT ID (0 on 1.0.2.1)
    local ok_def, default_rt = pcall(vise.native.call, "HUD::GET_DEFAULT_SCRIPT_RENDERTARGET_RENDER_ID", "->i32") -- vise-validate: ignore
    if not ok_def or type(default_rt) ~= "number" or default_rt < 0 or default_rt == phone_rt_id then
        if not phone_rt_err_logged then
            phone_rt_err_logged = true
            vise.log("discord_rpc: phone RT invalid default_rt (" .. tostring(default_rt) .. ")")
        end
        close_phone_app(true)
        return
    end
    UIKitDraw.begin_frame(dt)
    if UIKitDraw.backend() ~= "game" then
        UIKitDraw.end_frame()
        if not phone_rt_err_logged then
            phone_rt_err_logged = true
            vise.log("discord_rpc: phone RT requires ui_kit_draw game backend (got " .. tostring(UIKitDraw.backend()) .. ")")
        end
        close_phone_app(true)
        return
    end
    local old_w, old_h = UIKitDraw.width(), UIKitDraw.height()
    UIKitDraw.set_screen(PHONE_RT_W, PHONE_RT_H)
    phone_rt_reset = default_rt
    local ok_draw, err_draw = pcall(function()
        phone_rt_select(phone_rt_id :: number)
        draw_phone_rt_page(UIKitDraw, dt)
    end)
    UIKitDraw.clip(nil)
    UIKitDraw.set_screen(old_w, old_h)
    phone_rt_select(default_rt)
    phone_rt_reset = nil
    UIKitDraw.end_frame()
    if not ok_draw then
        if not phone_rt_err_logged then
            phone_rt_err_logged = true
            vise.log("discord_rpc: phone RT draw error: " .. tostring(err_draw))
        end
        close_phone_app(true)
        return
    end
    phone_rt_warm += 1
end

local function ensure_phone_app_registered()
    if not cfg.show_phone_app then
        if phone_app_tile_id ~= nil or phone_app_overlay_active or phone_rt_active or phone_rt_id ~= nil then
            teardown_phone_app()
        end
        return
    end
    if not live.online or live.initial_loading or live.loading then
        return
    end
    if UIKitDraw == nil then
        if not phone_app_diag_logged then
            phone_app_diag_logged = true
            vise.log("discord_rpc: phone app disabled (ui_kit_draw missing; install full VISE v1.0.0+)")
        end
        return
    end
    local gui = (vise :: any).gameui
    local phone = if type(gui) == "table" then gui.phone else nil
    if type(phone) ~= "table" or type(phone.app_add) ~= "function" then
        if not phone_app_diag_logged then
            phone_app_diag_logged = true
            vise.log("discord_rpc: phone app disabled (vise.gameui.phone.app_add unavailable; update VISE to v1.0.0+)")
        end
        return
    end
    if phone_app_tile_id == nil then
        -- Stagger registration 350ms past script load so PNG decode + Story Flow scan don't stack on Tick 1
        if uptime_s < 0.35 or uptime_s < phone_app_add_next_try_s then
            return
        end
        phone_app_add_next_try_s = uptime_s + 1.0
        local logo_key = ensure_rpc_logo_key()
        local used_fallback = (logo_key == nil)
        local icon_key = if logo_key ~= nil then logo_key else PHONE_FALLBACK_ICON_KEY
        local ok_add, tid, add_err = pcall(phone.app_add, "discord_rpc", "Discord RPC", icon_key)
        if (not ok_add or type(tid) ~= "number") and not used_fallback then
            -- If custom picture override is unavailable on this runner, fall back to stock icon so the tile still lands
            used_fallback = true
            ok_add, tid, add_err = pcall(phone.app_add, "discord_rpc", "Discord RPC", PHONE_FALLBACK_ICON_KEY)
        end
        if ok_add and type(tid) == "number" then
            phone_app_tile_id = tid
            phone_app_using_fallback_icon = used_fallback
            phone_app_add_err_logged = ""
            local extra = if used_fallback and rpc_logo_last_err ~= ""
                then " [logo fallback: " .. rpc_logo_last_err .. "]"
                elseif used_fallback then " [stock icon fallback]"
                else " [custom icon]"
            vise.log("discord_rpc: phone app registered (tile=" .. tostring(tid) .. extra .. ")")
        else
            local err_msg = if not ok_add then tostring(tid) else tostring(add_err or "unknown")
            if err_msg ~= phone_app_add_err_logged then
                phone_app_add_err_logged = err_msg
                vise.log("discord_rpc: phone.app_add pending (" .. err_msg .. ")")
            end
        end
    elseif phone_app_using_fallback_icon and rpc_logo_attempts < 3 then
        local upgraded = ensure_rpc_logo_key()
        if upgraded ~= nil then
            local ok_up, tid_up = pcall(phone.app_add, "discord_rpc", "Discord RPC", upgraded)
            if ok_up and type(tid_up) == "number" then
                phone_app_tile_id = tid_up
                phone_app_using_fallback_icon = false
                vise.log("discord_rpc: phone app icon upgraded to custom logo")
            else
                phone_app_using_fallback_icon = false
            end
        end
    end
end

local function tick_phone_app_rt(safe_dt: number)
    ensure_phone_app_registered()
    if pending_wp_snap then
        pending_wp_snap = false
        capture_custom_phone_wallpaper()
    end
    if pending_rpc_snap_slot ~= "" then
        local snap_slot = pending_rpc_snap_slot
        pending_rpc_snap_slot = ""
        capture_custom_rpc_image(snap_slot)
    end
    if hide_confirm_s > 0.0 then
        hide_confirm_s = math.max(0.0, hide_confirm_s - safe_dt)
        if hide_confirm_s == 0.0 then
            phone_rt_rows_dirty = true
        end
    end
    if report_confirm_s > 0.0 then
        report_confirm_s = math.max(0.0, report_confirm_s - safe_dt)
        if report_confirm_s == 0.0 then
            report_confirm_cat = ""
            phone_rt_rows_dirty = true
        end
    end
    if phone_rt_closing then
        if vise.native.available() then
            pcall(phone_rt_clean, false)
        end
    end
    if phone_app_block_grace_s > 0.0 then
        phone_app_block_grace_s = math.max(0.0, phone_app_block_grace_s - safe_dt)
        phone_app_block_max_s = math.max(0.0, phone_app_block_max_s - safe_dt)
        if phone_app_block_max_s > 0.0 and any_phone_close_input_held() then
            phone_app_block_grace_s = math.max(phone_app_block_grace_s, 0.08)
        end
        if phone_app_block_grace_s > 0.0 then
            debounce_phone_close_controls()
            block_phone_app_controls()
        else
            set_phone_app_overlay(false, true)
            enable_all_phone_blocked_controls()
        end
    end
    if phone_app_tile_id == nil then
        return
    end
    local gui = (vise :: any).gameui
    local phone = if type(gui) == "table" then gui.phone else nil
    local api_open: boolean? = nil
    if type(phone) == "table" and type(phone.is_open) == "function" then
        local ok_o, is_o = pcall(phone.is_open)
        if ok_o and type(is_o) == "boolean" then
            api_open = is_o
        end
    end
    -- Never gate app_poll on phone.is_open() (after hot-reload or home-page rebuilds, is_open()
    -- can lag behind the live handset). Only close an active app when BOTH is_open() is false
    -- AND the 3D handset entity is gone (after initial attach settle).
    if phone_rt_active and api_open == false and phone_rt_age > 0.35 and phone_rt_get_handset() == nil then
        close_phone_app(true)
        return
    end
    if not phone_rt_active and not phone_rt_closing and phone_app_block_grace_s <= 0.0 and type(phone) == "table" and type(phone.app_poll) == "function" then
        local ok_pl, clicks, poll_err = pcall(phone.app_poll, phone_app_tile_id)
        if ok_pl and poll_err == "not_found" then
            vise.log("discord_rpc: phone tile lost (not_found), re-registering")
            phone_app_tile_id = nil
        elseif ok_pl and type(clicks) == "number" and clicks > 0 then
            vise.log("discord_rpc: phone app open click (tile=" .. tostring(phone_app_tile_id) .. ", handset=" .. tostring(phone_rt_get_handset() ~= nil) .. ")")
            phone_rt_active = true
            phone_rt_age = 0.0
            phone_rt_warm = 0
            phone_rt_mode = "home"
            phone_rt_row = 1
            phone_rt_scroll = 0
            phone_rt_home_row = 1
            phone_rt_home_scroll = 0
            phone_rt_open_settle = true
            phone_rt_err_logged = false
            phone_rt_rows_dirty = true
            prt_preview_dirty = true
            table.clear(phone_nav_held)
            table.clear(phone_nav_next)
            table.clear(phone_nav_pressed)
            phone_nav_last_kb = false
            if vise.input ~= nil and type(vise.input.is_down) == "function" then
                local ok_e1, d_e1 = pcall(vise.input.is_down, "ENTER")
                local ok_e2, d_e2 = pcall(vise.input.is_down, "RETURN")
                if (ok_e1 and d_e1 == true) or (ok_e2 and d_e2 == true) then
                    phone_nav_last_kb = true
                end
            end
            set_phone_app_overlay(true, true)
            block_phone_app_controls()
            render_phone_rt(safe_dt)
            return
        end
    end
    if phone_rt_active then
        phone_rt_age += safe_dt
        -- Re-enable ONLY the 18 nav hashes for this brief read so PAD::IS_CONTROL_PRESSED
        -- sees the controller even when disabled on the previous tick, then immediately
        -- disable all gameplay + hidden phone menu controls before returning to GTA VI.
        enable_phone_nav_controls()
        sample_phone_nav(safe_dt)
        if phone_rt_open_settle then
            if not phone_action_is_down("accept") then
                phone_rt_open_settle = false
                table.clear(phone_nav_pressed)
            end
        elseif phone_rt_attached and phone_rt_age > 0.18 then
            handle_phone_rt_input()
        end
        if phone_rt_active or phone_app_block_grace_s > 0.0 then
            block_phone_app_controls()
        end
        if phone_rt_active then
            render_phone_rt(safe_dt)
        end
    end
end

return {
    tick = tick_phone_app_rt,
    refresh = refresh_phone_app_rows,
    invalidate_preview = invalidate_prt_preview,
    teardown = teardown_phone_app,
    release_assets = release_phone_rt_assets,
    close = close_phone_app,
    is_active = function(): boolean
        return phone_rt_active
    end,
    is_busy = function(): boolean
        return phone_rt_active or phone_rt_closing
    end,
}
end)()

-- 3D smartphone app render-target tick
vise.on_tick(function(dt: number)
    local safe_dt = ViseHelpers.safe_dt(dt, 0.25)
    if live.online and not live.initial_loading and not live.loading then
        PhoneAppRT.tick(safe_dt)
    elseif PhoneAppRT.is_busy() then
        PhoneAppRT.close(true)
    end
end)

sync_native_ui = function()
    PhoneAppRT.refresh()
end

invalidate_phone_preview = function()
    PhoneAppRT.invalidate_preview()
end

vise.on_unload(function(reason: string)
    if reason ~= "shutdown" then
        PhoneAppRT.teardown()
    end
    PhoneAppRT.release_assets()
    local v_any = vise :: any
    if rpc_logo_pic_key ~= nil and type(v_any.gameui) == "table" and type(v_any.gameui.picture_release) == "function" then
        pcall(v_any.gameui.picture_release, rpc_logo_pic_key)
    end
    rpc_logo_pic_key = nil
    local exports_api = v_any.exports
    if type(exports_api) == "table" and type(exports_api.revoke) == "function" then
        for i = 1, #PROVIDED_EXPORTS do
            pcall(exports_api.revoke, PROVIDED_EXPORTS[i])
        end
    end
    local events_api = v_any.events
    if type(events_api) == "table" and type(events_api.off) == "function" then
        for i = 1, #event_tokens do
            pcall(events_api.off, event_tokens[i])
        end
    end
    event_tokens = {}
    live.active = false
    pcall(write_live_snapshot)
    vise.log("discord_rpc: unloaded (" .. tostring(reason) .. ")")
end)

vise.log("discord_rpc: loaded (exporting to scripts/.data/discord_rpc.json)")
