--!strict
-- Offline VISE Luau unit tests for GTA VI Discord Rich Presence (`vise-manage test`)

local T = require("vise_test")

T.test("exports Mod-to-Mod Rich Presence API and manages activity lifecycle", function()
    T.equal(vise.exports.has("discord_rpc.set_activity"), true)
    T.equal(vise.exports.has("discord_rpc.clear_activity"), true)
    T.equal(vise.exports.has("discord_rpc.get_state"), true)

    local ok = vise.exports.call("discord_rpc.set_activity", {
        source = "test_mod",
        activity = "On Patrol",
        state = "Code 3",
        priority = 10,
        ttl_sec = 30,
    })
    T.equal(ok, true)

    local st = vise.exports.call("discord_rpc.get_state")
    T.equal(type(st), "table")
    T.equal(type(st.enabled), "boolean")

    local cleared = vise.exports.call("discord_rpc.clear_activity", "test_mod")
    T.equal(cleared, true)
end)

T.test("persists settings in a single consolidated cfg table", function()
    local cfg = vise.storage.get("cfg")
    if cfg ~= nil then
        T.equal(type(cfg), "table")
        T.equal(type(cfg.enabled), "boolean")
    end
end)

T.test("handles vise.save.new_game lifecycle event cleanly", function()
    vise.events.emit("vise.save.new_game")
    T.wait(100)
    local st = vise.exports.call("discord_rpc.get_state")
    T.equal(st.active_mission, "")
    T.equal(st.story_chapter, 0)
end)
