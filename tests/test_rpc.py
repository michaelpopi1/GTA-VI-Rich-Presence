import json
import os
import pathlib
import re
import socket
import sys
import tempfile
import time
import unittest
from typing import Optional

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))
import gta6_rpc as rpc  # noqa: E402


class TestDataIntegrity(unittest.TestCase):
    def test_static_json_files_valid(self) -> None:
        for rel in (
            "config.json",
            "places.json",
            "map_regions.json",
            "vehicles.json",
            "radio_tracks.json",
            "hotfix.json",
            "vise.mod.json",
        ):
            p = REPO_ROOT / rel
            self.assertTrue(p.is_file(), f"Missing {rel}")
            data = json.loads(p.read_text(encoding="utf-8-sig"))
            self.assertIsNotNone(data)

    def test_vise_mod_manifest_contract(self) -> None:
        """Validate vise.mod.json against VISE core/include/vise/mod_package.hpp rules."""
        manifest_path = REPO_ROOT / "vise.mod.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest.get("schema"), "vise.mod.v1")
        mod_id = manifest.get("id", "")
        self.assertTrue(1 <= len(mod_id) <= 64)
        self.assertRegex(mod_id, r"^[a-z0-9_-]+$")
        entry = manifest.get("entry", "")
        self.assertEqual(entry, "scripts/discord_rpc.luau")
        entry_path = REPO_ROOT / entry
        self.assertTrue(entry_path.is_file() and not entry_path.is_symlink())
        self.assertIsInstance(manifest.get("load_order", 0), int)


class TestActivityFormatting(unittest.TestCase):
    def setUp(self) -> None:
        self.disp = dict(rpc.DEFAULT_CONFIG["display"])
        self.assets = dict(rpc.DEFAULT_CONFIG["assets"])

    def test_addon_vehicle_categories(self) -> None:
        cases = [
            ("Sports", "Porsche 911 GT3", "Driving a Porsche 911 GT3"),
            ("Boats", "Oceanic Cruiser", "Boating in an Oceanic Cruiser"),
            ("Helicopters", "Bell 407", "Flying a Bell 407"),
            ("Motorcycles", "Ducati V4", "Riding a Ducati V4"),
            ("Cycles", "BMX Pro", "Cycling on a BMX Pro"),
        ]
        for cat, name, expected in cases:
            live = {
                "online": True,
                "in_vehicle": True,
                "vehicle_model": "0xDEADBEEF12345678",
                "vehicle_addon_name": name,
                "vehicle_addon_category": cat,
                "activity": "Driving",
                "region": "Ocean Beach",
                "protagonist": "Lucia",
            }
            act = rpc.build_activity(self.disp, self.assets, live, {}, None, 1000, vehicles={"0x1111": ("Banshee", "Driving")})
            self.assertIsNotNone(act)
            self.assertTrue(act["details"].startswith(expected), f"{cat}: got {act['details']}")

    def test_phone_ringing_call_and_custom_vise_app(self) -> None:
        ring = rpc.build_activity(
            self.disp,
            self.assets,
            {"online": True, "phone_ringing": True, "on_call": False, "region": "Bayside", "protagonist": "Jason"},
            {},
            None,
            1000,
        )
        self.assertEqual(ring["details"], "Incoming Call in Bayside")

        call = rpc.build_activity(
            self.disp,
            self.assets,
            {"online": True, "phone_ringing": False, "on_call": True, "region": "Bayside", "protagonist": "Jason"},
            {},
            None,
            1000,
        )
        self.assertEqual(call["details"], "On a Phone Call in Bayside")

        app = rpc.build_activity(
            self.disp,
            self.assets,
            {"online": True, "phone_open": True, "phone_app": "Leonida Exchange", "region": "Vice Beach", "protagonist": "Lucia"},
            {},
            None,
            1000,
        )
        self.assertEqual(app["details"], "Using Leonida Exchange in Vice Beach")

    def test_money_last_balanced_and_visible_when_paused(self) -> None:
        cfg = dict(self.disp, show_money=True, show_chapter=True, show_mission=True, show_character_icon=True)
        assets = {"character_images": {"jason": "char_jason"}}
        # Short Line 1 + crowded Line 2 -> money tucks onto the end of Line 1 (never first, zero truncation)
        act = rpc.build_activity(
            cfg,
            assets,
            {"online": True, "activity": "On Foot", "protagonist": "Jason", "region": "Bayside", "story_chapter": 3, "money": 70074},
            {"mission": "Welcome to Vice City"},
            None,
            1000,
        )
        self.assertIsNotNone(act)
        assert act is not None
        self.assertEqual(act["details"], "Exploring Bayside • $70,074")
        self.assertEqual(act["state"], "Ch. 3 • Welcome to Vice City")
        self.assertIn("$70,074", act["assets"]["small_text"])

        # Short Line 2 -> money stays at the end of Line 2
        cfg_no_ch = dict(self.disp, show_money=True, show_chapter=False, show_mission=True)
        act_l2 = rpc.build_activity(
            cfg_no_ch,
            assets,
            {"online": True, "activity": "On Foot", "protagonist": "Jason", "region": "Bayside", "money": 70074},
            {"mission": "Welcome to Vice City"},
            None,
            1000,
        )
        self.assertIsNotNone(act_l2)
        assert act_l2 is not None
        self.assertEqual(act_l2["details"], "Exploring Bayside")
        self.assertEqual(act_l2["state"], "Welcome to Vice City • $70,074")

        # Paused ("In Menu") -> money stays visible!
        act_paused = rpc.build_activity(
            cfg,
            assets,
            {"online": True, "paused": True, "protagonist": "Jason", "region": "Bayside", "story_chapter": 3, "money": 70074},
            {"mission": "Welcome to Vice City"},
            None,
            1000,
        )
        self.assertIsNotNone(act_paused)
        assert act_paused is not None
        self.assertEqual(act_paused["details"], "In Menu • $70,074")
        self.assertEqual(act_paused["state"], "Ch. 3 • Welcome to Vice City")

        # Chapter stays full length when shown by itself
        cfg_only_ch = dict(self.disp, show_money=False, show_chapter=True, show_mission=False)
        act_ch = rpc.build_activity(
            cfg_only_ch,
            {},
            {"online": True, "protagonist": "Jason", "region": "Vice City", "story_chapter": 3},
            {},
            None,
            1000,
        )
        self.assertIsNotNone(act_ch)
        assert act_ch is not None
        self.assertEqual(act_ch["state"], "Chapter 3")

    def test_mod_to_mod_api_overrides_and_guards(self) -> None:
        act_mod = rpc.build_activity(
            self.disp,
            self.assets,
            {"online": True, "mod_activity": "Street Racing", "mod_state": "Lap 2 / 3", "region": "Vice Beach", "protagonist": "Lucia"},
            {},
            None,
            1000,
        )
        self.assertEqual(act_mod["details"], "Street Racing in Vice Beach")
        self.assertIn("Lap 2 / 3", act_mod.get("state", ""))

        det_mod = rpc.build_activity(
            self.disp,
            self.assets,
            {"online": True, "mod_details": "Vice PD Dispatch", "mod_state": "Code 3", "region": "Vice Beach", "protagonist": "Jason"},
            {},
            None,
            1000,
        )
        self.assertEqual(det_mod["details"], "Vice PD Dispatch")
        self.assertIn("Code 3", det_mod.get("state", ""))

        paused = rpc.build_activity(
            self.disp,
            self.assets,
            {"online": True, "paused": True, "mod_details": "Vice PD Dispatch", "mod_state": "Code 3", "region": "Vice Beach"},
            {},
            None,
            1000,
        )
        self.assertEqual(paused["details"], "In Menu")
        self.assertNotIn("Code 3", paused.get("state", ""))

        demo = rpc.build_activity(
            self.disp,
            self.assets,
            {"online": True, "demo": True, "activity": "Exploring", "mod_details": "Vice PD Dispatch", "region": "Vice Beach"},
            {},
            None,
            1000,
        )
        self.assertEqual(demo["details"], "Exploring Vice Beach")

    def test_custom_radio_music_mod_listening_card(self) -> None:
        disp = dict(self.disp, radio_listening_mode=True, show_song_button=True)
        live = {
            "online": True,
            "region": "Vice Beach",
            "protagonist": "Lucia",
            "mod_song": "Midnight City",
            "mod_artist": "M83",
            "mod_station": "AuxVI Spotify",
            "mod_song_elapsed": 30.0,
            "mod_song_duration": 240.0,
            "mod_song_url": "https://open.spotify.com/track/1eyzqe2QqGZUmfcPZtrIyt",
        }
        act = rpc.build_activity(disp, self.assets, live, {}, None, 1000, buttons_cfg=[{"label": "Mod", "url": "https://github.com/michaelpopi1/GTA-VI-Rich-Presence"}])
        self.assertEqual(act["type"], 2)
        self.assertEqual(act["details"], "Midnight City")
        self.assertEqual(act["state"], "M83")
        self.assertEqual(act["assets"]["large_text"], "AuxVI Spotify")
        self.assertIn("end", act["timestamps"])
        self.assertTrue(any(b["url"] == live["mod_song_url"] for b in act["buttons"]))

    def test_live_vise_passenger_and_cutscene_detection(self) -> None:
        pax = rpc.build_activity(
            self.disp,
            self.assets,
            {"online": True, "in_vehicle": True, "is_passenger": True, "vehicle_model": "0x1111", "region": "Ocean Beach", "protagonist": "Lucia"},
            {},
            None,
            1000,
            vehicles={"0x1111": ("Banshee", "Driving")},
        )
        self.assertEqual(pax["details"], "Riding in Ocean Beach")

        cut = rpc.build_activity(
            self.disp,
            self.assets,
            {"online": True, "in_cutscene": True, "region": "Ocean Beach", "protagonist": "Jason"},
            {},
            None,
            1000,
        )
        self.assertEqual(cut["details"], "In a Cutscene")

    def test_live_race_detection_and_line1_formatting(self) -> None:
        # Vehicle race with vehicle name + region (beats in_mission when race flips mission flag)
        race_car = rpc.build_activity(
            self.disp,
            self.assets,
            {
                "online": True,
                "in_vehicle": True,
                "in_race": True,
                "in_mission": True,
                "vehicle_model": "0x1111",
                "region": "Vice City",
                "protagonist": "Jason",
            },
            {},
            None,
            1000,
            vehicles={"0X1111": ("Banshee", "Driving")},
        )
        self.assertIsNotNone(race_car)
        assert race_car is not None
        self.assertEqual(race_car["details"], "Racing a Banshee in Vice City")

        # Long vehicle name moves region cleanly to Line 2 instead of truncating Line 1
        race_long = rpc.build_activity(
            self.disp,
            self.assets,
            {
                "online": True,
                "in_vehicle": True,
                "in_race": True,
                "vehicle_model": "0x2222",
                "region": "Port Gellhorn",
                "protagonist": "Lucia",
            },
            {},
            None,
            1000,
            vehicles={"0X2222": ("Grotti Turismo Classic", "Driving")},
        )
        self.assertIsNotNone(race_long)
        assert race_long is not None
        self.assertEqual(race_long["details"], "Racing a Grotti Turismo Classic")
        self.assertIn("Port Gellhorn", race_long.get("state", ""))

        # Vehicle display disabled -> "Racing in <Region>"
        race_no_veh = rpc.build_activity(
            dict(self.disp, show_vehicle=False),
            self.assets,
            {"online": True, "in_vehicle": True, "in_race": True, "vehicle_model": "0x1111", "region": "Vice City", "protagonist": "Jason"},
            {},
            None,
            1000,
            vehicles={"0X1111": ("Banshee", "Driving")},
        )
        self.assertIsNotNone(race_no_veh)
        assert race_no_veh is not None
        self.assertEqual(race_no_veh["details"], "Racing in Vice City")

        # Drone racing minigame
        drone = rpc.build_activity(
            self.disp,
            self.assets,
            {"online": True, "minigame": "Drone Racing", "region": "Ocean Beach", "protagonist": "Lucia"},
            {},
            None,
            1000,
        )
        self.assertIsNotNone(drone)
        assert drone is not None
        self.assertEqual(drone["details"], "Drone Racing in Ocean Beach")

    def test_update_hint_sync_is_atomic_and_preserves_keys(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td) / "discord_rpc.json"
            p.write_text(json.dumps({"cfg_enabled": True, "live": {"seq": 5}}), encoding="utf-8")
            rpc._sync_update_hint_to_vise_json(p, "9.9.9", "1.2.1")
            data = json.loads(p.read_text(encoding="utf-8"))
            self.assertTrue(data["cfg_enabled"])
            self.assertEqual(data["live"]["seq"], 5)
            self.assertEqual(data["bridge_update_latest"], "9.9.9")

            # Equal/older version clears the hint
            rpc._sync_update_hint_to_vise_json(p, "1.2.1", "1.2.1")
            data2 = json.loads(p.read_text(encoding="utf-8"))
            self.assertEqual(data2["bridge_update_latest"], "")


class TestRunnerAndLuauChecks(unittest.TestCase):
    def test_runner_process_matching(self) -> None:
        target = {rpc._extract_basename(n) for n in rpc.DEFAULT_CONFIG["process_names"]}
        for proc in (
            "larp.exe",
            "larp-znver5.exe",
            "lmb.exe",
            "larpmorebetter-avx2.exe",
            "minixs.exe",
            "minixs-avx2.exe",
            "hustler.exe",
            "hustler-amd.exe",
            "fidelity-hustler.exe",
            "coroq-engine.exe",
            "coroq-engine-znver4.exe",
            "coroq-engine-znver5.exe",
            "kelvaroq-engine.exe",
            "vodka-continued.exe",
            "darner.exe",
            "warp-game.exe",
            "suspect-native.exe",
            "beer.exe",
            "larc-linux",
            "cointosser.exe",
            "clancy.exe",
            "revive-runtime.exe",
            "nvictory.exe",
            "pengvin",
            "pengvin.exe",
            "xmem",
            "xmem-win.exe",
            "vesper",
            "vesper.exe",
            "ghostx-engine.exe",
            "sludgemu.exe",
            "oceandrive.exe",
        ):
            self.assertTrue(rpc._matches_game_process(proc, target), f"Should match {proc}")
        for bad in (
            "clancy-launcher.exe",
            "coroq.exe",
            "coroq-desktop.exe",
            "coroq-cli.exe",
            "coroq-nvprofile.exe",
            "coroq-watch.exe",
            "coroqsetup.exe",
            "kelvaroq.exe",
            "anachronic.exe",
            "larpsandwich.exe",
            "nerr.exe",
            "hustleramd.exe",
            "polka.exe",
            "polka-core.exe",
            "polka-native.exe",
            "vodka-native.exe",
            "darner-native.exe",
            "make-pack.exe",
            "ctpack.exe",
            "fidelity-enhance.exe",
            "beer-launcher.exe",
            "larp-updater.exe",
            "shadermaker.exe",
            "packtool.exe",
            "sixm-server.exe",
            "larpgpufixer.exe",
            "ditto.exe",
            "aura_sync.exe",
            "port.exe",
        ):
            self.assertFalse(rpc._matches_game_process(bad, target), f"Should not match {bad}")

    def test_vise_101_hook_dir_and_hotfix_validation(self) -> None:
        # VISE Manager 1.0.1 installs Coroq/Kelvaroq into <host>/VISE-Hook/
        with tempfile.TemporaryDirectory() as td:
            host_root = pathlib.Path(td) / "Coroq"
            hook_json = host_root / "VISE-Hook" / "scripts" / ".data" / "discord_rpc.json"
            hook_json.parent.mkdir(parents=True)
            hook_json.write_text('{"live":{"online":true}}', encoding="utf-8")
            detected = rpc.detect_vise_json("auto", runner_dirs=[host_root])
            self.assertEqual(detected, hook_json)

        # Verify hotfix.json sanitizes cleanly and preserves all added runner processes & feedback_url
        raw_hf = json.loads((REPO_ROOT / "hotfix.json").read_text(encoding="utf-8"))
        sanitized = rpc._sanitize_hotfix(raw_hf)
        self.assertIsNotNone(sanitized)
        assert sanitized is not None
        self.assertGreaterEqual(sanitized["revision"], 9)
        self.assertEqual(
            sanitized["feedback_url"],
            "https://gta6-rpc-feedback.michaelpopi1.workers.dev/report",
        )
        self.assertEqual(len(sanitized["process_names_add"]), len(raw_hf["process_names_add"]))
        self.assertLessEqual(len(sanitized["process_names_add"]), 64)
        self.assertIn("coroq-engine-znver4.exe", sanitized["process_names_add"])
        self.assertIn("coroq-engine-znver5.exe", sanitized["process_names_add"])
        self.assertIn("vodka-continued.exe", sanitized["process_names_add"])
        self.assertIn("warp-game.exe", sanitized["process_names_add"])
        self.assertIn("suspect-native.exe", sanitized["process_names_add"])
        self.assertIn("fidelity-hustler.exe", sanitized["process_names_add"])
        self.assertIn("lmb.exe", sanitized["process_names_add"])
        self.assertIn("tequila.exe", sanitized["process_names_add"])
        self.assertNotIn("anachronic.exe", sanitized["process_names_add"])
        self.assertNotIn("nerr.exe", sanitized["process_names_add"])
        for rk in (
            "kelvaroq", "clancy", "coroq", "darner", "vodka_continued", "tequila", "anachronic",
            "jaxe", "larpsandwich", "hustler_amd", "polka", "warp", "suspect", "beer",
            "larc_linux", "victory_bogdy", "vcrr", "kestrel_next", "yotikz", "mandy",
            "vilocity", "x2win", "ps5_leonida", "ps5_etahen", "kyty_ps5",
        ):
            self.assertIn(rk, sanitized["runners"])
            self.assertTrue(sanitized["runners"][rk]["image"].startswith("https://"))
            self.assertTrue((REPO_ROOT / "assets" / "runners" / f"runner_{rk}.png").is_file())
        self.assertEqual(rpc.infer_runner_id({"coroq-engine.exe"}), "coroq")
        self.assertEqual(rpc.infer_runner_id({"coroq-engine-znver4.exe"}), "coroq")
        self.assertEqual(rpc.infer_runner_id({"coroq-engine-znver5.exe"}), "coroq")
        self.assertEqual(rpc.infer_runner_id({"darner.exe"}), "darner")
        self.assertEqual(rpc.infer_runner_id({"jaxe.exe"}), "jaxe")
        self.assertEqual(rpc.infer_runner_id({"larp.exe"}, runner_dirs=[pathlib.Path("/games/LarpSandwich_Native/bin")]), "larpsandwich")
        self.assertEqual(rpc.infer_runner_id({"fidelity-hustler.exe"}), "fidelity")
        self.assertEqual(rpc.infer_runner_id({"tequila.exe"}), "tequila")
        self.assertEqual(rpc.infer_runner_id({"vodka-continued.exe"}), "vodka_continued")
        self.assertEqual(rpc.infer_runner_id({"larp.exe"}, runner_dirs=[pathlib.Path("/games/Anachronic-1.0.2/bin")]), "anachronic")
        self.assertEqual(rpc.infer_runner_id({"vodka.exe"}, runner_dirs=[pathlib.Path("/games/vodka-continued/bin")]), "vodka_continued")
        self.assertFalse(rpc._matches_game_process("tequila-native.exe", set()))
        self.assertTrue(rpc._matches_game_process("tequila.exe", set()))
        self.assertFalse(rpc._matches_game_process("anachronic.exe", set()))

    def test_vise_hub_package_builder_and_changelog(self) -> None:
        import importlib.util
        import zipfile

        script_path = REPO_ROOT / ".github" / "scripts" / "publish_vise_hub.py"
        spec = importlib.util.spec_from_file_location("publish_vise_hub", script_path)
        assert spec is not None and spec.loader is not None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

        with tempfile.TemporaryDirectory() as td:
            out_zip = pathlib.Path(td) / "gta-vi-rich-presence-rpc.zip"
            entries = mod.build_vise_package_zip(REPO_ROOT, out_zip, "v2.0.3")
            self.assertIn("vise.mod.json", entries)
            self.assertIn("scripts/discord_rpc.luau", entries)
            self.assertIn("scripts/lib/discord_rpc_data.luau", entries)
            self.assertIn("scripts/lib/discord_rpc_web_prefs.luau", entries)
            for name in entries:
                self.assertFalse(name.lower().endswith(mod.FORBIDDEN_EXTS), f"Forbidden file in VISE zip: {name}")
            with zipfile.ZipFile(out_zip) as zf:
                meta = json.loads(zf.read("vise.mod.json").decode("utf-8"))
                self.assertEqual(meta["version"], "2.0.3")
                self.assertEqual(meta["id"], "gta6-discord-rpc")
        cl = mod.extract_vise_changelog(REPO_ROOT / "CHANGELOG.md", "v2.0.3")
        self.assertIn("GTA VI Rich Presence v2.0.3", cl)
        self.assertIn("Windows Fullscreen Freeze", cl)

    def test_feedback_payload_and_local_copy_debug(self) -> None:
        live = {
            "x": 123.45,
            "y": -456.78,
            "z": 12.34,
            "region": "Bayside",
            "landmark": "Bayside",
            "vehicle_model": "0x1111",
            "radio_station": "Flash FM",
            "radio_track_hash": 999999,
            "activity": "Driving",
            "vise_luau_version": "1.0.1",
        }
        act = {"details": "Driving a Banshee in Bayside", "state": "Chapter 1 • $57,045"}
        places = [("Bayside Apartment", 2, 124.0, -456.0, 12.0)]
        vehicles = {"0X1111": ("Banshee", "Driving")}
        radio_tracks = ([("1901", "Phoenix", 190.0)], {999999: 0})
        payload = rpc.build_feedback_payload(
            "wrong_location", live, act, places, vehicles, radio_tracks, detected_runner="larp_more_better"
        )
        self.assertEqual(payload["category"], "wrong_location")
        self.assertEqual(payload["coords"], [123.5, -456.8, 12.3])
        self.assertEqual(payload["place"], "Bayside Apartment")
        self.assertEqual(payload["vehicle_name"], "Banshee")
        self.assertEqual(payload["radio_song"], "1901 — Phoenix")
        self.assertEqual(payload["runner"], "larp_more_better")
        self.assertEqual(payload["rpc_line1"], "Driving a Banshee in Bayside")

        # Verify local debug snapshot file write works offline without touching network
        with tempfile.TemporaryDirectory() as td:
            td_path = pathlib.Path(td)
            txt = rpc.format_debug_snapshot_text(payload)
            self.assertIn("Bayside Apartment", txt)
            self.assertIn("123.5, -456.8, 12.3", txt)
            self.assertIn("0x1111", txt)
            # Sanitizer preserves valid https:// feedback_url and rejects http://
            hf_ok = rpc._sanitize_hotfix({"schema": 1, "revision": 5, "feedback_url": "https://example.workers.dev/report"})
            assert hf_ok is not None
            self.assertEqual(hf_ok["feedback_url"], "https://example.workers.dev/report")
            hf_bad = rpc._sanitize_hotfix({"schema": 1, "revision": 5, "feedback_url": "http://insecure.example/report"})
            assert hf_bad is not None
            self.assertEqual(hf_bad["feedback_url"], "")

    def test_luau_script_strict_header_and_guards(self) -> None:
        luau_path = REPO_ROOT / "scripts/discord_rpc.luau"
        raw_bytes = luau_path.read_bytes()
        # VISE default VISE_LUAU_MAX_SOURCE_BYTES is 262,144 bytes (256 KiB); keep safe headroom
        self.assertLess(len(raw_bytes), 250_000, f"discord_rpc.luau too close to VISE 256 KiB cap: {len(raw_bytes)} B")
        src = raw_bytes.decode("utf-8")
        self.assertTrue(src.startswith("--!strict"), "discord_rpc.luau must start with --!strict")
        # Order-aware guard: never assign to a local variable before its `local` declaration
        # (in Luau's frozen _ENV, assigning before declaration throws 'attempt to modify a readonly table').
        first_local: dict[str, int] = {}
        luau_lines = src.splitlines()
        for ln_no, raw_ln in enumerate(luau_lines, 1):
            st_ln = raw_ln.strip()
            if st_ln.startswith("--"):
                continue
            m_fn = re.match(r"^local\s+function\s+([A-Za-z_][A-Za-z0-9_]*)\b", st_ln)
            if m_fn:
                first_local.setdefault(m_fn.group(1), ln_no)
                continue
            m_loc = re.match(r"^local\s+([A-Za-z_][A-Za-z0-9_]*(?:\s*:\s*[^=,]+)?(?:\s*,\s*[A-Za-z_][A-Za-z0-9_]*(?:\s*:\s*[^=,]+)?)*)", st_ln)
            if m_loc:
                for part in m_loc.group(1).split(","):
                    vname = part.split(":")[0].strip()
                    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", vname):
                        first_local.setdefault(vname, ln_no)
        out_of_order: list[str] = []
        for ln_no, raw_ln in enumerate(luau_lines, 1):
            st_ln = raw_ln.strip()
            if st_ln.startswith(("--", "local ", "return ")):
                continue
            m_asgn = re.match(r"^([A-Za-z_][A-Za-z0-9_]*)\s*(?:=(?!=)|\+=|-=)\s*(.*)$", st_ln)
            if not m_asgn:
                continue
            vname, rhs = m_asgn.group(1), m_asgn.group(2)
            if rhs.endswith((",", "{")) or vname == "desc":
                continue
            decl_ln = first_local.get(vname)
            if decl_ln is not None and ln_no < decl_ln:
                out_of_order.append(f"L{ln_no}: {vname} assigned before local at L{decl_ln}")
        self.assertEqual(out_of_order, [], f"Out-of-order Luau assignments: {out_of_order}")
        for token in (
            "discord_rpc.set_activity",
            "discord_rpc.clear_activity",
            "discord_rpc.get_state",
            "vise.save.new_game",
            "bridge_update_latest",
            'vise.storage.set("cfg", {',
            "heartbeat_s = HEARTBEAT_INTERVAL_S",
            "vise_luau_version = vise_luau_version_str",
            'show_phone_app = load_bool("cfg_show_phone_app", true)',
            '"test_update_popup"',
            '"check_updates_now"',
            'update_check_req = live.update_check_req',
            'pcall(gui.notice, "card",',
            '"v" .. ver .. " is out on GitHub, PortWatch & VISE!"',
            'require, "ui_kit_draw"',
            "GRAPHICS::_ALLOCATE_RENDER_TARGET",
            '"discord_rpc_logo.png"',
            '"discord_rpc_logo_clean.png"',
            '"Open Web Controls"',
            '"Match App Icons"',
            'phone_icon_match = load_bool("cfg_phone_icon_match", false)',
            'face = "plain"',
            '"discord_rpc_bg_rain.png"',
            '"discord_rpc_bg_rain_blur.png"',
            '"discord_rpc_preview.png"',
            '"discord_rpc_data"',
            '"discord_rpc_web_prefs"',
            "web_prefs_rev",
            '"@/assets/discord_rpc_sfx/"',
            "PAD::SET_CONTROL_SHAKE",
            "phone_rt_feedback",
            '"Story & Character"',
            '"World & Driving"',
            '"Clock, Cash & Speed"',
            '"Button 2"',
            '"Test Presence"',
            '"Phone Settings"',
            '"App Theme"',
            '"App Sounds"',
            '"App Vibration"',
            '"DANGER ZONE"',
            '"Are you sure?"',
            '"Report Issue & Debug"',
            '"copy_debug"',
            '"Solo Portrait Only"',
            "solo_character_icon",
            "prt_text_wrap",
            "prt_draw_footer_card",
            '"char_portrait"',
            '"gtavi_icon"',
            '"phone_theme"',
            '"vise:vehicle_shop"',
            '"Upload Wallpaper"',
            "reload_custom_phone_wallpaper",
            "phone_wp_accent",
            "ensure_custom_slot_key",
            '"open_wallpaper"',
            '"discord_rpc_bg_custom.png"',
            '"discord_rpc_bg_custom_blur.png"',
            "phone_app_gui_gen",
            "replace_phone_tile_icon",
            "phone_app_overlay_active or phone_app_block_grace_s > 0.0",
            "0x3B87E6A5",
        ):
            combined_luau = src + "\n" + (REPO_ROOT / "scripts/lib/discord_rpc_data.luau").read_text(encoding="utf-8")
            self.assertIn(token, combined_luau, f"Missing expected feature marker: {token}")
        # Phone app must never auto-close when _GET_ENTITY_RENDER_TARGET_ID keeps returning stock RT ID (e.g. cur=35, want=32767)
        self.assertNotIn("phone RT attach unconfirmed", src)
        # Phone app must never stall app_poll behind phone_rt_closing, and must keep live.online updated when RPC is paused
        self.assertNotIn("not phone_rt_active and not phone_rt_closing", src)
        sample_idx = src.index("local function sample_state()")
        self.assertLess(src.index("live.online = true", sample_idx), src.index("if not cfg.enabled then", sample_idx))
        self.assertNotIn('"Snap Photo Wallpaper"', src)
        self.assertNotIn('"Reload Wallpaper"', src)
        self.assertNotIn("capture_custom_phone_wallpaper", src)
        # Verify VISE 1.0.0 package assets stay in sync with flat scripts assets
        for img_name in ("discord_rpc_logo.png", "discord_rpc_logo_clean.png", "discord_rpc_bg_rain.png", "discord_rpc_bg_rain_blur.png", "discord_rpc_preview.png"):
            flat_img = (REPO_ROOT / "scripts" / img_name).read_bytes()
            pkg_img = (REPO_ROOT / "assets" / img_name).read_bytes()
            self.assertEqual(flat_img, pkg_img, f"assets/{img_name} must match scripts/{img_name}")
            self.assertTrue(flat_img.startswith(b"\x89PNG\r\n\x1a\n"), f"{img_name} must be a valid PNG")
        data_luau = (REPO_ROOT / "scripts/lib/discord_rpc_data.luau").read_bytes()
        self.assertLess(len(data_luau), 250_000, "discord_rpc_data.luau must fit comfortably under VISE 256 KiB cap")
        self.assertTrue(data_luau.startswith(b"--!strict"))
        self.assertIn(b'"wrong_location"', data_luau)
        self.assertIn(b"Data.WP_ACCENTS", data_luau)
        import wave
        for cue in ("nav", "select", "toggle_off", "back"):
            flat_wav = REPO_ROOT / "scripts/discord_rpc_sfx" / f"{cue}.wav"
            pkg_wav = REPO_ROOT / "assets/discord_rpc_sfx" / f"{cue}.wav"
            self.assertEqual(flat_wav.read_bytes(), pkg_wav.read_bytes(), f"SFX mismatch for {cue}.wav")
            with wave.open(str(flat_wav), "rb") as wf:
                self.assertEqual(wf.getnchannels(), 1)
                self.assertEqual(wf.getsampwidth(), 2)
                self.assertEqual(wf.getframerate(), 44100)
                self.assertGreater(wf.getnframes(), 400)
        # Regression guards: no 34-write cfg_* spam, no misleading vise_version field, no F7 UIKit or Pause->Settings hooks
        self.assertNotIn('vise.storage.set("cfg_enabled"', src)
        self.assertNotIn("vise_version = vise_version_str", src)
        self.assertNotIn('require, "ui_kit"', src)
        self.assertNotIn("st_api.section_add", src)
        self.assertNotIn("Run --update or grab it", src)
        # Guard against Luau's 200 local-register ceiling in the top-level chunk
        in_phone_closure = False
        top_locals = 0
        for line in src.splitlines():
            if line.startswith("local PhoneAppRT = (function()"):
                top_locals += 1
                in_phone_closure = True
                continue
            if in_phone_closure:
                if line.strip() == "end)()":
                    in_phone_closure = False
                continue
            if line.startswith("local ") and not line.startswith("local type "):
                top_locals += 1
        self.assertLess(top_locals, 185, f"Top-level Luau locals too close to 200 limit: {top_locals}")
        # Guard against string.format specifier count mismatch in live signature fingerprint
        import re as _re
        sig_m = _re.search(r'local sig = string\.format\(\s*"([^"]+)"\s*,(.*?)\n        \)', src, _re.S)
        self.assertIsNotNone(sig_m, "Could not locate live signature string.format call")
        assert sig_m is not None
        spec_count = len(_re.findall(r"%[a-z]", sig_m.group(1)))
        arg_lines = [ln.strip() for ln in sig_m.group(2).splitlines() if ln.strip()]
        self.assertEqual(spec_count, len(arg_lines), f"sig string.format mismatch: {spec_count} specs vs {len(arg_lines)} args")

    def test_read_vise_bundle_version(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            bin_dir = pathlib.Path(td) / "bin"
            data_dir = bin_dir / "scripts" / ".data"
            data_dir.mkdir(parents=True)
            vise_json = data_dir / "discord_rpc.json"
            vise_json.write_text("{}", encoding="utf-8")
            (bin_dir / "vise-bundle.json").write_text(json.dumps({"version": "1.0.0"}), encoding="utf-8")
            self.assertEqual(rpc.read_vise_bundle_version(vise_json), "1.0.0")
            self.assertGreaterEqual(rpc.parse_version(rpc.read_vise_bundle_version(vise_json)), (1, 0, 0))

    def test_vise_v1_package_json_and_install_detection(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            runner_bin = pathlib.Path(td) / "bin"
            pkg_scripts = runner_bin / "packages" / "gta6-discord-rpc" / "scripts"
            pkg_scripts.mkdir(parents=True)
            (pkg_scripts / "discord_rpc.luau").write_text("--!strict\n", encoding="utf-8")
            pkg_json = runner_bin / "scripts" / ".data" / "gta6-discord-rpc.json"
            self.assertTrue(rpc.is_vise_installed(pkg_json))
            pkg_json.parent.mkdir(parents=True)
            pkg_json.write_text('{"live":{"online":true}}', encoding="utf-8")
            found = rpc.detect_vise_json("auto", runner_dirs=[runner_bin])
            self.assertEqual(found, pkg_json)

    def test_read_vise_state_cfg_table_precedence_and_heartbeat_pause(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td) / "discord_rpc.json"
            payload = {
                "cfg_show_mission": True,
                "cfg_icon_option": 1,
                "cfg": {
                    "show_mission": False,
                    "icon_option": 4,
                    "song_button_service": 3,
                },
                "live": {
                    "active": True,
                    "online": True,
                    "paused": False,
                    "loading": False,
                    "initial_loading": False,
                    "heartbeat_s": 12.0,
                },
            }
            p.write_text(json.dumps(payload), encoding="utf-8")

            # At age=11s (< 12 + 3.5s), must NOT falsely mark paused=True
            now = time.time()
            os.utime(p, (now - 11.0, now - 11.0))
            live, overrides = rpc.read_vise_state(p)
            self.assertIsNotNone(live)
            self.assertFalse(live["paused"])
            self.assertFalse(overrides["show_mission"])
            self.assertEqual(overrides["icon_option"], 4)
            self.assertEqual(overrides["song_button_service"], 3)

            # At age=17s (> 12 + 3.5s), MUST mark paused=True
            os.utime(p, (now - 17.0, now - 17.0))
            live2, _ = rpc.read_vise_state(p)
            self.assertIsNotNone(live2)
            self.assertTrue(live2["paused"])

    def test_get_vise_scripts_dir_ignores_relative_paths(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            cfg = pathlib.Path(td) / "config.json"
            cfg.write_text(json.dumps({"paths": {"vise_json": "Larp/bin/scripts/.data/discord_rpc.json"}}), encoding="utf-8")
            self.assertIsNone(rpc._get_vise_scripts_dir(cfg))

    def test_manual_update_notice_formatting(self) -> None:
        t_off, b_off = rpc._format_manual_update_notice(None)
        self.assertIn("Could not reach GitHub", b_off)
        t_up, b_up = rpc._format_manual_update_notice({"update_available": False, "latest": rpc.APP_VERSION}, hotfix_updated=True)
        self.assertIn("up to date", b_up)
        self.assertIn("hotfixes refreshed", b_up)
        t_new, b_new = rpc._format_manual_update_notice({"update_available": True, "latest": "9.9.9"})
        self.assertIn("Update Available", t_new)
        self.assertIn("v9.9.9", b_new)

    def test_character_portrait_presets_unified(self) -> None:
        base_disp = dict(rpc.DEFAULT_CONFIG["display"])
        base_disp["show_character_icon"] = True
        assets = json.loads(json.dumps(rpc.DEFAULT_CONFIG["assets"]))
        for style, j_key, l_key, t_key in (
            (1, "jason", "lucia", "together"),
            (2, "jason_alt", "lucia_alt", "together_alt"),
            (3, "jason_cutesie", "lucia_cutesie", "together_cutesie"),
            (4, "jason_mog", "lucia_mog", "together_mog"),
            (5, "jason_aesthetic", "lucia_aesthetic", "together_aesthetic"),
        ):
            disp = dict(base_disp)
            disp["character_icon_style"] = style
            act_j = rpc.build_activity(
                disp, assets,
                {"online": True, "protagonist": "Jason", "together": False, "region": "Bayside"},
                {}, None, 1000, [], None, vise_installed=True, session_age_s=60.0,
            )
            self.assertEqual(act_j["assets"]["small_image"], j_key)
            act_l = rpc.build_activity(
                disp, assets,
                {"online": True, "protagonist": "Lucia", "together": False, "region": "Bayside"},
                {}, None, 1000, [], None, vise_installed=True, session_age_s=60.0,
            )
            self.assertEqual(act_l["assets"]["small_image"], l_key)
            act_t = rpc.build_activity(
                disp, assets,
                {"online": True, "protagonist": "Jason", "together": True, "region": "Bayside"},
                {}, None, 1000, [], None, vise_installed=True, session_age_s=60.0,
            )
            self.assertEqual(act_t["assets"]["small_image"], t_key)
            self.assertIn("Jason & Lucia together", act_t["assets"]["small_text"])

            # Solo Portrait Only: hides Together portrait & shows active character portrait while keeping Character Text intact
            disp_solo = dict(disp)
            disp_solo["solo_character_icon"] = True
            disp_solo["show_character"] = True
            act_solo_j = rpc.build_activity(
                disp_solo, assets,
                {"online": True, "protagonist": "Jason", "together": True, "region": "Bayside"},
                {}, None, 1000, [], None, vise_installed=True, session_age_s=60.0,
            )
            self.assertEqual(act_solo_j["assets"]["small_image"], j_key)
            self.assertIn("Playing as Jason", act_solo_j["assets"]["small_text"])
            self.assertIn("Jason & Lucia", act_solo_j["details"])

            act_solo_l = rpc.build_activity(
                disp_solo, assets,
                {"online": True, "protagonist": "Lucia", "together": True, "region": "Bayside"},
                {}, None, 1000, [], None, vise_installed=True, session_age_s=60.0,
            )
            self.assertEqual(act_solo_l["assets"]["small_image"], l_key)
            self.assertIn("Playing as Lucia", act_solo_l["assets"]["small_text"])
        self.assertFalse(rpc.DEFAULT_CONFIG["display"]["solo_character_icon"])

    def test_vise_110_live_mod_shop_activity(self) -> None:
        disp = dict(rpc.DEFAULT_CONFIG["display"])
        assets = json.loads(json.dumps(rpc.DEFAULT_CONFIG["assets"]))
        vehicles = {"0X1111": ("Banshee", "Driving")}
        act = rpc.build_activity(
            disp, assets,
            {
                "online": True,
                "protagonist": "Jason",
                "in_vehicle": True,
                "in_mod_shop": True,
                "vehicle_model": "0x1111",
                "region": "Vice City",
            },
            {}, None, 1000, [], None, vise_installed=True, session_age_s=60.0, vehicles=vehicles,
        )
        self.assertEqual(act["details"], "Customizing a Banshee in Vice City")
        disp_noveh = dict(disp)
        disp_noveh["show_vehicle"] = False
        act2 = rpc.build_activity(
            disp_noveh, assets,
            {
                "online": True,
                "protagonist": "Jason",
                "in_vehicle": True,
                "in_mod_shop": True,
                "vehicle_model": "0x1111",
                "region": "Vice City",
            },
            {}, None, 1000, [], None, vise_installed=True, session_age_s=60.0, vehicles=vehicles,
        )
        self.assertEqual(act2["details"], "Customizing a Vehicle in Vice City")

    def test_coroq_launcher_exclusion_and_settings_hook_discovery(self) -> None:
        # Even if a legacy config.json still lists "coroq.exe", the launcher must never match
        legacy_target = {"coroq.exe", "coroq-desktop.exe", "coroq-engine.exe"}
        self.assertFalse(rpc._matches_game_process("coroq.exe", legacy_target))
        self.assertFalse(rpc._matches_game_process("coroq-desktop.exe", legacy_target))
        self.assertFalse(rpc._matches_game_process("coroq-nvprofile.exe", legacy_target))
        self.assertFalse(rpc._matches_game_process("coroq-watch.exe", legacy_target))
        self.assertFalse(rpc._matches_game_process("coroqsetup.exe", legacy_target))
        self.assertTrue(rpc._matches_game_process("coroq-engine.exe", legacy_target))
        self.assertTrue(rpc._matches_game_process("coroq-engine-znver4.exe", legacy_target))
        self.assertTrue(rpc._matches_game_process("coroq-engine-znver5.exe", legacy_target))

        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            # Legacy config migration strips coroq.exe and adds Zen 4/5 engine binaries
            cfg_path = root / "config.json"
            cfg_path.write_text(json.dumps({"process_names": ["larp.exe", "coroq.exe"]}), encoding="utf-8")
            loaded = rpc.load_config(cfg_path)
            procs_low = [p.lower() for p in loaded["process_names"]]
            self.assertNotIn("coroq.exe", procs_low)
            self.assertIn("coroq-engine.exe", procs_low)
            self.assertIn("coroq-engine-znver4.exe", procs_low)
            self.assertIn("coroq-engine-znver5.exe", procs_low)

            # Coroq portable / settings JSON discovery (scriptHooks + library[*].scriptHooks + profiles + discordHidden)
            coroq_root = root / "Coroq"
            coroq_native = coroq_root / "native"
            coroq_native.mkdir(parents=True)
            custom_hook = root / "CustomVISEHook"
            hook_dll = custom_hook / "vise_kelvaroq_hook.dll"
            hook_json = custom_hook / "scripts" / ".data" / "discord_rpc.json"
            hook_json.parent.mkdir(parents=True)
            hook_dll.write_bytes(b"MZ")
            hook_json.write_text('{"live":{"online":true}}', encoding="utf-8")

            lib_hook = root / "PerGameHook"
            lib_dll = lib_hook / "vise_kelvaroq_hook.dll"
            lib_hook.mkdir(parents=True)
            lib_dll.write_bytes(b"MZ")

            prof_dir = root / "CoroqSaves" / "profile_main"
            data_dir = root / "CoroqSaves" / "default_data"
            prof_dir.mkdir(parents=True)
            data_dir.mkdir(parents=True)

            settings_file = coroq_root / "settings"
            settings_file.write_text(
                json.dumps({
                    "schema_version": 2,
                    "discordHidden": False,
                    "profile": "main",
                    "profiles": [{"id": "main", "folder": str(prof_dir)}],
                    "data": str(data_dir),
                    "scriptHooks": [str(hook_dll)],
                    "library": [{"ownMods": True, "scriptHooks": [str(lib_dll)]}],
                }),
                encoding="utf-8",
            )

            hdirs, ddirs, discord_on = rpc._read_script_hook_host_settings([settings_file])
            self.assertEqual(hdirs, [custom_hook, lib_hook])
            self.assertEqual(ddirs, [prof_dir, data_dir])
            self.assertTrue(discord_on)

            # Running native\coroq-engine.exe resolves custom scriptHook VISE JSON automatically
            found = rpc.detect_vise_json("auto", runner_dirs=[coroq_native])
            self.assertEqual(found, hook_json)

            # Dead/wrong legacy explicit vise_json path self-heals to live scriptHook JSON
            dead_legacy = str(coroq_root / "bin" / "scripts" / ".data" / "discord_rpc.json")
            healed = rpc.detect_vise_json(dead_legacy, runner_dirs=[coroq_native])
            self.assertEqual(healed, hook_json)

            # Save data directories include Coroq's configured profile & data folders
            found_saves = rpc.detect_larp_data_dirs("auto", runner_dirs=[coroq_native])
            self.assertIn(prof_dir, found_saves)
            self.assertIn(data_dir, found_saves)

            # When discordHidden=True, coroq_discord_active reports False
            settings_file.write_text(json.dumps({"schema_version": 2, "discordHidden": True}), encoding="utf-8")
            _, _, discord_on2 = rpc._read_script_hook_host_settings([settings_file])
            self.assertFalse(discord_on2)

    def test_vodka_dead_links_removed_while_keeping_support_and_vodka_continued(self) -> None:
        # All built-in runner repo URLs are intentionally cleared while keeping detection & runner artwork intact
        for r_id, r_meta in rpc.DEFAULT_CONFIG["runners"].items():
            self.assertEqual(r_meta.get("button_url", ""), "", f"Runner {r_id} should not hardcode external repo URL")
        # Detection & runner logo stay intact; Button 2 falls back cleanly to VISE
        self.assertEqual(rpc.infer_runner_id({"vodka.exe"}), "vodka")
        self.assertEqual(rpc.infer_runner_id({"vodka-rdna.exe"}), "vodka_rdna")
        disp = dict(rpc.DEFAULT_CONFIG["display"], show_button_2=True, button_2_use_runner=True, show_runner_logo=True)
        act = rpc.build_activity(
            disp,
            rpc.DEFAULT_CONFIG["assets"],
            {"online": True, "protagonist": "Jason", "region": "Vice City"},
            {},
            None,
            1000,
            buttons_cfg=rpc.DEFAULT_CONFIG["buttons"],
            detected_runner="vodka",
            runners_cfg=rpc.DEFAULT_CONFIG["runners"],
        )
        self.assertIsNotNone(act)
        assert act is not None
        self.assertTrue(act["assets"]["large_image"].endswith("runner_vodka.gif"))
        self.assertEqual(act["buttons"][1]["url"], "https://github.com/letilav0/VISE")

        # Existing configs migrate legacy runner URLs to "" without clobbering custom user URLs
        with tempfile.TemporaryDirectory() as td:
            cfg_path = pathlib.Path(td) / "config.json"
            cfg_path.write_text(
                json.dumps({
                    "runners": {
                        "vodka": {"button_url": "https://git.vodka.build/skuza/vodka"},
                        "vodka_rdna": {"button_url": "https://github.com/VGLALALA/vodka-rdna"},
                        "larp": {"button_url": "https://example.com/custom-user-link"},
                    }
                }),
                encoding="utf-8",
            )
            loaded = rpc.load_config(cfg_path)
            self.assertEqual(loaded["runners"]["vodka"]["button_url"], "")
            self.assertEqual(loaded["runners"]["vodka_rdna"]["button_url"], "")
            self.assertEqual(loaded["runners"]["larp"]["button_url"], "https://example.com/custom-user-link")

        # Hotfix sanitizer preserves explicit empty button_url clears
        hf = rpc._sanitize_hotfix({"schema": 1, "revision": 8, "runners": {"vodka": {"button_url": ""}}})
        self.assertIsNotNone(hf)
        assert hf is not None
        self.assertEqual(hf["runners"]["vodka"]["button_url"], "")

    def test_vodka_continued_anachronic_and_native_builds_support(self) -> None:
        # 1. Vodka Continued process detection & native runner path inference
        self.assertEqual(rpc.infer_runner_id({"vodka-continued.exe"}), "vodka_continued")
        self.assertEqual(rpc.infer_runner_id({"vodka-continued-avx2.exe"}), "vodka_continued")
        self.assertEqual(
            rpc.infer_runner_id({"larp.exe"}, runner_dirs=[pathlib.Path("/users/me/AppData/Local/VodkaContinued/Native/abc123")]),
            "vodka_continued",
        )
        self.assertFalse(rpc._matches_game_process("vodka-continued-launcher.exe", {"vodka-continued-launcher.exe"}))
        self.assertFalse(rpc._matches_game_process("vodka-native.exe", {"vodka-native.exe"}))

        # 2. Legacy config migration strips Anachronic/LarpSandwich/Nerr/Polka GUI launchers & hotfix cannot re-inject them
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            cfg_path = root / "config.json"
            cfg_path.write_text(
                json.dumps({"process_names": ["larp.exe", "anachronic.exe", "larpsandwich.exe", "nerr.exe", "polka.exe"]}),
                encoding="utf-8",
            )
            loaded = rpc.load_config(cfg_path)
            procs_low = [p.lower() for p in loaded["process_names"]]
            for launcher in ("anachronic.exe", "larpsandwich.exe", "nerr.exe", "polka.exe"):
                self.assertNotIn(launcher, procs_low)
            self.assertIn("vodka-continued.exe", procs_low)
            self.assertIn("warp-game.exe", procs_low)
            self.assertIn("suspect-native.exe", procs_low)

            rpc.apply_data_hotfix(
                {"revision": 99, "process_names_add": ["anachronic.exe", "coroq.exe", "polka.exe", "custom-native.exe"]},
                loaded,
                [],
                {},
                ([], {}),
            )
            procs_after = [p.lower() for p in loaded["process_names"]]
            self.assertNotIn("anachronic.exe", procs_after)
            self.assertNotIn("coroq.exe", procs_after)
            self.assertNotIn("polka.exe", procs_after)
            self.assertIn("custom-native.exe", procs_after)

            # 3. Anachronic 1.0.2 layout: Anachronic.exe in root, game runs bin/larp.exe, VISE in bin/, saves in data/
            ana_root = root / "Anachronic-1.0.2"
            ana_bin = ana_root / "bin"
            ana_json = ana_bin / "scripts" / ".data" / "discord_rpc.json"
            ana_data = ana_root / "data"
            ana_json.parent.mkdir(parents=True)
            ana_data.mkdir(parents=True)
            ana_json.write_text('{"live":{"online":true}}', encoding="utf-8")
            self.assertEqual(rpc.infer_runner_id({"larp.exe"}, runner_dirs=[ana_bin]), "anachronic")
            self.assertEqual(rpc.detect_vise_json("auto", runner_dirs=[ana_bin]), ana_json)
            self.assertIn(ana_data, rpc.detect_larp_data_dirs("auto", vise_json=ana_json, runner_dirs=[ana_bin]))

            # 4. Polka Native: runs bin/darner.exe beside polka_native.dll -> must infer "polka", NOT "darner"
            polka_bin = root / "MyCustomFolder" / "bin"
            polka_bin.mkdir(parents=True)
            (polka_bin / "polka_native.dll").write_bytes(b"MZ")
            self.assertEqual(rpc.infer_runner_id({"darner.exe"}, runner_dirs=[polka_bin]), "polka")

            # 5. Hustler AMD: VISE lives in amd/scripts/.data/discord_rpc.json
            hamd_root = root / "HustlerAMD"
            hamd_json = hamd_root / "amd" / "scripts" / ".data" / "discord_rpc.json"
            hamd_json.parent.mkdir(parents=True)
            hamd_json.write_text('{"live":{"online":true}}', encoding="utf-8")
            self.assertEqual(rpc.detect_vise_json("auto", runner_dirs=[hamd_root]), hamd_json)
            self.assertEqual(rpc.infer_runner_id({"larp.exe"}, runner_dirs=[hamd_root / "amd"]), "hustler_amd")

            # 6. Warp, Suspect Native, Nerr, Beer, LMB Moonshot, larc Linux runner inference
            warp_prog = root / "custom_prog"
            warp_prog.mkdir(parents=True)
            (warp_prog / "warp_game.dll").write_bytes(b"MZ")
            self.assertEqual(rpc.infer_runner_id({"warp-game.exe"}, runner_dirs=[warp_prog]), "warp")
            self.assertEqual(rpc.infer_runner_id({"suspect-native.exe"}), "suspect")
            self.assertEqual(rpc.infer_runner_id({"darner.exe"}, runner_dirs=[root / "Suspect" / "native"]), "suspect")
            self.assertEqual(rpc.infer_runner_id({"larp.exe"}, runner_dirs=[root / "Nerr-7.2" / "runtime" / "bin"]), "nerr")
            self.assertEqual(rpc.infer_runner_id({"larp.exe"}, runner_dirs=[root / "Beer-0.15.6" / "bin"]), "beer")
            self.assertEqual(rpc.infer_runner_id({"larc-linux"}), "larc_linux")
            self.assertEqual(rpc.infer_runner_id({"vcrr.exe"}), "vcrr")
            self.assertEqual(rpc.infer_runner_id({"kestrel-next.exe"}), "kestrel_next")
            self.assertEqual(rpc.infer_runner_id({"yotikz-avx2.exe"}), "yotikz")
            self.assertEqual(rpc.infer_runner_id({"mandy.exe"}), "mandy")
            self.assertEqual(rpc.infer_runner_id({"vilocity.exe"}), "vilocity")
            self.assertEqual(rpc.infer_runner_id({"x2win.exe"}), "x2win")
            self.assertEqual(
                rpc.infer_runner_id({"victory.exe"}, runner_dirs=[root / "VIctoryBogdy" / "launcher" / "versions" / "1.0" / "bin"]),
                "victory_bogdy",
            )
            lmb_moon = root / "MoonshotDir"
            lmb_moon.mkdir(parents=True)
            (lmb_moon / "moonshot-setup.json").write_text("{}", encoding="utf-8")
            self.assertEqual(rpc.infer_runner_id({"larp.exe"}, runner_dirs=[lmb_moon]), "larp_more_better")

            # 7. VISE install health diagnostics catch Vodka Continued's stripped Quit Game VISE 0.9.10 & disabled flags
            vc_dir = root / "VodkaContinued"
            vc_json = vc_dir / "scripts" / ".data" / "discord_rpc.json"
            vc_json.parent.mkdir(parents=True)
            (vc_dir / "vise_core.dll").write_bytes(b"MZ")
            (vc_dir / "xinput1_4.dll").write_bytes(b"MZ")
            (vc_dir / ".vodka-quit-game").write_text("stripped", encoding="utf-8")
            tips = rpc._inspect_vise_install_health(vc_json)
            self.assertTrue(any("Quit Game" in t and "0.9.10" in t for t in tips), tips)
            self.assertTrue(any("ui_kit_draw.luau" in t for t in tips), tips)

            # Full VISE v1.1.0 install produces zero warnings, unless game_ui_phone = false
            (vc_dir / ".vodka-quit-game").unlink()
            (vc_dir / "plugins").mkdir(parents=True)
            (vc_dir / "plugins" / "vise-luau.asi").write_bytes(b"MZ")
            (vc_dir / "scripts" / "lib").mkdir(parents=True)
            (vc_dir / "scripts" / "lib" / "ui_kit_draw.luau").write_text("--!strict\n", encoding="utf-8")
            (vc_dir / "vise-bundle.json").write_text(json.dumps({"version": "1.1.0"}), encoding="utf-8")
            self.assertEqual(rpc._inspect_vise_install_health(vc_json), [])

            (vc_dir / "vise.ini").write_text("[vise]\ngame_ui_phone = false\n", encoding="utf-8")
            tips_off = rpc._inspect_vise_install_health(vc_json)
            self.assertTrue(any("game_ui_phone = false" in t for t in tips_off), tips_off)

        # 8. Luau phone app registration includes stock fallback icon key & diagnostic logs
        luau_src = (REPO_ROOT / "scripts" / "discord_rpc.luau").read_text(encoding="utf-8")
        self.assertIn('PHONE_FALLBACK_ICON_KEY = "0x6FC7906F07CE87BA"', luau_src)
        self.assertIn("discord_rpc: phone app registered", luau_src)
        self.assertIn("discord_rpc: phone app disabled (ui_kit_draw missing", luau_src)

    def test_kyty_ps5_title_gated_detection_and_ppsa01547_support(self) -> None:
        # Bare kyty_emulator must NEVER match blindly (would false-positive on Astro Bot / Cyberpunk)
        self.assertFalse(rpc._matches_game_process("kyty_emulator", {"kyty_emulator"}))
        self.assertFalse(rpc._matches_game_process("kyty_emulator.exe", {"kyty_emulator.exe"}))

        # Title-gated command line & window text matching
        tids = rpc.DEFAULT_CONFIG["ps5"]["title_ids"]
        self.assertIn("PPSA38500", tids)
        self.assertIn("PPSA01547", tids)
        self.assertTrue(rpc._is_kyty_gta6_cmdline(["/usr/bin/kyty_emulator", "--game", "/games/PPSA38500.zar"], tids))
        self.assertTrue(rpc._is_kyty_gta6_cmdline(["kyty_emulator", "--game", "/games/PPSA01547-app0"], tids))
        self.assertTrue(rpc._is_kyty_gta6_cmdline(["kyty_emulator", "--game", "/games/GTA VI PS5/eboot.bin"], tids))
        self.assertTrue(rpc._is_kyty_gta6_text("KytyPS5 — Grand Theft Auto VI [PPSA38500]", tids))
        self.assertFalse(rpc._is_kyty_gta6_cmdline(["/usr/bin/kyty_emulator", "--game", "/games/PPSA17567.zar"], tids))
        self.assertFalse(rpc._is_kyty_gta6_cmdline(["/usr/bin/kyty_emulator", "--game", "/games/Cyberpunk2077"], tids))
        self.assertFalse(rpc._is_kyty_gta6_cmdline(["/usr/bin/kyty_emulator"], tids))
        self.assertFalse(rpc._is_kyty_gta6_text("KytyPS5 — Astro Bot [PPSA21564]", tids))

        # Runner inference & presence card for KytyPS5
        self.assertEqual(rpc.infer_runner_id({"kyty_emulator"}), "kyty_ps5")
        self.assertEqual(rpc.infer_runner_id({"kyty_emulator.exe"}), "kyty_ps5")
        disp = dict(rpc.DEFAULT_CONFIG["display"], show_runner_logo=True, show_button_2=True, button_2_use_runner=True)
        act = rpc.build_activity(
            disp,
            rpc.DEFAULT_CONFIG["assets"],
            None,
            {},
            None,
            1000,
            buttons_cfg=rpc.DEFAULT_CONFIG["buttons"],
            vise_installed=False,
            detected_runner="kyty_ps5",
            runners_cfg=rpc.DEFAULT_CONFIG["runners"],
        )
        self.assertIsNotNone(act)
        assert act is not None
        self.assertEqual(act["state"], "Playing on KytyPS5")
        self.assertTrue(act["assets"]["large_image"].endswith("runner_kyty_ps5.png"))
        self.assertEqual(act["buttons"][1]["url"], "https://github.com/letilav0/VISE")

        # Existing PS5 config migrates cleanly to include PPSA01547 alongside PPSA38500
        with tempfile.TemporaryDirectory() as td:
            cfg_path = pathlib.Path(td) / "config.json"
            cfg_path.write_text(json.dumps({"ps5": {"enabled": True, "ip": "192.168.1.50", "title_ids": ["PPSA38500"]}}), encoding="utf-8")
            loaded = rpc.load_config(cfg_path)
            self.assertIn("PPSA38500", loaded["ps5"]["title_ids"])
            self.assertIn("PPSA01547", loaded["ps5"]["title_ids"])

        # PS5Bridge recognizes both PPSA38500 and PPSA01547
        bridge = rpc.PS5Bridge({"enabled": True, "ip": "127.0.0.1"})
        self.assertTrue(bridge._is_gta6_title("PPSA38500"))
        self.assertTrue(bridge._is_gta6_title("PPSA01547"))
        self.assertFalse(bridge._is_gta6_title("PPSA03974"))

        # Hotfix Rev 12 includes PPSA01547 in ps5_title_ids_add
        raw_hf = json.loads((REPO_ROOT / "hotfix.json").read_text(encoding="utf-8"))
        sanitized = rpc._sanitize_hotfix(raw_hf)
        self.assertIsNotNone(sanitized)
        assert sanitized is not None
        self.assertGreaterEqual(sanitized["revision"], 12)
        self.assertIn("PPSA01547", sanitized["ps5_title_ids_add"])

    def test_json_file_cache_invalidation_and_audit_regressions(self) -> None:
        # _read_json_file_cached reuses identical object while unchanged, invalidates on edit/delete
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td) / "launcher-config.json"
            p.write_text(json.dumps({"paths": {"dataDir": "/tmp/a"}}), encoding="utf-8")
            first = rpc._read_json_file_cached(p)
            second = rpc._read_json_file_cached(p)
            self.assertIsNotNone(first)
            self.assertIs(first, second)

            p.write_text(json.dumps({"paths": {"dataDir": "/tmp/changed_longer"}}), encoding="utf-8")
            third = rpc._read_json_file_cached(p)
            self.assertIsNotNone(third)
            assert third is not None
            self.assertEqual(third["paths"]["dataDir"], "/tmp/changed_longer")

            p.unlink()
            self.assertIsNone(rpc._read_json_file_cached(p))

        # Luau audit regressions: precomputed preview UVs, shared preview cache, cached tex descriptors, guarded vehicle_shop
        luau_src = (REPO_ROOT / "scripts/discord_rpc.luau").read_text(encoding="utf-8")
        self.assertIn("local PREVIEW_TILE_UVS", luau_src)
        self.assertIn("local function prt_ensure_preview_cache()", luau_src)
        self.assertIn("local function prt_tex(", luau_src)
        self.assertIn("if live.online and cfg.show_activity then\n                mod_shop_last_ts = uptime_s", luau_src)

        # run_status_diagnostics only emits one VISE < 1.0.0 tip (via _inspect_vise_install_health)
        rpc_src = (REPO_ROOT / "gta6_rpc.py").read_text(encoding="utf-8")
        self.assertEqual(rpc_src.count("VISE v1.0.0+ is recommended"), 0)
        self.assertIn("cached_vise_existed", rpc_src)

        # VISE v1.2.0 sprite_budget telemetry in Luau + debug snapshot formatting
        self.assertIn("gui_api.sprite_budget", luau_src)
        self.assertIn("script_sprites_peak", luau_src)
        sb_live = {
            "region": "Vice City",
            "activity": "On Foot",
            "script_sprites": 48,
            "script_sprites_peak": 192,
            "script_sprites_cap": 400,
            "vise_luau_version": "1.2.0",
        }
        sb_payload = rpc.build_feedback_payload(
            "copy_debug", sb_live, {"details": "Exploring Vice City", "state": "Chapter 1"}, [], {}, None
        )
        self.assertEqual(sb_payload["sprite_budget"], "48/400 (peak 192)")
        sb_txt = rpc.format_debug_snapshot_text(sb_payload)
        self.assertIn("- Sprites  : 48/400 (peak 192)", sb_txt)

        # Tequila real launcher-config.json nested discord.enabled detection
        with tempfile.TemporaryDirectory() as td:
            teq_dir = pathlib.Path(td) / "app.tequila.launcher"
            teq_dir.mkdir(parents=True)
            cfg_file = teq_dir / "launcher-config.json"
            cfg_file.write_text(
                json.dumps({"paths": {"larpExe": str(pathlib.Path(td) / "tequila.exe")}, "discord": {"enabled": True}}),
                encoding="utf-8",
            )
            env_key = "APPDATA" if sys.platform == "win32" else "XDG_CONFIG_HOME"
            prev_env = os.environ.get(env_key)
            os.environ[env_key] = td
            try:
                _, _, teq_on = rpc._read_vodka_family_launcher_configs()
                self.assertTrue(teq_on)
                cfg_file.write_text(
                    json.dumps({"paths": {"larpExe": str(pathlib.Path(td) / "tequila.exe")}, "discord": {"enabled": False}}),
                    encoding="utf-8",
                )
                _, _, teq_off = rpc._read_vodka_family_launcher_configs()
                self.assertFalse(teq_off)
            finally:
                if prev_env is None:
                    os.environ.pop(env_key, None)
                else:
                    os.environ[env_key] = prev_env

    def test_custom_images_validation_activity_and_studio_server(self) -> None:
        # URL & image magic-byte validation
        self.assertTrue(rpc._is_valid_custom_image_url("https://files.catbox.moe/abc123.gif"))
        self.assertFalse(rpc._is_valid_custom_image_url("http://insecure.example/a.png"))
        self.assertFalse(rpc._is_valid_custom_image_url("javascript:alert(1)"))
        self.assertFalse(rpc._is_valid_custom_image_url("https://example.com/has space.png"))
        self.assertTrue(rpc._is_expiring_discord_cdn_url("https://cdn.discordapp.com/attachments/1/2/a.png"))
        self.assertFalse(rpc._is_expiring_discord_cdn_url("https://files.catbox.moe/abc123.png"))
        self.assertEqual(rpc._detect_image_extension(b"\x89PNG\r\n\x1a\n" + b"\x00" * 16), ".png")
        self.assertEqual(rpc._detect_image_extension(b"\xff\xd8\xff\xe0" + b"\x00" * 16), ".jpg")
        self.assertEqual(rpc._detect_image_extension(b"GIF89a" + b"\x00" * 16), ".gif")
        self.assertEqual(rpc._detect_image_extension(b"RIFF\x00\x00\x00\x00WEBP" + b"\x00" * 8), ".webp")
        self.assertIsNone(rpc._detect_image_extension(b"MZ\x90\x00not_an_image_at_all"))

        # build_activity with icon_option=6 & character_icon_style=6 (Custom)
        cfg = json.loads((REPO_ROOT / "config.json").read_text(encoding="utf-8"))
        display = dict(cfg["display"])
        display["icon_option"] = 6
        display["character_icon_style"] = 6
        display["show_character_icon"] = True
        custom_imgs = {
            "large": "https://files.catbox.moe/custom_large.gif",
            "jason": "https://files.catbox.moe/custom_jason.png",
            "lucia": "",
            "together": "https://files.catbox.moe/custom_duo.png",
        }
        live_jason = {"online": True, "protagonist": "Jason", "together": False, "activity": "On Foot", "region": "Vice City"}
        act_j = rpc.build_activity(display, cfg["assets"], live_jason, {}, None, 1798400000, custom_images=custom_imgs)
        assert act_j is not None
        self.assertEqual(act_j["assets"]["large_image"], "https://i0.wp.com/files.catbox.moe/custom_large.gif")
        self.assertEqual(act_j["assets"]["small_image"], "https://i0.wp.com/files.catbox.moe/custom_jason.png")
        # Direct non-catbox URLs remain unchanged
        self.assertEqual(rpc._normalize_discord_image_url("https://example.com/pic.png"), "https://example.com/pic.png")
        self.assertEqual(rpc._normalize_discord_image_url("https://files.catbox.moe/x1.png"), "https://i0.wp.com/files.catbox.moe/x1.png")

        # Together custom portrait + Lucia blank gracefully falls back to built-in default portrait
        live_duo = {"online": True, "protagonist": "Jason", "together": True, "activity": "On Foot", "region": "Vice City"}
        act_duo = rpc.build_activity(display, cfg["assets"], live_duo, {}, None, 1798400000, custom_images=custom_imgs)
        assert act_duo is not None
        self.assertEqual(act_duo["assets"]["small_image"], "https://i0.wp.com/files.catbox.moe/custom_duo.png")

        live_lucia = {"online": True, "protagonist": "Lucia", "together": False, "activity": "On Foot", "region": "Vice City"}
        act_l = rpc.build_activity(display, cfg["assets"], live_lucia, {}, None, 1798400000, custom_images=custom_imgs)
        assert act_l is not None
        self.assertEqual(act_l["assets"]["small_image"], "lucia")

        # Custom HTTPS images also work under Official GTA VI App ID
        display_off = dict(display)
        display_off["use_official_app_id"] = True
        act_off = rpc.build_activity(display_off, cfg["assets"], live_jason, {}, None, 1798400000, custom_images=custom_imgs)
        assert act_off is not None
        self.assertEqual(act_off["assets"]["large_image"], "https://i0.wp.com/files.catbox.moe/custom_large.gif")
        self.assertEqual(act_off["assets"]["small_image"], "https://i0.wp.com/files.catbox.moe/custom_jason.png")

        # Studio HTML parity between repo root and docs/custom.html
        self.assertEqual(
            (REPO_ROOT / "custom_studio.html").read_bytes(),
            (REPO_ROOT / "docs/custom.html").read_bytes(),
        )

        # Luau Custom Images phone screen + snapshot helper present
        luau_src = (REPO_ROOT / "scripts/discord_rpc.luau").read_text(encoding="utf-8")
        self.assertIn('elseif mode == "custom_img" then', luau_src)
        self.assertIn("local function capture_custom_rpc_image(", luau_src)
        self.assertIn("custom_img_action = live.custom_img_action", luau_src)

        # Live local CustomImageStudioServer auth + save flow
        import urllib.error
        import urllib.request

        with tempfile.TemporaryDirectory() as td:
            cfg_path = pathlib.Path(td) / "config.json"
            local_cfg = rpc.load_config(cfg_path)
            applied: list[tuple[str, str]] = []
            studio = rpc.CustomImageStudioServer(
                cfg_path,
                lambda: local_cfg,
                preview_getter=lambda: ("Cruising Vice City", "Chapter 1"),
                on_applied=lambda s, u: applied.append((s, u)),
            )
            try:
                url = studio.ensure_started()
                self.assertIn(f"127.0.0.1:{studio.port}", url)
                # Unauthorized API call returns 403
                with self.assertRaises(urllib.error.HTTPError) as ctx_err:
                    urllib.request.urlopen(f"http://127.0.0.1:{studio.port}/api/state", timeout=3)
                self.assertEqual(ctx_err.exception.code, 403)
                ctx_err.exception.close()

                # Authorized GET /api/state works
                req_st = urllib.request.Request(
                    f"http://127.0.0.1:{studio.port}/api/state",
                    headers={"X-Studio-Token": studio.token},
                )
                with urllib.request.urlopen(req_st, timeout=3) as resp:
                    st_body = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(st_body["ok"])
                self.assertEqual(st_body["rpc_line1"], "Cruising Vice City")

                # Authorized POST /api/save persists URL into config.json & triggers callback
                req_sv = urllib.request.Request(
                    f"http://127.0.0.1:{studio.port}/api/save",
                    data=json.dumps({"slot": "large", "url": "https://files.catbox.moe/test99.png"}).encode("utf-8"),
                    method="POST",
                    headers={"Content-Type": "application/json", "X-Studio-Token": studio.token},
                )
                with urllib.request.urlopen(req_sv, timeout=3) as resp:
                    sv_body = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(sv_body["ok"])
                self.assertEqual(sv_body["custom_images"]["large"], "https://files.catbox.moe/test99.png")
                self.assertEqual(applied, [("large", "https://files.catbox.moe/test99.png")])
                reloaded = rpc.load_config(cfg_path)
                self.assertEqual(reloaded["custom_images"]["large"], "https://files.catbox.moe/test99.png")
                self.assertEqual(reloaded["display"]["icon_option"], 6)
            finally:
                studio.stop()

    def test_real_car_logos_detection_live_gxt_and_modes(self):
        vehicles = rpc.load_vehicles(REPO_ROOT / "vehicles.json")
        self.assertGreaterEqual(len(vehicles), 320)
        real_count = sum(1 for v in vehicles.values() if len(v) >= 3 and v[2])
        self.assertEqual(real_count, 179)

        # Spot-check real names (Banshee -> Dodge Viper SRT, Baller ST-D -> Range Rover, Comet Retro -> '88 Porsche 911)
        banshee_hash = "0X4892BE1F9E76DE37"
        self.assertEqual(vehicles[banshee_hash], ("Banshee", "Driving", "Dodge Viper SRT"))

        cfg = rpc.load_config(REPO_ROOT / "config.json")
        disp = dict(cfg["display"])
        disp["show_location"] = True
        disp["show_vehicle"] = True

        # 1. Auto mode + unmodded fictional make ("Bravado") -> stays fictional ("Driving a Banshee")
        live_stock = {
            "online": True, "in_vehicle": True, "vehicle_model": banshee_hash,
            "vehicle_game_name": "Banshee", "vehicle_game_make": "Bravado",
            "activity": "Driving", "region": "Vice City", "protagonist": "Jason",
        }
        act_stock = rpc.build_activity(
            disp, cfg["assets"], live_stock, {}, None, 1000,
            vehicles=vehicles, real_car_logos_installed=False,
        )
        assert act_stock is not None
        self.assertEqual(act_stock["details"], "Driving a Banshee in Vice City")

        # 2. Auto mode + live patched GXT2 make ("Dodge" + "Viper SRT") -> automatic real car name
        live_patched = dict(live_stock, vehicle_game_name="Viper SRT", vehicle_game_make="Dodge")
        act_live = rpc.build_activity(
            disp, cfg["assets"], live_patched, {}, None, 1000,
            vehicles=vehicles, real_car_logos_installed=False,
        )
        assert act_live is not None
        self.assertEqual(act_live["details"], "Driving a Dodge Viper SRT")
        self.assertIn("Vice City", act_live["state"])

        # Year-prefixed live GXT2 ("Porsche" + "'88 911") -> natural "'88 Porsche 911" with "an"
        live_year = dict(live_stock, vehicle_game_name="'88 911", vehicle_game_make="Porsche")
        act_year = rpc.build_activity(
            disp, cfg["assets"], live_year, {}, None, 1000,
            vehicles=vehicles, real_car_logos_installed=False,
        )
        assert act_year is not None
        self.assertEqual(act_year["details"], "Driving an '88 Porsche 911")
        self.assertIn("Vice City", act_year["state"])

        # 3. Auto mode + carswap.dll detected on older VISE (no live GXT2 text) -> uses vehicles.json real name
        live_old_vise = dict(live_stock, vehicle_game_name="", vehicle_game_make="")
        act_fallback = rpc.build_activity(
            disp, cfg["assets"], live_old_vise, {}, None, 1000,
            vehicles=vehicles, real_car_logos_installed=True,
        )
        assert act_fallback is not None
        self.assertEqual(act_fallback["details"], "Driving a Dodge Viper SRT")

        # 4. Mode 2 (Always On) without carswap.dll -> forces real car name
        disp_on = dict(disp, real_car_names=2)
        act_always = rpc.build_activity(
            disp_on, cfg["assets"], live_old_vise, {}, None, 1000,
            vehicles=vehicles, real_car_logos_installed=False,
        )
        assert act_always is not None
        self.assertEqual(act_always["details"], "Driving a Dodge Viper SRT")

        # 5. Mode 3 (Off) even with carswap.dll & live patched make -> forces fictional name
        disp_off = dict(disp, real_car_names=3)
        act_off = rpc.build_activity(
            disp_off, cfg["assets"], live_patched, {}, None, 1000,
            vehicles=vehicles, real_car_logos_installed=True,
        )
        assert act_off is not None
        self.assertEqual(act_off["details"], "Driving a Banshee in Vice City")

        # 6. Disk detection of mods/carswap.dll + mods/carswap/*.carpatch
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            (root / "mods").mkdir()
            (root / "mods" / "carswap.dll").write_bytes(b"MZ")
            # Without .carpatch or carswap.log, inactive
            self.assertIsNone(rpc.detect_real_car_logos_mod([root], use_cache=False))
            (root / "mods" / "carswap").mkdir()
            (root / "mods" / "carswap" / "banshee.carpatch").write_bytes(b"CARPATCH")
            hit = rpc.detect_real_car_logos_mod([root], use_cache=False)
            self.assertEqual(hit, root / "mods" / "carswap.dll")

    def test_custom_radio_detection_groups_audio_headers_and_4tier_progress_bar(self):
        import struct

        # 1. Clean station/song parsing + station group splitting + wheel_text trimming
        st, tt, ar = rpc._clean_custom_radio_fields(
            "My FM | Kavinsky - Nightcall", "Nightcall", "Kavinsky",
            ini_station_name="Vice Synth", radio_hash=rpc.CUSTOM_RADIO_STATION_HASH,
        )
        self.assertEqual((st, tt, ar), ("My FM", "Nightcall", "Kavinsky"))

        st2, tt2, ar2 = rpc._clean_custom_radio_fields(
            "Custom", "Synthwave (2 of 4)", "The Midnight - Sunset",
        )
        self.assertEqual((st2, tt2, ar2), ("Synthwave", "Sunset", "The Midnight"))

        # 2. Pure-stdlib audio duration parser (WAV, FLAC, M4A, CBR MP3)
        with tempfile.TemporaryDirectory() as td:
            d = pathlib.Path(td)
            # WAV: 44100 Hz, 16-bit stereo (byte_rate=176400), 100s data
            wav_p = d / "Nightcall - Kavinsky.wav"
            byte_rate = 176400
            data_sz = byte_rate * 100
            wav_hdr = (
                b"RIFF" + struct.pack("<I", 36 + data_sz) + b"WAVE"
                + b"fmt " + struct.pack("<IHHIIHH", 16, 1, 2, 44100, byte_rate, 4, 16)
                + b"data" + struct.pack("<I", data_sz)
            )
            wav_p.write_bytes(wav_hdr)
            self.assertAlmostEqual(rpc.read_audio_duration_sec(wav_p), 100.0, delta=0.1)

            # FLAC: 44100 Hz, 44100 * 185 samples -> 185.0s
            flac_p = d / "Sunset.flac"
            raw8 = ((44100 & 0xFFFFF) << 44) | (1 << 41) | (15 << 36) | (44100 * 185)
            flac_hdr = b"fLaC" + bytes([0x80, 0x00, 0x00, 0x22]) + (b"\x00" * 10) + raw8.to_bytes(8, "big") + (b"\x00" * 16)
            flac_p.write_bytes(flac_hdr)
            self.assertAlmostEqual(rpc.read_audio_duration_sec(flac_p), 185.0, delta=0.1)

            # M4A (ftyp + moov -> mvhd v0: timescale=1000, duration=215000 -> 215.0s)
            m4a_p = d / "Blinding Lights.m4a"
            ftyp = struct.pack(">I4s", 16, b"ftyp") + b"M4A \x00\x00\x00\x00"
            mvhd_body = b"\x00\x00\x00\x00" + struct.pack(">IIII", 0, 0, 1000, 215000) + (b"\x00" * 12)
            mvhd = struct.pack(">I4s", 8 + len(mvhd_body), b"mvhd") + mvhd_body
            moov = struct.pack(">I4s", 8 + len(mvhd), b"moov") + mvhd
            m4a_p.write_bytes(ftyp + moov)
            self.assertAlmostEqual(rpc.read_audio_duration_sec(m4a_p), 215.0, delta=0.1)

            # CBR MP3: MPEG1 Layer3 128 kbps (br_idx=9 -> 128000 bps), 44100 Hz (sr_idx=0), 160000 bytes -> 10.0s
            mp3_p = d / "Drive.mp3"
            mp3_hdr = bytes([0xFF, 0xFB, 0x90, 0x00]) + (b"\x00" * (160000 - 4))
            mp3_p.write_bytes(mp3_hdr)
            self.assertAlmostEqual(rpc.read_audio_duration_sec(mp3_p), 10.0, delta=0.2)

            # 3. Folder detection + CustomRadioCompanion Tier 2 (state.ini) + Tier 3 (local file) + radio.log fallback
            cr_root = d / "plugins" / "gta6-custom-radio"
            (cr_root / "music").mkdir(parents=True)
            (cr_root / "radio.ini").write_text("station_name=Vice FM\n", encoding="utf-8")
            (cr_root / "music" / "Kavinsky - Nightcall.wav").write_bytes(wav_hdr)
            (cr_root / "state.ini").write_text(
                f"resume_song={cr_root / 'music' / 'Kavinsky - Nightcall.wav'}\nresume_pos=42.0\n",
                encoding="utf-8",
            )
            (cr_root / "radio.log").write_text(
                "[12:00:00] card: [Vice FM] Nightcall - Kavinsky (skip)\n",
                encoding="utf-8",
            )
            self.assertEqual(rpc.detect_custom_radio_dir([d], use_cache=False), cr_root)

            comp = rpc.CustomRadioCompanion(enable_os_media=False)
            comp.set_radio_dir(cr_root)
            now_t = time.time()
            # Tier 2 + Tier 3: state.ini resume_pos (~42s) + local WAV duration (100s)
            rs, rt, ra, pos_s, dur_s, playing = comp.resolve(
                "Custom", "Nightcall", "Kavinsky",
                radio_hash=rpc.CUSTOM_RADIO_STATION_HASH, allow_fetch=False, now_epoch=now_t,
            )
            self.assertEqual((rs, rt, ra), ("Vice FM", "Nightcall", "Kavinsky"))
            self.assertTrue(playing)
            self.assertAlmostEqual(dur_s, 100.0, delta=0.2)
            self.assertGreaterEqual(pos_s, 41.5)
            self.assertLessEqual(pos_s, 46.0)

            # Fresh companion (custom_text=0 / older VISE) falls back to radio.log 'card:' line
            comp_legacy = rpc.CustomRadioCompanion(enable_os_media=False)
            comp_legacy.set_radio_dir(cr_root)
            rs_fb, rt_fb, ra_fb, _, dur_fb, _ = comp_legacy.resolve(
                "Custom", "", "",
                radio_hash=rpc.CUSTOM_RADIO_STATION_HASH, in_vehicle=True, allow_fetch=False, now_epoch=now_t,
            )
            self.assertEqual((rs_fb, rt_fb, ra_fb), ("Vice FM", "Nightcall", "Kavinsky"))
            self.assertAlmostEqual(dur_fb, 100.0, delta=0.2)

            # Once live Luau titles are seen, in-car empty title (e.g. ad break) does NOT resurrect stale log,
            # while on-foot speaker (in_vehicle=False) still falls back cleanly to radio.log.
            _, rt_ad, _, _, _, _ = comp.resolve(
                "Custom", "", "",
                radio_hash=rpc.CUSTOM_RADIO_STATION_HASH, in_vehicle=True, allow_fetch=False, now_epoch=now_t,
            )
            self.assertEqual(rt_ad, "")
            _, rt_foot, ra_foot, _, _, _ = comp.resolve(
                "Custom", "", "",
                radio_hash=rpc.CUSTOM_RADIO_STATION_HASH, in_vehicle=False, allow_fetch=False, now_epoch=now_t,
            )
            self.assertEqual((rt_foot, ra_foot), ("Nightcall", "Kavinsky"))

            # Windows PowerShell 5.1 SMTC helper loads required WinRT runtime assemblies
            self.assertIn("Add-Type -AssemblyName System.Runtime.WindowsRuntime", rpc._WINDOWS_SMTC_PS_SCRIPT)
            self.assertIn("GlobalSystemMediaTransportControlsSessionMediaProperties,Windows.Media.Control,ContentType=WindowsRuntime", rpc._WINDOWS_SMTC_PS_SCRIPT)

            # Tier 4: Cached iTunes/Deezer duration + song anchor produces Listening card with progress bar
            key = rpc._song_cover_cache_key("Blinding Lights", "The Weeknd")
            with rpc._SONG_COVER_LOCK:
                rpc._SONG_COVER_LOADED = True
                prev_d = rpc._SONG_DURATION_CACHE.get(key)
                rpc._SONG_DURATION_CACHE[key] = 200.0
            try:
                cfg = rpc.load_config(REPO_ROOT / "config.json")
                disp = dict(cfg["display"], radio_listening_mode=True, show_elapsed=True)
                live_cr = {
                    "online": True, "in_vehicle": True, "protagonist": "Lucia", "region": "Vice City",
                    "radio_station": "Synthwave FM", "radio_is_custom": True, "radio_hash": 0x12345678,
                    "radio_song_title": "Blinding Lights", "radio_song_artist": "The Weeknd",
                }
                clock: dict[str, object] = {}
                act_cr = rpc.build_activity(
                    disp, cfg["assets"], live_cr, {}, None, 1000,
                    track_clock=clock, custom_radio=comp,
                )
                assert act_cr is not None
                self.assertEqual(act_cr["type"], 2)
                self.assertEqual(act_cr["details"], "Blinding Lights")
                self.assertEqual(act_cr["state"], "The Weeknd")
                self.assertEqual(act_cr["assets"]["large_text"], "Synthwave FM")
                self.assertIn("end", act_cr["timestamps"])
                self.assertAlmostEqual(act_cr["timestamps"]["end"] - act_cr["timestamps"]["start"], 200, delta=2)

                # Tier 1: Simulated live OS SMTC session overrides position & pauses cleanly when paused
                poller = rpc._OSMediaSessionPoller()
                poller._sessions = [{
                    "title": "Blinding Lights", "artist": "The Weeknd",
                    "pos_s": 75.0, "dur_s": 202.0, "playing": True,
                }]
                poller._updated_at = time.time()
                comp._os_poller = poller
                # Prevent real background thread spawn during unit test
                poller.touch = lambda: None  # type: ignore[method-assign]
                rs1, rt1, ra1, p1, d1, pl1 = comp.resolve(
                    "Synthwave FM", "Blinding Lights", "The Weeknd", allow_fetch=False,
                )
                self.assertTrue(pl1)
                self.assertAlmostEqual(d1, 202.0, delta=0.5)
                self.assertGreaterEqual(p1, 74.5)
                self.assertLessEqual(p1, 79.0)

                # When Spotify/SMTC is paused, build_activity does not send a moving end timestamp
                poller._sessions[0]["playing"] = False
                act_paused_music = rpc.build_activity(
                    disp, cfg["assets"], live_cr, {}, None, 1000,
                    track_clock={}, custom_radio=comp,
                )
                assert act_paused_music is not None
                self.assertEqual(act_paused_music["type"], 2)
                self.assertNotIn("end", act_paused_music["timestamps"])
            finally:
                with rpc._SONG_COVER_LOCK:
                    if prev_d is None:
                        rpc._SONG_DURATION_CACHE.pop(key, None)
                    else:
                        rpc._SONG_DURATION_CACHE[key] = prev_d

    def test_web_dashboard_presets_button1_website_and_api(self) -> None:
        # 1. Button 1 defaults to official website & migrates legacy GitHub URL without touching custom URLs
        self.assertEqual(rpc.DEFAULT_CONFIG["buttons"][0]["url"], "https://michaelpopi1.github.io/GTA-VI-Rich-Presence/")
        with tempfile.TemporaryDirectory() as td:
            legacy_cfg = pathlib.Path(td) / "legacy.json"
            legacy_cfg.write_text(json.dumps({
                "buttons": [{"label": "Get GTA VI RPC Mod", "url": "https://github.com/michaelpopi1/GTA-VI-Rich-Presence"}]
            }), encoding="utf-8")
            self.assertEqual(rpc.load_config(legacy_cfg)["buttons"][0]["url"], "https://michaelpopi1.github.io/GTA-VI-Rich-Presence/")

            custom_cfg = pathlib.Path(td) / "custom.json"
            custom_cfg.write_text(json.dumps({
                "buttons": [{"label": "My Site", "url": "https://example.com/my-custom"}]
            }), encoding="utf-8")
            self.assertEqual(rpc.load_config(custom_cfg)["buttons"][0]["url"], "https://example.com/my-custom")

        # 2. Playground preset URL & short-code decoding
        p_url = "https://michaelpopi1.github.io/GTA-VI-Rich-Presence/?preset=sc=custom_radio,ic=postcard,ps=4,rc=1,cp=1,wt=0,mn=1,sp=1,bt=1#playground"
        dec_u = rpc.parse_playground_preset_code(p_url)
        self.assertEqual(dec_u["icon_option"], 5)
        self.assertEqual(dec_u["character_icon_style"], 5)
        self.assertEqual(dec_u["real_car_names"], 2)
        self.assertTrue(dec_u["show_money"])
        self.assertTrue(dec_u["show_speed"])
        self.assertFalse(dec_u["show_wanted"])
        self.assertTrue(dec_u["radio_listening_mode"])

        dec_c = rpc.parse_playground_preset_code("GTA6RPC-v1:ic=14,ps=1,rc=2,cp=0,wt=1,mn=0,sp=0,bt=0")
        self.assertTrue(dec_c["show_runner_logo"])
        self.assertEqual(dec_c["character_icon_style"], 2)
        self.assertEqual(dec_c["real_car_names"], 3)
        self.assertFalse(dec_c["show_chapter"])
        self.assertFalse(dec_c["show_button_1"])

        # 3. 3D Phone App includes Open Web Dashboard action
        luau_src = (REPO_ROOT / "scripts/discord_rpc.luau").read_text(encoding="utf-8")
        self.assertIn('label = "Open Web Controls"', luau_src)
        self.assertIn('arm_web_sync_nonce("open_dashboard")', luau_src)

        # 4. Live Web Dashboard API endpoints (/api/state, /api/display, /api/action) + auth guard
        import urllib.error
        import urllib.request

        with tempfile.TemporaryDirectory() as td:
            cfg_path = pathlib.Path(td) / "config.json"
            local_cfg = rpc.load_config(cfg_path)
            changes: list[dict[str, object]] = []
            studio = rpc.CustomImageStudioServer(
                cfg_path,
                lambda: local_cfg,
                status_getter=lambda: {
                    "app_version": rpc.APP_VERSION,
                    "discord_connected": True,
                    "game_running": True,
                    "detected_runner": "larp",
                    "runner_name": "LarpCity",
                    "vise_installed": True,
                    "vise_version": "1.2.0",
                    "vise_online": True,
                    "real_car_logos": True,
                    "custom_radio": True,
                },
                on_display_changed=lambda upd: changes.append(upd),
            )
            try:
                url = studio.ensure_started(tab="settings")
                self.assertIn("#settings", url)
                self.assertNotIn("&", url)
                headers = {"X-Studio-Token": studio.token, "Content-Type": "application/json"}

                # Unauthorized POST /api/display -> 403
                req_bad = urllib.request.Request(
                    f"http://127.0.0.1:{studio.port}/api/display",
                    data=b'{"updates":{"show_money":true}}',
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with self.assertRaises(urllib.error.HTTPError) as cm:
                    urllib.request.urlopen(req_bad, timeout=3)
                self.assertEqual(cm.exception.code, 403)
                cm.exception.close()

                # Authorized POST /api/display with preset_code + direct update
                req_disp = urllib.request.Request(
                    f"http://127.0.0.1:{studio.port}/api/display",
                    data=json.dumps({"preset_code": "GTA6RPC-v1:ic=2,ps=3,rc=1,mn=1", "updates": {"show_speed": True}}).encode("utf-8"),
                    headers=headers,
                    method="POST",
                )
                with urllib.request.urlopen(req_disp, timeout=3) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(body["ok"])
                self.assertEqual(body["display"]["icon_option"], 3)
                self.assertEqual(body["display"]["character_icon_style"], 4)
                self.assertEqual(body["display"]["real_car_names"], 2)
                self.assertTrue(body["display"]["show_money"])
                self.assertTrue(body["display"]["show_speed"])
                self.assertTrue(changes)

                # Authorized GET /api/state reflects updated display + live status
                req_st = urllib.request.Request(
                    f"http://127.0.0.1:{studio.port}/api/state",
                    headers={"X-Studio-Token": studio.token},
                )
                with urllib.request.urlopen(req_st, timeout=3) as resp:
                    st = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(st["ok"])
                self.assertTrue(st["display"]["show_speed"])
                self.assertTrue(st["status"]["real_car_logos"])
                self.assertTrue(st["status"]["custom_radio"])

                # Authorized POST /api/action debug_snapshot returns formatted spoiler-free text
                req_dbg = urllib.request.Request(
                    f"http://127.0.0.1:{studio.port}/api/action",
                    data=b'{"action":"debug_snapshot"}',
                    headers=headers,
                    method="POST",
                )
                with urllib.request.urlopen(req_dbg, timeout=3) as resp:
                    dbg = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(dbg["ok"])
                self.assertIn("GTA VI Rich Presence Debug Snapshot", dbg["text"])
                self.assertIn("larp", dbg["text"])
            finally:
                studio.stop()

        # Discord IPC READY user profile parsing (PNG, animated GIF + decoration, default avatar)
        u_gif = rpc.DiscordIPC._parse_ready_user({
            "id": "123456789012345678",
            "username": "viceplayer",
            "global_name": "Vice Player",
            "avatar": "a_deadbeef1234",
            "avatar_decoration_data": {"asset": "v2_a_sparkle99"},
        })
        assert u_gif is not None
        self.assertEqual(u_gif["display_name"], "Vice Player")
        self.assertEqual(u_gif["username"], "viceplayer")
        self.assertIn("/123456789012345678/a_deadbeef1234.gif?size=256", u_gif["avatar_url"])
        self.assertIn("/v2_a_sparkle99.png?size=160", u_gif["decoration_url"])

        u_def = rpc.DiscordIPC._parse_ready_user({
            "id": "123456789012345678",
            "username": "plainuser",
            "avatar": None,
            "discriminator": "0",
        })
        assert u_def is not None
        self.assertTrue(u_def["avatar_url"].startswith("https://cdn.discordapp.com/embed/avatars/"))
        self.assertEqual(u_def["decoration_url"], "")
        self.assertIsNone(rpc.DiscordIPC._parse_ready_user({}))

    def test_custom_wallpaper_upload_sync_and_clear(self) -> None:
        import base64
        import urllib.error
        import urllib.request

        import struct
        fake_png = b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR" + struct.pack(">II", 618, 1080) + b"\x08\x06\x00\x00\x00" + b"W" * 48
        fake_blur = b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR" + struct.pack(">II", 128, 224) + b"\x08\x06\x00\x00\x00" + b"B" * 48

        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            cfg_path = root / "config.json"
            scripts1 = root / "runner1" / "bin" / "scripts"
            vise1 = scripts1 / ".data" / "discord_rpc.json"
            vise1.parent.mkdir(parents=True)
            vise1.write_text("{}", encoding="utf-8")

            scripts2 = root / "runner2" / "bin" / "scripts"
            vise2 = scripts2 / ".data" / "discord_rpc.json"
            vise2.parent.mkdir(parents=True)
            vise2.write_text("{}", encoding="utf-8")

            cfg = json.loads(json.dumps(rpc.DEFAULT_CONFIG))
            cfg["paths"]["vise_json"] = str(vise1)
            rpc.save_config(cfg_path, cfg)

            studio = rpc.CustomImageStudioServer(
                cfg_path,
                lambda: cfg,
                vise_path_getter=lambda: vise1,
            )
            try:
                studio.ensure_started(tab="images", anchor="phone-wallpaper")
                self.assertIn("#phone-wallpaper", studio._build_url(tab="images", anchor="phone-wallpaper"))
                headers = {"Content-Type": "application/json", "X-Studio-Token": studio.token}

                # Reject non-PNG payload cleanly
                bad_req = urllib.request.Request(
                    f"http://127.0.0.1:{studio.port}/api/wallpaper",
                    data=json.dumps({"image_b64": base64.b64encode(b"not-a-png").decode("ascii")}).encode("utf-8"),
                    headers=headers,
                    method="POST",
                )
                with self.assertRaises(urllib.error.HTTPError) as ctx:
                    urllib.request.urlopen(bad_req, timeout=3)
                self.assertEqual(ctx.exception.code, 400)
                ctx.exception.close()

                # Upload sharp + blurred PNGs + dynamic accent color (with live ack nonce armed)
                studio.set_wallpaper_ack_nonce("424242")
                ok_req = urllib.request.Request(
                    f"http://127.0.0.1:{studio.port}/api/wallpaper",
                    data=json.dumps({
                        "image_b64": "data:image/png;base64," + base64.b64encode(fake_png).decode("ascii"),
                        "blur_b64": "data:image/png;base64," + base64.b64encode(fake_blur).decode("ascii"),
                        "accent_idx": 7,
                    }).encode("utf-8"),
                    headers=headers,
                    method="POST",
                )
                with urllib.request.urlopen(ok_req, timeout=3) as resp:
                    res = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(res["ok"])
                self.assertTrue(res["has_custom_wallpaper"])
                self.assertGreaterEqual(res["wallpaper_version"], 1)
                self.assertEqual(cfg["custom_wallpaper_accent"], 7)

                # Saved both canonically and into active runner scripts/ + emitted live 1x1 ack + accent PNGs
                self.assertEqual((root / "custom_wallpaper.png").read_bytes(), fake_png)
                self.assertEqual((root / "custom_wallpaper_blur.png").read_bytes(), fake_blur)
                self.assertEqual((scripts1 / "discord_rpc_bg_custom.png").read_bytes(), fake_png)
                self.assertEqual((scripts1 / "discord_rpc_bg_custom_blur.png").read_bytes(), fake_blur)
                ack1 = scripts1 / "discord_rpc_wp_ack_424242_1.png"
                ack1_acc = scripts1 / "discord_rpc_wp_ack_424242_1_a7.png"
                self.assertTrue(ack1.is_file())
                self.assertTrue(ack1_acc.is_file())
                self.assertTrue(ack1.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))

                # Local custom slot PNG mirroring + live slot ack
                self.assertTrue(rpc._save_custom_slot_local_png(cfg_path, cfg, "lucia", fake_png, vise_path=vise1))
                self.assertEqual((scripts1 / "discord_rpc_custom_lucia.png").read_bytes(), fake_png)
                studio._emit_wallpaper_ack([scripts1], slot="lucia")
                self.assertTrue((scripts1 / "discord_rpc_wp_ack_424242_2_slucia.png").is_file())
                self.assertTrue((scripts1 / "discord_rpc_wp_ack_424242_2.png").is_file())

                # Served via GET /custom-wallpaper.png and reported in /api/state
                with urllib.request.urlopen(f"http://127.0.0.1:{studio.port}/custom-wallpaper.png", timeout=3) as resp:
                    self.assertEqual(resp.read(), fake_png)
                st_req = urllib.request.Request(
                    f"http://127.0.0.1:{studio.port}/api/state",
                    headers={"X-Studio-Token": studio.token},
                )
                with urllib.request.urlopen(st_req, timeout=3) as resp:
                    st = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(st["has_custom_wallpaper"])
                self.assertEqual(len(st["buttons"]), 2)

                # Syncing to a second runner folder mirrors both files automatically
                rpc._sync_custom_wallpaper_to_vise(cfg_path, cfg, vise2)
                self.assertEqual((scripts2 / "discord_rpc_bg_custom.png").read_bytes(), fake_png)
                self.assertEqual((scripts2 / "discord_rpc_bg_custom_blur.png").read_bytes(), fake_blur)

                # Clearing removes canonical and active runner files
                clr_req = urllib.request.Request(
                    f"http://127.0.0.1:{studio.port}/api/wallpaper",
                    data=b'{"clear":true}',
                    headers=headers,
                    method="POST",
                )
                with urllib.request.urlopen(clr_req, timeout=3) as resp:
                    clr = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(clr["ok"])
                self.assertFalse(clr["has_custom_wallpaper"])
                self.assertFalse((root / "custom_wallpaper.png").exists())
                self.assertFalse((scripts1 / "discord_rpc_bg_custom.png").exists())
                self.assertFalse((scripts1 / "discord_rpc_bg_custom_blur.png").exists())
            finally:
                studio.stop()

    def test_custom_button_2_validation_and_activity(self) -> None:
        import urllib.error
        import urllib.request

        # Direct validator checks
        ok_b2, err = rpc._sanitize_custom_button_2("Join My Discord", "https://discord.gg/leonida")
        self.assertEqual(err, "")
        self.assertEqual(ok_b2, {"label": "Join My Discord", "url": "https://discord.gg/leonida"})

        self.assertIsNone(rpc._sanitize_custom_button_2("", "https://example.com")[0])
        self.assertIsNone(rpc._sanitize_custom_button_2("x" * 33, "https://example.com")[0])
        self.assertIsNone(rpc._sanitize_custom_button_2("Bad Scheme", "javascript:alert(1)")[0])
        self.assertIsNone(rpc._sanitize_custom_button_2("Has Space", "https://example.com/my page")[0])

        with tempfile.TemporaryDirectory() as td:
            cfg_path = pathlib.Path(td) / "config.json"
            cfg = json.loads(json.dumps(rpc.DEFAULT_CONFIG))
            rpc.save_config(cfg_path, cfg)
            refreshes: list[dict] = []
            studio = rpc.CustomImageStudioServer(
                cfg_path,
                lambda: cfg,
                on_display_changed=lambda applied: refreshes.append(applied),
            )
            try:
                studio.ensure_started(tab="settings")
                headers = {"Content-Type": "application/json", "X-Studio-Token": studio.token}

                # Reject invalid URL via /api/display
                bad = urllib.request.Request(
                    f"http://127.0.0.1:{studio.port}/api/display",
                    data=json.dumps({"button_2": {"label": "My Link", "url": "ftp://nope.test"}}).encode("utf-8"),
                    headers=headers,
                    method="POST",
                )
                with self.assertRaises(urllib.error.HTTPError) as ctx:
                    urllib.request.urlopen(bad, timeout=3)
                self.assertEqual(ctx.exception.code, 400)
                ctx.exception.close()

                # Save valid custom Button 2 + enable show_button_2
                save_req = urllib.request.Request(
                    f"http://127.0.0.1:{studio.port}/api/display",
                    data=json.dumps({
                        "button_2": {"label": "Watch My Stream", "url": "https://twitch.tv/vicecruiser"},
                        "updates": {"show_button_2": True},
                    }).encode("utf-8"),
                    headers=headers,
                    method="POST",
                )
                with urllib.request.urlopen(save_req, timeout=3) as resp:
                    res = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(res["ok"])
                self.assertTrue(res["display"]["show_button_2"])
                self.assertFalse(res["display"]["button_2_use_runner"])
                self.assertEqual(res["buttons"][1]["label"], "Watch My Stream")
                self.assertEqual(res["buttons"][1]["url"], "https://twitch.tv/vicecruiser")
                self.assertTrue(refreshes)

                # Verify Discord activity outputs custom Button 2 even when a runner has a button_url
                act = rpc.build_activity(
                    cfg["display"],
                    cfg["assets"],
                    {"online": True, "region": "Vice City", "activity": "Driving", "protagonist": "Jason"},
                    {},
                    None,
                    1700000000,
                    buttons_cfg=cfg["buttons"],
                    detected_runner="custom_runner",
                    runners_cfg={"custom_runner": {"name": "CustomRunner", "button_label": "Runner Link", "button_url": "https://runner.example.com"}},
                )
                self.assertEqual(len(act["buttons"]), 2)
                self.assertEqual(act["buttons"][1], {"label": "Watch My Stream", "url": "https://twitch.tv/vicecruiser"})

                # Reset Button 2 back to VISE default
                rst_req = urllib.request.Request(
                    f"http://127.0.0.1:{studio.port}/api/display",
                    data=b'{"reset_button_2":true}',
                    headers=headers,
                    method="POST",
                )
                with urllib.request.urlopen(rst_req, timeout=3) as resp:
                    rst = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(rst["ok"])
                self.assertEqual(rst["buttons"][1]["label"], "VISE Script Extender")
                self.assertEqual(rst["buttons"][1]["url"], "https://github.com/letilav0/VISE")
            finally:
                studio.stop()

    def test_custom_radio_dir_property_and_linux_browser_launcher(self) -> None:
        comp = rpc.CustomRadioCompanion(enable_os_media=False)
        self.assertIsNone(comp.radio_dir)
        sample_dir = pathlib.Path("/tmp/gta6-custom-radio-test")
        comp.set_radio_dir(sample_dir)
        self.assertEqual(comp.radio_dir, sample_dir)
        env = rpc._linux_desktop_env()
        self.assertIsInstance(env, dict)

    def test_security_headers_dns_rebinding_and_validators(self) -> None:
        import base64
        import struct
        import urllib.error
        import urllib.request

        # Custom image URL validator rejects non-https, spaces, and loopback targets
        self.assertTrue(rpc._is_valid_custom_image_url("https://files.catbox.moe/abc123.png"))
        self.assertFalse(rpc._is_valid_custom_image_url("http://files.catbox.moe/abc123.png"))
        self.assertFalse(rpc._is_valid_custom_image_url("javascript:alert(1)"))
        self.assertFalse(rpc._is_valid_custom_image_url("https://localhost/test.png"))
        self.assertFalse(rpc._is_valid_custom_image_url("https://127.0.0.1/test.png"))

        # Website security meta tags & custom_studio.html == docs/custom.html parity
        idx_html = (REPO_ROOT / "docs" / "index.html").read_text(encoding="utf-8")
        studio_html = (REPO_ROOT / "custom_studio.html").read_text(encoding="utf-8")
        docs_custom_html = (REPO_ROOT / "docs" / "custom.html").read_text(encoding="utf-8")
        self.assertEqual(studio_html, docs_custom_html)
        self.assertIn('http-equiv="Content-Security-Policy"', idx_html)
        self.assertIn('http-equiv="Content-Security-Policy"', studio_html)
        self.assertIn('name="referrer" content="no-referrer"', studio_html)
        self.assertIn("history.replaceState", studio_html)

        with tempfile.TemporaryDirectory() as td:
            cfg_path = pathlib.Path(td) / "config.json"
            cfg = json.loads(json.dumps(rpc.DEFAULT_CONFIG))
            rpc.save_config(cfg_path, cfg)
            studio = rpc.CustomImageStudioServer(cfg_path, lambda: cfg)
            try:
                studio.ensure_started()
                # Normal request emits hardened security headers
                with urllib.request.urlopen(f"http://127.0.0.1:{studio.port}/", timeout=3) as resp:
                    self.assertEqual(resp.headers.get("X-Content-Type-Options"), "nosniff")
                    self.assertEqual(resp.headers.get("X-Frame-Options"), "DENY")
                    self.assertEqual(resp.headers.get("Referrer-Policy"), "no-referrer")
                    self.assertEqual(resp.headers.get("Cross-Origin-Resource-Policy"), "same-origin")

                # DNS rebinding Host header is rejected with 403
                rebind_req = urllib.request.Request(
                    f"http://127.0.0.1:{studio.port}/",
                    headers={"Host": "evil.example.com"},
                )
                with self.assertRaises(urllib.error.HTTPError) as ctx:
                    urllib.request.urlopen(rebind_req, timeout=3)
                self.assertEqual(ctx.exception.code, 403)
                ctx.exception.close()

                # Cross-origin POST is rejected with 403 even with a token header
                xorig_req = urllib.request.Request(
                    f"http://127.0.0.1:{studio.port}/api/save",
                    data=b'{"slot":"large","url":""}',
                    headers={
                        "Content-Type": "application/json",
                        "X-Studio-Token": studio.token,
                        "Origin": "https://evil.example.com",
                    },
                    method="POST",
                )
                with self.assertRaises(urllib.error.HTTPError) as ctx:
                    urllib.request.urlopen(xorig_req, timeout=3)
                self.assertEqual(ctx.exception.code, 403)
                ctx.exception.close()

                # Oversized >2048x2048 PNG IHDR is rejected with 400
                bomb_png = b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR" + struct.pack(">II", 4096, 4096) + b"\x08\x06\x00\x00\x00" + b"X" * 32
                bomb_req = urllib.request.Request(
                    f"http://127.0.0.1:{studio.port}/api/wallpaper",
                    data=json.dumps({"image_b64": base64.b64encode(bomb_png).decode("ascii")}).encode("utf-8"),
                    headers={"Content-Type": "application/json", "X-Studio-Token": studio.token},
                    method="POST",
                )
                with self.assertRaises(urllib.error.HTTPError) as ctx:
                    urllib.request.urlopen(bomb_req, timeout=3)
                self.assertEqual(ctx.exception.code, 400)
                ctx.exception.close()
            finally:
                studio.stop()

    def test_web_dashboard_phone_app_visibility_live_sync(self) -> None:
        import urllib.request

        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            cfg_path = root / "config.json"
            scripts_dir = root / "runner" / "bin" / "scripts"
            vise_json = scripts_dir / ".data" / "discord_rpc.json"
            vise_json.parent.mkdir(parents=True)
            vise_json.write_text(json.dumps({"cfg": {"show_phone_app": False, "phone_icon_match": False, "web_prefs_rev": 0}}), encoding="utf-8")

            cfg = json.loads(json.dumps(rpc.DEFAULT_CONFIG))
            cfg["paths"]["vise_json"] = str(vise_json)
            rpc.save_config(cfg_path, cfg)

            studio = rpc.CustomImageStudioServer(cfg_path, lambda: cfg, vise_path_getter=lambda: vise_json)
            try:
                studio.ensure_started()
                headers = {"Content-Type": "application/json", "X-Studio-Token": studio.token}

                # /api/state reflects in-game hide (show_phone_app=False) before any web override
                st_req = urllib.request.Request(f"http://127.0.0.1:{studio.port}/api/state", headers={"X-Studio-Token": studio.token})
                with urllib.request.urlopen(st_req, timeout=3) as resp:
                    st = json.loads(resp.read().decode("utf-8"))
                self.assertFalse(st["display"]["show_phone_app"])

                # Re-enabling Show 3D Phone App + Match Icons in Web Dashboard writes scripts/lib/discord_rpc_web_prefs.luau
                upd_req = urllib.request.Request(
                    f"http://127.0.0.1:{studio.port}/api/display",
                    data=json.dumps({"updates": {"show_phone_app": True, "phone_icon_match": True}}).encode("utf-8"),
                    headers=headers,
                    method="POST",
                )
                with urllib.request.urlopen(upd_req, timeout=3) as resp:
                    res = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(res["ok"])
                self.assertTrue(res["display"]["show_phone_app"])
                self.assertTrue(res["display"]["phone_icon_match"])

                prefs_luau = (scripts_dir / "lib" / "discord_rpc_web_prefs.luau").read_text(encoding="utf-8")
                self.assertIn("show_phone_app = true", prefs_luau)
                self.assertIn("phone_icon_match = true", prefs_luau)
                self.assertGreater(cfg["web_prefs_rev"], 0)
            finally:
                studio.stop()

    def test_dashboard_hints_runner_switcher_and_test_rpc(self) -> None:
        import struct
        import urllib.error
        import urllib.request

        # 1. Actionable Fix Hints: empty when healthy, explicit fixes when issues exist
        healthy = rpc._build_dashboard_hints(
            discord_connected=True,
            vise_installed=True,
            tequila_conflict=False,
            coroq_conflict=False,
            vise_path=None,
            check_discord=True,
        )
        self.assertEqual(healthy, [])

        issues = rpc._build_dashboard_hints(
            discord_connected=False,
            vise_installed=False,
            tequila_conflict=True,
            coroq_conflict=True,
            vise_path=None,
            check_discord=True,
        )
        titles = [h["title"] for h in issues]
        self.assertIn("Discord isn't connected yet", titles)
        self.assertIn("Tequila built-in RPC conflict", titles)
        self.assertIn("Coroq built-in Discord status conflict", titles)
        self.assertIn("VISE not detected in your runner folder", titles)

        # Idle daemon (check_discord=False) suppresses false Discord warning
        idle_hints = rpc._build_dashboard_hints(
            discord_connected=False,
            vise_installed=True,
            tequila_conflict=False,
            coroq_conflict=False,
            vise_path=None,
            check_discord=False,
        )
        self.assertEqual(idle_hints, [])

        # 2. Runner path validation: reject relative, '..', system dirs, unrelated dirs
        self.assertIsNone(rpc._resolve_runner_scripts_target("relative/scripts")[0])
        self.assertIsNone(rpc._resolve_runner_scripts_target("/tmp/../etc")[0])
        if sys.platform != "win32":
            self.assertIsNone(rpc._resolve_runner_scripts_target("/etc")[0])

        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            unrelated = root / "random_folder"
            unrelated.mkdir()
            self.assertIsNone(rpc._resolve_runner_scripts_target(str(unrelated))[0])

            # Runner root with bin/vise_core.dll resolves cleanly to bin/scripts
            darner_root = root / "DarnerRunner"
            (darner_root / "native").mkdir(parents=True)
            (darner_root / "native" / "vise_core.dll").write_bytes(b"MZ")
            resolved_sd, err = rpc._resolve_runner_scripts_target(str(darner_root))
            self.assertEqual(err, "")
            self.assertEqual(resolved_sd, (darner_root / "native" / "scripts").resolve() if (darner_root / "native" / "scripts").exists() else darner_root.resolve() / "native" / "scripts")

            # 3. End-to-end 1-Click Runner Switcher + custom wallpaper mirroring + Send Test RPC via /api/action
            cfg_path = root / "config.json"
            fake_png = b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR" + struct.pack(">II", 618, 1080) + b"\x08\x06\x00\x00\x00" + b"W" * 32
            (root / "custom_wallpaper.png").write_bytes(fake_png)
            (root / "custom_wallpaper_blur.png").write_bytes(fake_png)

            cfg = json.loads(json.dumps(rpc.DEFAULT_CONFIG))
            cfg["display"]["enabled"] = False
            rpc.save_config(cfg_path, cfg)

            switched_to: list[pathlib.Path] = []
            studio = rpc.CustomImageStudioServer(
                cfg_path,
                lambda: cfg,
                action_handler=lambda name, payload: switched_to.append(payload["vise_path"]) if name == "runner_switched" else None,
                vise_path_getter=lambda: switched_to[-1] if switched_to else None,
            )
            try:
                studio.ensure_started(tab="status")
                headers = {"Content-Type": "application/json", "X-Studio-Token": studio.token}

                # send_test_rpc rejects cleanly with 400 when RPC is paused (display.enabled == False)
                test_req = urllib.request.Request(
                    f"http://127.0.0.1:{studio.port}/api/action",
                    data=json.dumps({"action": "send_test_rpc"}).encode("utf-8"),
                    headers=headers,
                    method="POST",
                )
                with self.assertRaises(urllib.error.HTTPError) as ctx:
                    urllib.request.urlopen(test_req, timeout=3)
                self.assertEqual(ctx.exception.code, 400)
                body_err = json.loads(ctx.exception.read().decode("utf-8"))
                self.assertIn("paused", body_err["message"].lower())
                ctx.exception.close()

                # install_runner copies full Luau/PNG/lib/SFX bundle + custom wallpaper & switches active vise_json
                inst_req = urllib.request.Request(
                    f"http://127.0.0.1:{studio.port}/api/action",
                    data=json.dumps({"action": "install_runner", "path": str(darner_root)}).encode("utf-8"),
                    headers=headers,
                    method="POST",
                )
                with urllib.request.urlopen(inst_req, timeout=5) as resp:
                    inst = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(inst["ok"])
                target_scripts = darner_root.resolve() / "native" / "scripts"
                self.assertTrue((target_scripts / "discord_rpc.luau").is_file())
                self.assertTrue((target_scripts / "discord_rpc_logo_clean.png").is_file())
                self.assertTrue((target_scripts / "lib" / "discord_rpc_data.luau").is_file())
                self.assertTrue((target_scripts / "lib" / "discord_rpc_web_prefs.luau").is_file())
                self.assertEqual((target_scripts / "discord_rpc_bg_custom.png").read_bytes(), fake_png)
                self.assertEqual(pathlib.Path(cfg["paths"]["vise_json"]), target_scripts / ".data" / "discord_rpc.json")
                self.assertEqual(len(switched_to), 1)

                # list_runners includes our newly installed runner marked active=True & mod_installed=True
                list_req = urllib.request.Request(
                    f"http://127.0.0.1:{studio.port}/api/action",
                    data=json.dumps({"action": "list_runners"}).encode("utf-8"),
                    headers=headers,
                    method="POST",
                )
                with urllib.request.urlopen(list_req, timeout=5) as resp:
                    listed = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(listed["ok"])
                matched = [r for r in listed["runners"] if pathlib.Path(r["path"]).resolve() == target_scripts]
                self.assertEqual(len(matched), 1)
                self.assertTrue(matched[0]["active"])
                self.assertTrue(matched[0]["mod_installed"])
                self.assertTrue(matched[0]["has_vise"])
            finally:
                studio.stop()

    def test_web_dashboard_live_status_and_vise_override_sync(self) -> None:
        import urllib.request

        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            cfg_path = root / "config.json"
            runner_bin = root / "runner" / "bin"
            scripts_dir = runner_bin / "scripts"
            vise_json = scripts_dir / ".data" / "discord_rpc.json"
            vise_json.parent.mkdir(parents=True)
            # Create vise_core.dll without vise-luau.asi so _inspect_vise_install_health produces a real hint
            (runner_bin / "vise_core.dll").write_bytes(b"MZ")
            vise_json.write_text(
                json.dumps({
                    "live": {"online": True, "protagonist": "Lucia", "region": "Vice City", "vise_luau_version": "1.2.0"},
                    "cfg": {"show_money": False, "show_wanted": True, "show_weather": False, "icon_option": 1},
                }),
                encoding="utf-8",
            )

            cfg = json.loads(json.dumps(rpc.DEFAULT_CONFIG))
            cfg["paths"]["vise_json"] = str(vise_json)
            rpc.save_config(cfg_path, cfg)

            # 1. _build_dashboard_hints & collect_dashboard_status with a real vise_path must NEVER raise NameError
            hints = rpc._build_dashboard_hints(
                discord_connected=True,
                vise_installed=True,
                tequila_conflict=False,
                coroq_conflict=False,
                vise_path=vise_json,
                check_discord=True,
            )
            self.assertTrue(any("vise-luau.asi" in h["body"] for h in hints))

            live_st = rpc.collect_dashboard_status(
                cfg_path,
                cfg,
                live_ctx={
                    "discord_connected": True,
                    "game_running": True,
                    "vise_installed": True,
                    "vise_online": True,
                    "vise_version": "1.2.0",
                    "vise_path": str(vise_json),
                    "rpc_line1": "Exploring Vice Beach",
                    "rpc_line2": "Chapter 1",
                },
            )
            self.assertEqual(live_st["app_version"], rpc.APP_VERSION)
            self.assertTrue(live_st["discord_connected"])
            self.assertTrue(live_st["game_running"])
            self.assertTrue(live_st["vise_online"])
            self.assertTrue(any("vise-luau.asi" in h["body"] for h in live_st["hints"]))

            # 2. Standalone dashboard toggle overrides discord_rpc.json & survives config.json reload
            studio = rpc.CustomImageStudioServer(
                cfg_path,
                lambda: cfg,
                status_getter=lambda force=False: rpc.collect_dashboard_status(
                    cfg_path,
                    cfg,
                    live_ctx={
                        "discord_connected": True,
                        "game_running": False,
                        "vise_installed": True,
                        "vise_version": "1.2.0",
                        "vise_path": str(vise_json),
                    },
                ),
                vise_path_getter=lambda: vise_json,
            )
            try:
                studio.ensure_started(tab="settings")
                headers = {"Content-Type": "application/json", "X-Studio-Token": studio.token}

                # GET /api/state returns populated status (never {}) and effective display
                st_req = urllib.request.Request(
                    f"http://127.0.0.1:{studio.port}/api/state?refresh=1",
                    headers={"X-Studio-Token": studio.token},
                )
                with urllib.request.urlopen(st_req, timeout=3) as resp:
                    st_data = json.loads(resp.read().decode("utf-8"))
                self.assertEqual(st_data["status"]["app_version"], rpc.APP_VERSION)
                self.assertTrue(st_data["status"]["discord_connected"])
                self.assertFalse(st_data["display"]["show_money"])
                self.assertTrue(st_data["display"]["show_wanted"])

                # Toggle show_money=True and show_wanted=False in Web Dashboard
                upd_req = urllib.request.Request(
                    f"http://127.0.0.1:{studio.port}/api/display",
                    data=json.dumps({"updates": {"show_money": True, "show_wanted": False}}).encode("utf-8"),
                    headers=headers,
                    method="POST",
                )
                with urllib.request.urlopen(upd_req, timeout=3) as resp:
                    upd_res = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(upd_res["ok"])
                self.assertTrue(upd_res["display"]["show_money"])
                self.assertFalse(upd_res["display"]["show_wanted"])

                # Background daemon reloads config.json and resolves effective display against unchanged discord_rpc.json
                reloaded_cfg = rpc.load_config(cfg_path)
                _, vise_ov = rpc.read_vise_state(vise_json)
                eff, mutated = rpc._resolve_effective_display(reloaded_cfg, vise_ov, mutate_cfg=True)
                self.assertFalse(mutated)
                self.assertTrue(eff["show_money"])
                self.assertFalse(eff["show_wanted"])

                # If user later toggles show_wanted in-game (discord_rpc.json changes True -> False -> ...), in-game wins
                vise_ov_changed = dict(vise_ov, show_wanted=False, show_money=True)
                eff2, mutated2 = rpc._resolve_effective_display(reloaded_cfg, vise_ov_changed, mutate_cfg=True)
                self.assertTrue(mutated2)
                self.assertFalse(eff2["show_wanted"])
                self.assertTrue(eff2["show_money"])
                self.assertNotIn("show_wanted", reloaded_cfg.get("web_overrides", {}))

                # debug_snapshot action works cleanly with vise_path set
                dbg_req = urllib.request.Request(
                    f"http://127.0.0.1:{studio.port}/api/action",
                    data=json.dumps({"action": "debug_snapshot"}).encode("utf-8"),
                    headers=headers,
                    method="POST",
                )
                with urllib.request.urlopen(dbg_req, timeout=3) as resp:
                    dbg = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(dbg["ok"])
                self.assertIn(rpc.APP_VERSION, dbg["text"])
            finally:
                studio.stop()

    def test_weather_transitions_and_clear_labels(self) -> None:
        h_heavy = 0xC989B7CA   # AM_HeavyRain
        h_clear = 0x03B6A39B   # Clear
        h_cloudy = 0x30FDAF5C  # Cloudy
        h_thunder = 0xB677829F # THUNDER (rain=0 in XML)
        h_showers = 0x01596B6E # Showers

        # Clear Skies (day / unknown clock) vs Clear Night (night)
        self.assertEqual(rpc.lookup_weather(h_clear, clock_h=14), "Clear Skies")
        self.assertEqual(rpc.lookup_weather(h_clear, clock_h=6), "Clear Skies")
        self.assertEqual(rpc.lookup_weather(h_clear, clock_h=19), "Clear Night")
        self.assertEqual(rpc.lookup_weather(h_clear, clock_h=2), "Clear Night")
        self.assertEqual(rpc.lookup_weather(h_clear), "Clear Skies")

        # Driving out of Heavy Rain: rain_level drops to 0.0 -> immediately switches to dry next weather
        self.assertEqual(
            rpc.lookup_weather(h_heavy, next_hash=h_clear, rain_level=0.0, clock_h=15),
            "Clear Skies",
        )
        self.assertEqual(
            rpc.lookup_weather(h_heavy, next_hash=h_cloudy, rain_level=0.0, clock_h=22),
            "Cloudy",
        )
        # Driving out of localized heavy rain pocket when next is still heavy rain -> Overcast (not stuck on Heavy Rain)
        self.assertEqual(rpc.lookup_weather(h_heavy, next_hash=h_heavy, rain_level=0.0), "Overcast")
        self.assertEqual(rpc.lookup_weather(h_showers, next_hash=h_showers, rain_level=0.0), "Partly Cloudy")
        # Heavy Rain tapering off (rain_level = 0.20) -> Rain
        self.assertEqual(rpc.lookup_weather(h_heavy, next_hash=h_clear, rain_level=0.20), "Rain")
        # Still actively pouring (rain_level = 0.75) -> stays Heavy Rain
        self.assertEqual(rpc.lookup_weather(h_heavy, next_hash=h_clear, rain_level=0.75), "Heavy Rain")
        # Driving into rain while prev is still Clear -> immediately switches to Heavy Rain / Rain
        self.assertEqual(rpc.lookup_weather(h_clear, next_hash=h_heavy, rain_level=0.45), "Heavy Rain")
        self.assertEqual(rpc.lookup_weather(h_clear, next_hash=0, rain_level=0.60), "Heavy Rain")
        self.assertEqual(rpc.lookup_weather(h_clear, next_hash=0, rain_level=0.25), "Rain")
        # Dry thunderstorm (THUNDER has rain=0.0 in GTA VI) must NOT be downgraded on rain_level=0.0
        self.assertEqual(rpc.lookup_weather(h_thunder, next_hash=h_thunder, rain_level=0.0), "Thunderstorm")
        # Mid-transition dry->dry blend >= 0.50 switches cleanly to next weather
        self.assertEqual(rpc.lookup_weather(h_cloudy, next_hash=h_clear, rain_level=0.0, weather_blend=0.65, clock_h=23), "Clear Night")

        # build_activity wires next_hash, rain_level, weather_blend & clock_h into Discord state line
        disp = dict(rpc.DEFAULT_CONFIG["display"])
        disp["show_weather"] = True
        disp["show_chapter"] = False
        disp["show_mission"] = False
        act = rpc.build_activity(
            disp,
            rpc.DEFAULT_CONFIG["assets"],
            {
                "online": True,
                "protagonist": "Jason",
                "region": "Vice City",
                "weather_hash": h_heavy,
                "weather_next_hash": h_clear,
                "rain_level": 0.0,
                "weather_blend": 0.2,
                "clock_h": 14,
            },
            {}, None, 1000, [], None, vise_installed=True, session_age_s=60.0,
        )
        assert act is not None
        self.assertIn("Clear Skies", act.get("state", ""))
        self.assertNotIn("Heavy Rain", act.get("state", ""))

    def test_watching_tv_and_weather_luau_guards(self) -> None:
        luau_path = REPO_ROOT / "scripts/discord_rpc.luau"
        data_path = REPO_ROOT / "scripts/lib/discord_rpc_data.luau"
        src = luau_path.read_text(encoding="utf-8")
        data_src = data_path.read_text(encoding="utf-8")

        # Must stay under VISE 250 KB cap
        self.assertLess(len(luau_path.read_bytes()), 250_000)
        self.assertLess(len(data_path.read_bytes()), 250_000)

        # Broken scenario-index native must never return
        self.assertNotIn("_GET_SCENARIO_TYPE_OF_POINT_PED_IS_USING", src)
        for token in (
            "TASK::_GET_SCENARIO_POINT_PED_IS_USING",
            "TASK::_GET_SCENARIO_TYPE_OF_POINT",
            "TASK::_GET_SCENARIO_OVERRIDE_HASH",
            "PED::IS_PED_USING_SCENARIO_HASH",
            "CAMERA::IS_GAMEPLAY_CAM_RENDERING",
            "MISC::GET_NEXT_WEATHER_TYPE_HASH_NAME",
            "MISC::GET_RAIN_LEVEL",
            "MISC::GET_CURR_WEATHER_STATE",
            "0xE5B42696",
        ):
            self.assertIn(token, src, f"Missing expected Luau token: {token}")
        for dtok in (
            "Data.WATCHTV_SCENARIO_HASHES",
            "Data.SOFA_SCENARIO_HASHES",
            "prop_am_tv_remote_01a",
            "0xDF6616BB",
            "0xCF871ED7",
        ):
            self.assertIn(dtok, data_src, f"Missing expected Luau data token: {dtok}")

    def test_v203_windows_notice_unified_dashboard_and_update_ack(self) -> None:
        # 1. Legacy Windows PowerShell / WinForms NotifyIcon must never return
        py_src = (REPO_ROOT / "gta6_rpc.py").read_text(encoding="utf-8")
        self.assertNotIn("System.Windows.Forms", py_src)
        self.assertNotIn("NotifyIcon", py_src)
        self.assertNotIn("ShowBalloonTip", py_src)
        self.assertIn("CoInitializeEx", py_src)
        self.assertIn("ShellExecuteW", py_src)

        # 2. Local dashboard URLs never contain '&' (uses #tab / #anchor fragments)
        u_set = rpc._build_dashboard_url(47619, "tok123", tab="settings")
        u_img = rpc._build_dashboard_url(47619, "tok123", tab="images")
        u_wp = rpc._build_dashboard_url(47619, "tok123", tab="images", anchor="phone-wallpaper")
        u_def = rpc._build_dashboard_url(47619, "tok123")
        self.assertEqual(u_set, "http://127.0.0.1:47619/?token=tok123#settings")
        self.assertEqual(u_img, "http://127.0.0.1:47619/?token=tok123#images")
        self.assertEqual(u_wp, "http://127.0.0.1:47619/?token=tok123#phone-wallpaper")
        self.assertEqual(u_def, "http://127.0.0.1:47619/?token=tok123")
        for u in (u_set, u_img, u_wp, u_def):
            self.assertNotIn("&", u)

        # 3. Live daemon dashboard session sharing (same port & token via CLI + fallback when busy)
        with tempfile.TemporaryDirectory() as td:
            td_path = pathlib.Path(td)
            cfg_path = td_path / "config.json"
            local_cfg = rpc.load_config(cfg_path)
            sess_file = rpc._dashboard_session_path(cfg_path)

            probe_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            probe_sock.bind(("127.0.0.1", 0))
            free_pref = int(probe_sock.getsockname()[1])
            probe_sock.close()

            daemon_studio = rpc.CustomImageStudioServer(
                cfg_path,
                lambda: local_cfg,
                preferred_port=free_pref,
                session_file=sess_file,
                idle_timeout_sec=0.0,
            )
            fallback_studio: Optional[rpc.CustomImageStudioServer] = None
            try:
                daemon_studio.ensure_started()
                self.assertEqual(daemon_studio.port, free_pref)
                self.assertTrue(sess_file.is_file())

                probed = rpc._probe_live_dashboard_session(cfg_path)
                self.assertEqual(probed, (free_pref, daemon_studio.token))

                opened_urls: list[str] = []
                orig_open = rpc._open_url_in_browser
                rpc._open_url_in_browser = lambda u: (opened_urls.append(u) or True)  # type: ignore[assignment]
                try:
                    rc = rpc.run_custom_image_studio_cli(cfg_path, default_tab="settings")
                finally:
                    rpc._open_url_in_browser = orig_open  # type: ignore[assignment]
                self.assertEqual(rc, 0)
                self.assertEqual(opened_urls, [f"http://127.0.0.1:{free_pref}/?token={daemon_studio.token}#settings"])

                fallback_studio = rpc.CustomImageStudioServer(
                    cfg_path,
                    lambda: local_cfg,
                    preferred_port=free_pref,
                )
                fallback_studio.ensure_started()
                self.assertGreater(fallback_studio.port, 0)
                self.assertNotEqual(fallback_studio.port, free_pref)
            finally:
                if fallback_studio is not None:
                    fallback_studio.stop()
                daemon_studio.stop()
            self.assertFalse(sess_file.exists())
            self.assertIsNone(rpc._probe_live_dashboard_session(cfg_path))

            # 4. In-game update check ack writes & cleans up 1x1 PNG in scripts/
            scripts_dir = td_path / "runner" / "scripts"
            vise_data = scripts_dir / ".data"
            vise_data.mkdir(parents=True)
            vise_json = vise_data / "discord_rpc.json"
            vise_json.write_text("{}", encoding="utf-8")
            written = rpc._emit_update_check_ack(
                cfg_path,
                local_cfg,
                "654321",
                "ok",
                vise_path=vise_json,
                cleanup_delay_sec=0.15,
            )
            expected_ack = scripts_dir.resolve() / "discord_rpc_upd_ack_654321_ok.png"
            self.assertIn(expected_ack, written)
            self.assertTrue(expected_ack.is_file())
            time.sleep(0.35)
            self.assertFalse(expected_ack.exists())

        # 5. Luau script delivers update check results in-game & stays < 250 KB
        luau_path = REPO_ROOT / "scripts/discord_rpc.luau"
        luau_src = luau_path.read_text(encoding="utf-8")
        self.assertLess(len(luau_path.read_bytes()), 250_000)
        self.assertIn("update_check_nonce", luau_src)
        self.assertIn("discord_rpc_upd_ack_", luau_src)
        self.assertNotIn("Result on desktop.", luau_src)
        self.assertNotIn("Confirmation on desktop.", luau_src)

    def test_aircraft_flying_verbs_hotfix_and_native_classification(self) -> None:
        # 1. Built-in vehicles.json has fixed aircraft & watercraft entries
        vehs = rpc.load_vehicles(REPO_ROOT / "vehicles.json")
        self.assertEqual(vehs["0X6C0088BE0B1440A1"][:2], ("P-996 LAZER", "Flying"))
        self.assertEqual(vehs["0X36D5B35F2DB4DECF"][:2], ("Airmule", "Flying"))
        self.assertEqual(vehs["0X1D2791CEE56C976B"][:2], ("Annihilator", "Flying"))
        self.assertEqual(vehs["0XE056CAF6ED883052"][:2], ("Hydra", "Flying"))
        self.assertEqual(vehs["0X71C465A140565342"][:2], ("Jetmax", "Boating"))
        self.assertEqual(vehs["0X2D3AD15FD56BCBC0"][:2], ("Voyager", "Boating"))
        self.assertEqual(vehs["0X785D0AEFE4DFABBB"][:2], ("Crake", "Boating"))
        self.assertEqual(vehs["0X82626DC593D0A997"][:2], ("DZY 80", "Driving"))
        self.assertEqual(vehs["0XA63BAA8E11CBBCFF"][:2], ("DZY 200", "Driving"))

        # 2. hotfix.json rev >= 15 patches old vehicles tables cleanly
        hf = rpc._sanitize_hotfix(json.loads((REPO_ROOT / "hotfix.json").read_text(encoding="utf-8")))
        assert hf is not None
        self.assertGreaterEqual(hf["revision"], 15)
        stale_vehs = {"0X6C0088BE0B1440A1": ("P-996 LAZER", "Driving", "")}
        rpc.apply_data_hotfix(hf, rpc.load_config(REPO_ROOT / "config.json"), [], stale_vehs, ([], {}))
        self.assertEqual(stale_vehs["0X6C0088BE0B1440A1"][:2], ("P-996 LAZER", "Flying"))
        self.assertEqual(stale_vehs["0XE056CAF6ED883052"][:2], ("Hydra", "Flying"))

        # 3. build_activity formats Flying + "over" for built-in jets, add-on aircraft, and show_vehicle=False
        disp = dict(rpc.DEFAULT_CONFIG["display"])
        disp["show_character"] = False
        act_lazer = rpc.build_activity(
            disp, rpc.DEFAULT_CONFIG["assets"],
            {"online": True, "in_vehicle": True, "vehicle_model": "0x6C0088BE0B1440A1", "activity": "Flying", "region": "Vice City"},
            {}, None, 1000, [], None, vise_installed=True, session_age_s=60.0, vehicles=vehs,
        )
        assert act_lazer is not None
        self.assertEqual(act_lazer["details"], "Flying a P-996 LAZER")
        self.assertIn("Vice City", act_lazer["state"])

        act_hydra = rpc.build_activity(
            disp, rpc.DEFAULT_CONFIG["assets"],
            {"online": True, "in_vehicle": True, "vehicle_model": "0xE056CAF6ED883052", "activity": "Flying", "region": "Bayside"},
            {}, None, 1000, [], None, vise_installed=True, session_age_s=60.0, vehicles=vehs,
        )
        assert act_hydra is not None
        self.assertEqual(act_hydra["details"], "Flying a Hydra over Bayside")

        # Add-on military jet with non-air category still says Flying because VISE reports activity="Flying"
        act_addon = rpc.build_activity(
            disp, rpc.DEFAULT_CONFIG["assets"],
            {
                "online": True, "in_vehicle": True, "vehicle_model": "0x1111222233334444",
                "vehicle_addon_name": "F-22 Raptor", "vehicle_addon_category": "Military",
                "activity": "Flying", "region": "Vice City",
            },
            {}, None, 1000, [], None, vise_installed=True, session_age_s=60.0, vehicles=vehs,
        )
        assert act_addon is not None
        self.assertEqual(act_addon["details"], "Flying an F-22 Raptor")

        # Show Vehicle Name OFF still says "Flying over Vice City"
        disp_noveh = dict(disp, show_vehicle=False)
        act_noveh = rpc.build_activity(
            disp_noveh, rpc.DEFAULT_CONFIG["assets"],
            {"online": True, "in_vehicle": True, "vehicle_model": "", "activity": "Flying", "region": "Vice City"},
            {}, None, 1000, [], None, vise_installed=True, session_age_s=60.0, vehicles=vehs,
        )
        assert act_noveh is not None
        self.assertEqual(act_noveh["details"], "Flying over Vice City")

        # 4. Luau script uses native aircraft/watercraft model checks and stays under 250 KB
        luau_path = REPO_ROOT / "scripts/discord_rpc.luau"
        luau_src = luau_path.read_text(encoding="utf-8")
        self.assertLess(len(luau_path.read_bytes()), 250_000)
        for tok in (
            "VEHICLE::IS_THIS_MODEL_A_PLANE",
            "VEHICLE::IS_THIS_MODEL_A_HELI",
            "VEHICLE::IS_THIS_MODEL_A_BOAT",
            "VEHICLE::_IS_THIS_MODEL_A_JETSKI",
            "VEHICLE::IS_THIS_MODEL_A_BICYCLE",
            "VEHICLE::IS_THIS_MODEL_A_BIKE",
        ):
            self.assertIn(tok, luau_src, f"Missing Luau native check: {tok}")

    def test_report_inbox_worker_contract_and_local_receipt_tracking(self) -> None:
        # 1. Worker source & wrangler.toml expose ReportInbox SQLite DO, constant-time admin auth, and /report-status
        w_src = (REPO_ROOT / "worker/feedback-worker.js").read_text(encoding="utf-8")
        w_toml = (REPO_ROOT / "worker/wrangler.toml").read_text(encoding="utf-8")
        self.assertIn("export class ReportInbox extends DurableObject", w_src)
        self.assertIn("crypto.subtle.timingSafeEqual", w_src)
        self.assertIn("crypto.getRandomValues", w_src)
        self.assertNotIn("Math.random()", w_src)
        self.assertIn('"/admin/reports"', w_src)
        self.assertIn('"/report-status"', w_src)
        self.assertIn('name = "REPORT_INBOX"', w_toml)
        self.assertIn('new_sqlite_classes = ["ReportInbox"]', w_toml)

        # 2. Local anonymous receipt tracking persists valid RPC-XXXXX IDs and exposes them via /api/state
        with tempfile.TemporaryDirectory() as td:
            cfg_path = pathlib.Path(td) / "config.json"
            local_cfg = rpc.load_config(cfg_path)
            self.assertFalse(rpc._record_submitted_report(cfg_path, "invalid-id", "bug_report"))
            self.assertTrue(rpc._record_submitted_report(cfg_path, "rpc-7k3m9", "wrong_location"))
            self.assertTrue(rpc._record_submitted_report(cfg_path, "RPC-4P2QW", "bug_report"))
            recs = rpc._load_submitted_reports(cfg_path)
            self.assertEqual([r["id"] for r in recs], ["RPC-4P2QW", "RPC-7K3M9"])

            import urllib.request
            studio = rpc.CustomImageStudioServer(cfg_path, lambda: local_cfg)
            try:
                studio.ensure_started()
                req = urllib.request.Request(
                    f"http://127.0.0.1:{studio.port}/api/state",
                    headers={"X-Studio-Token": studio.token},
                )
                with urllib.request.urlopen(req, timeout=3) as resp:
                    st = json.loads(resp.read().decode("utf-8"))
                self.assertTrue(st["ok"])
                self.assertEqual([r["id"] for r in st["submitted_reports"]], ["RPC-4P2QW", "RPC-7K3M9"])
            finally:
                studio.stop()

    def test_expanded_runner_save_layouts_and_stale_phone_guard(self) -> None:
        # 1. Expanded save layouts (e.g. Suspect/native <runner>/saves/<user>/<container>/SARC*/v*/0) beat older saves
        import struct

        def _make_asav(title: str, pct: float) -> bytes:
            buf = bytearray(0x164)
            buf[0:4] = b"ASAV"
            enc = title.encode("utf-16le")
            buf[0x28 : 0x28 + len(enc)] = enc
            struct.pack_into("<f", buf, 0x158, pct)
            return bytes(buf)

        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            old_dir = root / "old_larp" / "data"
            old_save = old_dir / "title1" / "saves" / "u1" / "c1" / "SARC0" / "v1" / "0"
            old_save.parent.mkdir(parents=True)
            old_save.write_bytes(_make_asav("(Autosave) Down to Earth", 14.8))
            os.utime(old_save, (1700000000, 1700000000))

            new_dir = root / "Suspect" / "native"
            new_save = new_dir / "saves" / "u1" / "c1" / "SARC1" / "v2" / "0"
            new_save.parent.mkdir(parents=True)
            new_save.write_bytes(_make_asav("Company Cars", 69.0))
            os.utime(new_save, (1750000000, 1750000000))

            info = rpc.read_latest_save_info([old_dir, new_dir])
            self.assertEqual(info.get("mission"), "Company Cars")
            self.assertAlmostEqual(float(info.get("completion_pct") or 0.0), 69.0, places=1)

        # 2. Luau guards phone.is_open() against stale VISE state using live ped_phone_active
        luau_path = REPO_ROOT / "scripts/discord_rpc.luau"
        luau_src = luau_path.read_text(encoding="utf-8")
        self.assertLess(len(luau_path.read_bytes()), 250_000)
        self.assertIn("if not ped_phone_checked or ped_phone_active or phone_rt_active then", luau_src)

    def test_zero_pii_report_diagnostics_pre_phone_capture_and_opt_out(self) -> None:
        # 1. Worker supports new categories, diag SQLite migration, quick replies, and Copy Triage Bundle
        w_src = (REPO_ROOT / "worker/feedback-worker.js").read_text(encoding="utf-8")
        for tok in (
            "rpc_not_showing",
            "wrong_mission",
            "ALTER TABLE reports ADD COLUMN diag",
            "QUICK_REPLIES",
            "copyTriageBtn",
        ):
            self.assertIn(tok, w_src, f"Missing worker reporting token: {tok}")

        # 2. Save-source tag & diagnostics summary NEVER leak usernames or local paths
        secret_win = pathlib.Path(r"C:\Users\secret_alice\AppData\Local\Suspect\native\saves\u1\c1\SARC0\v1\0")
        secret_lin = pathlib.Path("/home/secret_bob/.local/share/vodka-continued/data/t1/saves/u1/c1/SARC0/v1/0")
        self.assertEqual(rpc._classify_save_source_tag(secret_win), "suspect")
        self.assertEqual(rpc._classify_save_source_tag(secret_lin), "vodka_continued")
        diag = rpc._build_safe_diagnostics_line(
            discord_connected=False,
            game_running=True,
            vise_online=True,
            rpc_enabled=True,
            save_info={"source_tag": "suspect", "completion_pct": 69.0, "mtime": time.time() - 120},
            vise_live={"in_vehicle": True, "phone_open": False, "in_cutscene": False, "story_chapter": 4, "weather_hash": 0x03B6A39B, "rain_level": 0.0},
            real_car_logos=True,
        )
        self.assertNotIn("secret_alice", diag)
        self.assertNotIn("secret_bob", diag)
        self.assertIn("DC:Off", diag)
        self.assertIn("Save:suspect:69.0%", diag)
        self.assertIn("ch=4", diag)
        self.assertIn("rcl=1", diag)

        # 3. Pre-phone activity & card are preserved when reporting from inside the 3D Phone App
        fb = rpc.build_feedback_payload(
            "wrong_activity",
            {"activity": "On Foot", "pre_phone_activity": "Watching TV", "phone_open": True, "region": "Vice City", "x": 100.0, "y": 200.0, "z": 5.0},
            {"details": "On the Phone in Vice City", "state": "Chapter 3"},
            [], {}, None, detected_runner="suspect", diag=diag,
            pre_phone_card=("Exploring Vice City", "Chapter 3"),
        )
        self.assertEqual(fb["activity"], "Watching TV")
        self.assertEqual(fb["rpc_line1"], "Exploring Vice City")
        self.assertEqual(fb["diag"], diag)

        # 4. Luau snapshots pre_phone_activity before opening the 3D Phone App and stays < 250 KB
        luau_path = REPO_ROOT / "scripts/discord_rpc.luau"
        luau_src = luau_path.read_text(encoding="utf-8")
        self.assertLess(len(luau_path.read_bytes()), 250_000)
        self.assertIn("pre_phone_activity", luau_src)
        self.assertIn("feedback_nonce", luau_src)
        self.assertIn("discord_rpc_fb_ack_", luau_src)

        # 5. Screenshot support in Worker + Studio UI + in-game feedback ack
        for tok in ("parseValidatedScreenshot", "MAX_SCREENSHOT_BYTES", "getScreenshot", "img-src 'self' blob:", "new FormData()"):
            self.assertIn(tok, w_src, f"Missing worker screenshot token: {tok}")
        studio_src = (REPO_ROOT / "custom_studio.html").read_text(encoding="utf-8")
        for tok in ("fbDiagList", "fbShotInput", "compressReportScreenshot", "height: 34px;"):
            self.assertIn(tok, studio_src, f"Missing studio UI token: {tok}")
        with tempfile.TemporaryDirectory() as td:
            td_p = pathlib.Path(td)
            cfg_p = td_p / "config.json"
            s_dir = td_p / "runner" / "scripts"
            v_data = s_dir / ".data"
            v_data.mkdir(parents=True)
            v_json = v_data / "discord_rpc.json"
            v_json.write_text("{}", encoding="utf-8")
            written = rpc._emit_feedback_ack(cfg_p, rpc.load_config(cfg_p), "778899", "ok", vise_path=v_json, cleanup_delay_sec=0.15)
            expected = s_dir.resolve() / "discord_rpc_fb_ack_778899_ok.png"
            self.assertIn(expected, written)
            self.assertTrue(expected.is_file())
            time.sleep(0.35)
            self.assertFalse(expected.exists())

    def test_americas_launcher_and_build_hopping_and_sync_all(self) -> None:
        import hashlib
        import tarfile
        import zipfile
        from unittest import mock

        with tempfile.TemporaryDirectory() as td:
            td_p = pathlib.Path(td)
            xdg_data = td_p / "xdg_data"
            xdg_cfg = td_p / "xdg_cfg"
            al_dir = xdg_data / "AmericasLauncher"
            al_dir.mkdir(parents=True)
            custom_root = td_p / "custom_runners"
            darner_dir = custom_root / "Darner"
            (darner_dir / "scripts").mkdir(parents=True)
            (darner_dir / "vise_core.dll").write_bytes(b"MZ")
            vc_dir = xdg_data / "vodka-continued"
            (vc_dir / "scripts" / ".data").mkdir(parents=True)
            (vc_dir / "vise_core.dll").write_bytes(b"MZ")
            (vc_dir / "scripts" / "discord_rpc.luau").write_text("-- old vc\n", encoding="utf-8")
            vc_json = vc_dir / "scripts" / ".data" / "discord_rpc.json"
            vc_json.write_text('{"live":{"online":true}}', encoding="utf-8")

            larp_dir = td_p / "Larp" / "bin"
            (larp_dir / "scripts" / ".data").mkdir(parents=True)
            (larp_dir / "vise_core.dll").write_bytes(b"MZ")
            (larp_dir / "scripts" / "discord_rpc.luau").write_text("-- old larp\n", encoding="utf-8")
            larp_json = larp_dir / "scripts" / ".data" / "discord_rpc.json"
            larp_json.write_text('{"live":{"online":false}}', encoding="utf-8")

            al_cfg = {
                "CustomRunnersDir": str(custom_root),
                "VodkaContinuedDir": str(vc_dir),
                "DiscordRpcEnabled": True,
                "SelectedRunnerId": "vodka_continued",
                "LinkedRunners": {"extra": {"path": str(larp_dir)}},
            }
            (al_dir / "config.json").write_text(json.dumps(al_cfg), encoding="utf-8")

            fake_home = td_p / "home"
            fake_home.mkdir(parents=True)
            env_patch = {
                "HOME": str(fake_home),
                "USERPROFILE": str(fake_home),
                "XDG_DATA_HOME": str(xdg_data),
                "XDG_CONFIG_HOME": str(xdg_cfg),
            }
            inst_dir = td_p / "installed_bridge"
            (inst_dir / "scripts" / "lib").mkdir(parents=True)
            (inst_dir / "scripts" / "discord_rpc.luau").write_text("-- fresh v2.1\n", encoding="utf-8")
            (inst_dir / "scripts" / "lib" / "discord_rpc_data.luau").write_text("return {v=2}\n", encoding="utf-8")
            (inst_dir / "scripts" / "lib" / "discord_rpc_web_prefs.luau").write_text("return {show_phone_app=true}\n", encoding="utf-8")
            with mock.patch.dict(os.environ, env_patch, clear=False), mock.patch.object(rpc, "SCRIPT_DIR", inst_dir):
                rpc._JSON_FILE_CACHE.clear()
                al_dirs, al_rpc_on, sel_id = rpc._read_americas_launcher_config()
                self.assertTrue(al_rpc_on)
                self.assertEqual(sel_id, "vodka_continued")
                al_resolved = {p.resolve() for p in al_dirs if p.exists()}
                self.assertIn(darner_dir.resolve(), al_resolved)
                self.assertIn(vc_dir.resolve(), al_resolved)
                self.assertIn(larp_dir.resolve(), al_resolved)

                # Build-hopping: explicit config points to Larp, but live running runner is vodka-continued -> must switch!
                picked = rpc.detect_vise_json(str(larp_json), runner_dirs=[vc_dir])
                self.assertEqual(picked.resolve(), vc_json.resolve())
                # When idle (no runner_dirs), explicit config path is still honored
                idle_picked = rpc.detect_vise_json(str(larp_json), runner_dirs=None)
                self.assertEqual(idle_picked.resolve(), larp_json.resolve())

                # Diagnostics & hints report Americas Launcher RPC conflict
                diag = rpc._build_safe_diagnostics_line(
                    discord_connected=True,
                    game_running=True,
                    vise_online=True,
                    vise_live={"in_vehicle": False},
                    americas_conflict=True,
                )
                self.assertIn("al_rpc=1", diag)
                hints = rpc._build_dashboard_hints(
                    discord_connected=True,
                    vise_installed=True,
                    tequila_conflict=False,
                    coroq_conflict=False,
                    americas_conflict=True,
                )
                self.assertTrue(any("Americas Launcher" in h["title"] for h in hints))

                # Sync All Runners copies mod bundle to all detected VISE runners while preserving web_prefs
                cfg_p = inst_dir / "config.json"
                cfg = rpc.load_config(cfg_p)
                cfg["paths"]["vise_json"] = str(larp_json)
                rpc.save_config(cfg_p, cfg)

                # Pre-create user custom web_prefs in vodka-continued so we prove sync preserves it
                (vc_dir / "scripts" / "lib").mkdir(parents=True, exist_ok=True)
                (vc_dir / "scripts" / "lib" / "discord_rpc_web_prefs.luau").write_text("return {show_phone_app=false}\n", encoding="utf-8")

                ok_sa, msg_sa, cnt_sa, _ = rpc._sync_mod_to_all_runners(cfg_p, cfg)
                self.assertTrue(ok_sa, msg_sa)
                self.assertGreaterEqual(cnt_sa, 3)
                self.assertEqual((darner_dir / "scripts" / "discord_rpc.luau").read_text(encoding="utf-8"), "-- fresh v2.1\n")
                self.assertEqual((vc_dir / "scripts" / "discord_rpc.luau").read_text(encoding="utf-8"), "-- fresh v2.1\n")
                self.assertEqual((larp_dir / "scripts" / "discord_rpc.luau").read_text(encoding="utf-8"), "-- fresh v2.1\n")
                self.assertIn("show_phone_app=false", (vc_dir / "scripts" / "lib" / "discord_rpc_web_prefs.luau").read_text(encoding="utf-8"))

                # Self-updater: checksum parsing, archive safety, and full verified update preserving config/wallpaper
                parsed_sums = rpc._parse_sha256sums(
                    f"{'a' * 64}  gta6-discord-rpc-linux.tar.gz\n{'B' * 64} *./gta6-discord-rpc-windows-x64.zip\ninvalid  bad.zip\n"
                )
                self.assertEqual(parsed_sums["gta6-discord-rpc-linux.tar.gz"], "a" * 64)
                self.assertEqual(parsed_sums["gta6-discord-rpc-windows-x64.zip"], "b" * 64)
                self.assertNotIn("bad.zip", parsed_sums)

                # Reject Zip-Slip & bad SHA-256
                slip_zip = td_p / "slip.zip"
                with zipfile.ZipFile(slip_zip, "w") as zf:
                    zf.writestr("../escape.txt", "pwn")
                slip_sha = hashlib.sha256(slip_zip.read_bytes()).hexdigest()
                with self.assertRaises(ValueError):
                    rpc._verify_and_extract_release_archive(slip_zip, "0" * 64, td_p / "out_bad_sha")
                with self.assertRaises(ValueError):
                    rpc._verify_and_extract_release_archive(slip_zip, slip_sha, td_p / "out_slip")

                # Reject tar symlink
                sym_tar = td_p / "sym.tar.gz"
                with tarfile.open(sym_tar, "w:gz") as tf:
                    ti = tarfile.TarInfo("evil_link")
                    ti.type = tarfile.SYMTYPE
                    ti.linkname = "/etc/passwd"
                    tf.addfile(ti)
                sym_sha = hashlib.sha256(sym_tar.read_bytes()).hexdigest()
                with self.assertRaises(ValueError):
                    rpc._verify_and_extract_release_archive(sym_tar, sym_sha, td_p / "out_sym")

                # Build valid OS-matching release archive and run perform_self_update end-to-end
                want_asset = "gta6-discord-rpc-windows-x64.zip" if sys.platform == "win32" else "gta6-discord-rpc-linux.tar.gz"
                stage = td_p / "rel_stage"
                (stage / "scripts" / "lib").mkdir(parents=True)
                (stage / "gta6_rpc.py").write_text("# updated bridge v9.9.9\n", encoding="utf-8")
                (stage / "custom_studio.html").write_text("<html>v9.9.9</html>", encoding="utf-8")
                (stage / "config.json").write_text('{"application_id":"OVERWRITE_BAD"}', encoding="utf-8")
                (stage / "scripts" / "discord_rpc.luau").write_text("-- updated luau v9.9.9\n", encoding="utf-8")
                (stage / "scripts" / "lib" / "discord_rpc_data.luau").write_text("return {v=9}\n", encoding="utf-8")
                (stage / "scripts" / "lib" / "discord_rpc_web_prefs.luau").write_text("return {show_phone_app=true}\n", encoding="utf-8")

                archive_src = td_p / want_asset
                if want_asset.endswith(".zip"):
                    with zipfile.ZipFile(archive_src, "w") as zf:
                        for f in stage.rglob("*"):
                            if f.is_file():
                                zf.write(f, f.relative_to(stage).as_posix())
                else:
                    with tarfile.open(archive_src, "w:gz") as tf:
                        for f in stage.rglob("*"):
                            if f.is_file():
                                tf.add(f, arcname=f.relative_to(stage).as_posix())
                good_sha = hashlib.sha256(archive_src.read_bytes()).hexdigest()
                sums_txt = f"{good_sha}  {want_asset}\n"

                # Preserve user custom wallpaper & config.json across update
                (inst_dir / "custom_wallpaper.png").write_bytes(b"\x89PNGKEEPME")
                orig_cfg_text = cfg_p.read_text(encoding="utf-8")
                rel_meta = {
                    "tag_name": "v9.9.9",
                    "html_url": "https://github.com/michaelpopi1/GTA-VI-Rich-Presence/releases/tag/v9.9.9",
                    "assets": [
                        {
                            "name": want_asset,
                            "browser_download_url": f"https://github.com/michaelpopi1/GTA-VI-Rich-Presence/releases/download/v9.9.9/{want_asset}",
                        },
                        {
                            "name": "SHA256SUMS.txt",
                            "browser_download_url": "https://github.com/michaelpopi1/GTA-VI-Rich-Presence/releases/download/v9.9.9/SHA256SUMS.txt",
                        },
                    ],
                }

                def _fake_dl(url: str, dest: pathlib.Path, *, max_bytes: int, timeout: float = 30.0) -> None:
                    if url.endswith("SHA256SUMS.txt"):
                        dest.write_text(sums_txt, encoding="utf-8")
                    else:
                        dest.write_bytes(archive_src.read_bytes())

                with mock.patch.object(rpc, "UPDATE_STATE_PATH", inst_dir / ".update_state.json"):
                    ok_u, msg_u, meta_u = rpc.perform_self_update(
                        cfg_p,
                        cfg,
                        schedule_restart=False,
                        target_dir=inst_dir,
                        release_data=rel_meta,
                        downloader=_fake_dl,
                    )
                self.assertTrue(ok_u, msg_u)
                self.assertTrue(meta_u.get("updated"))
                self.assertEqual(meta_u.get("version"), "9.9.9")
                self.assertEqual((inst_dir / "gta6_rpc.py").read_text(encoding="utf-8"), "# updated bridge v9.9.9\n")
                self.assertEqual((inst_dir / "custom_studio.html").read_text(encoding="utf-8"), "<html>v9.9.9</html>")
                self.assertEqual(cfg_p.read_text(encoding="utf-8"), orig_cfg_text)
                self.assertEqual((inst_dir / "custom_wallpaper.png").read_bytes(), b"\x89PNGKEEPME")
                self.assertEqual((vc_dir / "scripts" / "discord_rpc.luau").read_text(encoding="utf-8"), "-- updated luau v9.9.9\n")
                self.assertIn("show_phone_app=false", (vc_dir / "scripts" / "lib" / "discord_rpc_web_prefs.luau").read_text(encoding="utf-8"))

                # Refuse untrusted download URL
                bad_rel = dict(rel_meta)
                bad_rel["assets"] = [
                    {"name": want_asset, "browser_download_url": f"https://evil.example.com/{want_asset}"},
                    {"name": "SHA256SUMS.txt", "browser_download_url": "https://evil.example.com/SHA256SUMS.txt"},
                ]
                ok_bad, msg_bad, _ = rpc.perform_self_update(
                    cfg_p, cfg, schedule_restart=False, target_dir=inst_dir, release_data=bad_rel, downloader=_fake_dl
                )
                self.assertFalse(ok_bad)
                self.assertIn("untrusted", msg_bad.lower())

                # One-time restart token handoff
                rpc._write_restart_token_handoff(cfg_p, "test_handoff_token_123456")
                self.assertEqual(rpc._consume_restart_token_handoff(cfg_p), "test_handoff_token_123456")
                self.assertIsNone(rpc._consume_restart_token_handoff(cfg_p))

    def test_batch3_gallery_crop_fps_and_playing_heartbeat(self) -> None:
        import struct
        import zlib
        from unittest import mock

        # 1. Pure-stdlib PNG center-square cropper (16x8 RGBA -> 8x8 RGBA preserving center pixels)
        w, h = 16, 8
        raw_scanlines = bytearray()
        for y in range(h):
            raw_scanlines.append(0)  # filter None
            for x in range(w):
                # Left/right margins red, center 8x8 strip green
                if 4 <= x < 12:
                    raw_scanlines.extend(bytes((10, 220, 30, 255)))
                else:
                    raw_scanlines.extend(bytes((220, 10, 10, 255)))
        ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)
        wide_png = (
            rpc._PNG_MAGIC
            + rpc._png_chunk(b"IHDR", ihdr)
            + rpc._png_chunk(b"IDAT", zlib.compress(bytes(raw_scanlines)))
            + rpc._png_chunk(b"IEND", b"")
        )
        sq_png = rpc._center_crop_png_square(wide_png)
        self.assertEqual(rpc._png_dimensions(sq_png), (8, 8))
        # Already-square PNG returned untouched
        self.assertEqual(rpc._center_crop_png_square(sq_png), sq_png)

        # 2. GTA VI In-Game Phone Gallery ASAV PHOTO parser (GA411 wide + GA811 square)
        with tempfile.TemporaryDirectory() as td:
            td_p = pathlib.Path(td)
            storage = td_p / "data" / "7952987A" / "storage"
            storage.mkdir(parents=True)
            fake_jpg_wide = b"\xff\xd8\xff\xe0" + b"\x11" * 180 + b"\xff\xd9"
            fake_jpg_sq = b"\xff\xd8\xff\xe0" + b"\x22" * 150 + b"\xff\xd9"
            meta_wide = json.dumps({"uid": "99887766", "creat": 1798500123, "width": 960, "height": 536, "size": len(fake_jpg_wide)}).encode("utf-8")
            meta_sq = json.dumps({"uid": "99887766", "creat": 1798500123, "width": 536, "height": 536, "size": len(fake_jpg_sq)}).encode("utf-8")
            (storage / "GA411_99887766").write_bytes(b"ASAV" + b"\x00" * 392 + fake_jpg_wide + b"JSON" + meta_wide + b"\x00")
            (storage / "GA811_99887766").write_bytes(b"ASAV" + b"\x00" * 392 + fake_jpg_sq + b"JSON" + meta_sq + b"\x00")

            cfg = dict(rpc.DEFAULT_CONFIG)
            cfg["paths"] = dict(rpc.DEFAULT_CONFIG["paths"])
            cfg["paths"]["larp_data_dir"] = str(td_p / "data")
            photos = rpc._scan_ingame_phone_gallery(cfg)
            self.assertEqual(len(photos), 1)
            self.assertEqual(photos[0]["uid"], "99887766")
            self.assertTrue(photos[0]["has_wide"])
            self.assertTrue(photos[0]["has_square"])
            self.assertEqual(photos[0]["created_at"], 1798500123)
            self.assertNotIn("path", photos[0])
            self.assertEqual(rpc._find_gallery_photo_bytes(cfg, "99887766", kind="wide"), fake_jpg_wide)
            self.assertEqual(rpc._find_gallery_photo_bytes(cfg, "99887766", kind="square"), fake_jpg_sq)
            self.assertIsNone(rpc._find_gallery_photo_bytes(cfg, "../etc/passwd", kind="square"))

        # 3. Live FPS display toggle (OFF by default, appends "<N> FPS" when ON)
        base_disp = dict(rpc.DEFAULT_CONFIG["display"])
        self.assertFalse(base_disp["show_fps"])
        sample_live = {"online": True, "protagonist": "Jason", "activity": "On Foot", "region": "Vice City", "fps": 72}
        act_off = rpc.build_activity(base_disp, rpc.DEFAULT_CONFIG["assets"], sample_live, {}, None, 1700000000)
        self.assertNotIn("72 FPS", str(act_off.get("state") or ""))
        disp_on = dict(base_disp, show_fps=True)
        act_on = rpc.build_activity(disp_on, rpc.DEFAULT_CONFIG["assets"], sample_live, {}, None, 1700000000)
        self.assertIn("72 FPS", str(act_on.get("state") or ""))

        # 4. Transparent Active Player Heartbeat (ephemeral session ID, non-blocking, clean exit)
        hb = rpc._ActivePlayerHeartbeat()
        sent: list[tuple[str, bool]] = []
        with mock.patch.object(hb, "_send_async", side_effect=lambda pid, pl: sent.append((pid, pl))):
            hb.update(game_running=True, enabled=True)
            self.assertEqual(len(sent), 1)
            first_pid, first_pl = sent[0]
            self.assertTrue(first_pl)
            self.assertEqual(len(first_pid), 32)
            # Immediate re-poll does not spam
            hb.update(game_running=True, enabled=True)
            self.assertEqual(len(sent), 1)
            # Turning off or closing game sends clean playing=False with the same ephemeral token
            hb.update(game_running=True, enabled=False)
            self.assertEqual(len(sent), 2)
            self.assertEqual(sent[1], (first_pid, False))
            # Next session generates a brand-new ephemeral token
            hb.update(game_running=True, enabled=True)
            self.assertEqual(len(sent), 3)
            self.assertNotEqual(sent[2][0], first_pid)
            self.assertTrue(sent[2][1])

        # 5. Luau headroom, Worker /playing endpoint, and website pill wiring
        luau_main = REPO_ROOT / "scripts/discord_rpc.luau"
        luau_data = REPO_ROOT / "scripts/lib/discord_rpc_data.luau"
        self.assertLess(len(luau_main.read_bytes()), 240_000)
        self.assertLess(len(luau_data.read_bytes()), 250_000)
        self.assertIn("snap_countdown_s", luau_main.read_text(encoding="utf-8"))
        self.assertIn("show_fps", luau_main.read_text(encoding="utf-8"))
        self.assertIn("prt_draw_page", luau_data.read_text(encoding="utf-8"))
        worker_src = (REPO_ROOT / "worker/feedback-worker.js").read_text(encoding="utf-8")
        for tok in ("active_players", "recordPlayer", "handlePlayingRoute", '"/playing"', "playing_now"):
            self.assertIn(tok, worker_src)
        idx_src = (REPO_ROOT / "docs/index.html").read_text(encoding="utf-8")
        self.assertIn("live-playing-pill", idx_src)


class TestBatch4ModDetectionRelayAndAdvanced(unittest.TestCase):
    @staticmethod
    def _find_free_port(family: int = socket.AF_INET, socktype: int = socket.SOCK_STREAM) -> int:
        host = "::1" if family == socket.AF_INET6 else "127.0.0.1"
        s = socket.socket(family, socktype)
        try:
            s.bind((host, 0))
            return int(s.getsockname()[1])
        finally:
            s.close()

    @staticmethod
    def _make_relay_receiver(
        *,
        port: int,
        discovery_port: int = 0,
        pin: str = "AB12CD",
        auto_discover: bool = True,
    ):
        import inspect

        sig = inspect.signature(rpc.LanRelayReceiver.__init__)
        params = [p for p in sig.parameters if p != "self"]
        cfg = {
            "mode": "receive",
            "port": port,
            "discovery_port": discovery_port,
            "pin": pin,
            "auto_discover": auto_discover,
        }
        if params and params[0] in ("relay_cfg", "cfg", "config"):
            return rpc.LanRelayReceiver(cfg)
        kw = {}
        if "port" in sig.parameters:
            kw["port"] = port
        if "discovery_port" in sig.parameters:
            kw["discovery_port"] = discovery_port
        if "pin" in sig.parameters:
            kw["pin"] = pin
        if "auto_discover" in sig.parameters:
            kw["auto_discover"] = auto_discover
        return rpc.LanRelayReceiver(**kw)

    @staticmethod
    def _make_relay_sender(
        *,
        target_ip: str,
        target_port: int,
        pin: str = "AB12CD",
        discovery_port: int = 0,
        auto_discover: bool = False,
    ):
        import inspect

        sig = inspect.signature(rpc.LanRelaySender.__init__)
        params = [p for p in sig.parameters if p != "self"]
        cfg = {
            "mode": "send",
            "target_ip": target_ip,
            "target_port": target_port,
            "discovery_port": discovery_port,
            "pin": pin,
            "auto_discover": auto_discover,
        }
        if params and params[0] in ("relay_cfg", "cfg", "config"):
            return rpc.LanRelaySender(cfg)
        kw = {}
        if "target_ip" in sig.parameters:
            kw["target_ip"] = target_ip
        if "target_port" in sig.parameters:
            kw["target_port"] = target_port
        if "pin" in sig.parameters:
            kw["pin"] = pin
        if "discovery_port" in sig.parameters:
            kw["discovery_port"] = discovery_port
        if "auto_discover" in sig.parameters:
            kw["auto_discover"] = auto_discover
        return rpc.LanRelaySender(**kw)

    @staticmethod
    def _relay_send(sender, activity, *, use_official_app: bool = False) -> tuple[bool, str]:
        import inspect

        sig = inspect.signature(sender.send_activity)
        if "use_official_app" in sig.parameters:
            res = sender.send_activity(activity, use_official_app=use_official_app)
        elif "use_official_app_id" in sig.parameters:
            res = sender.send_activity(activity, use_official_app_id=use_official_app)
        else:
            res = sender.send_activity(activity)
        if isinstance(res, tuple):
            return bool(res[0]), str(res[1] if len(res) > 1 else "")
        return bool(res), ""

    @staticmethod
    def _relay_state(rx) -> tuple[bool, Optional[dict], bool]:
        st = rx.get_state()
        if isinstance(st, tuple):
            if len(st) >= 3 and isinstance(st[0], bool):
                return bool(st[0]), st[1], bool(st[2])
            if len(st) >= 2:
                return st[0] is not None, st[0], bool(st[1])
        return False, None, False

    def test_confirmed_mod_and_multiplayer_detection(self) -> None:
        from unittest import mock

        # 1. Process matching: vodka-coop.exe matches, sixm-server.exe remains excluded
        target = {rpc._extract_basename(n) for n in rpc.DEFAULT_CONFIG["process_names"]}
        self.assertIn("vodka-coop.exe", rpc.DEFAULT_CONFIG["process_names"])
        self.assertTrue(rpc._matches_game_process("vodka-coop.exe", target))
        self.assertEqual(rpc.infer_runner_id({"vodka-coop.exe"}), "vodka")
        self.assertFalse(rpc._matches_game_process("sixm-server.exe", target))

        # 2. 4-Players Co-op confirmed process & file markers
        self.assertTrue(bool(rpc.detect_4players_coop_mod([], None, matched_procs={"vodka-coop.exe"})))
        for rel_marker in (
            "shvi_core.dll",
            "story_probe.asi",
            "runtime/shvi/coop.ini",
            "coop-input.cfg",
            "Play-Coop.cmd",
            "plugins/shvi_core.dll",
            "mods/story_probe.asi",
        ):
            with tempfile.TemporaryDirectory() as td:
                rdir = pathlib.Path(td) / "Vodka"
                mp = rdir / rel_marker
                mp.parent.mkdir(parents=True, exist_ok=True)
                mp.write_text("1", encoding="utf-8")
                self.assertTrue(bool(rpc.detect_4players_coop_mod([rdir], None)), f"Expected 4P Co-op for {rel_marker}")
                self.assertIn("4-Players Co-op", rpc.detect_detected_mods([rdir], None, use_cache=False))

        with tempfile.TemporaryDirectory() as td:
            empty_dir = pathlib.Path(td) / "CleanRunner"
            empty_dir.mkdir()
            self.assertFalse(bool(rpc.detect_4players_coop_mod([empty_dir], None)))

        # 3. Menyoo-DX12 confirmed markers + negative test for bare dxgi.dll / version.dll
        for rel_marker, is_dir in (
            ("menyooConfig.ini", False),
            ("menyooStuff/menyooConfig.ini", False),
            ("menyooStuff", True),
            ("Install-Menyoo.cmd", False),
            ("bin/menyooConfig.ini", False),
            ("mods/menyooStuff", True),
            ("plugins/menyooStuff/menyooConfig.ini", False),
        ):
            with tempfile.TemporaryDirectory() as td:
                rdir = pathlib.Path(td) / "Runner"
                mp = rdir / rel_marker
                if is_dir:
                    mp.mkdir(parents=True, exist_ok=True)
                else:
                    mp.parent.mkdir(parents=True, exist_ok=True)
                    mp.write_text("[menyoo]\n", encoding="utf-8")
                self.assertTrue(bool(rpc.detect_menyoo_dx12_mod([rdir], None)), f"Expected Menyoo-DX12 for {rel_marker}")
                self.assertIn("Menyoo-DX12", rpc.detect_detected_mods([rdir], None, use_cache=False))

        for bare_dll in ("dxgi.dll", "version.dll", "bin/dxgi.dll", "plugins/version.dll"):
            with tempfile.TemporaryDirectory() as td:
                rdir = pathlib.Path(td) / "BareProxy"
                bp = rdir / bare_dll
                bp.parent.mkdir(parents=True, exist_ok=True)
                bp.write_bytes(b"MZ")
                self.assertFalse(bool(rpc.detect_menyoo_dx12_mod([rdir], None)), f"Bare {bare_dll} must NOT trigger Menyoo-DX12")
                self.assertNotIn("Menyoo-DX12", rpc.detect_detected_mods([rdir], None, use_cache=False))

        # 4. Kerosene & ViceHook confirmed markers
        with tempfile.TemporaryDirectory() as td:
            rdir = pathlib.Path(td) / "KeroseneRunner"
            (rdir / "plugins").mkdir(parents=True)
            (rdir / "plugins" / "Kerosene.asi").write_bytes(b"MZ")
            self.assertTrue(bool(rpc.detect_kerosene_mod([rdir], None)))
            self.assertIn("Kerosene", rpc.detect_detected_mods([rdir], None, use_cache=False))

        for vh_marker in ("ViceHook.dll", "ViceLua.asi", "plugins/ViceHook.dll", "scripts/ViceLua.asi"):
            with tempfile.TemporaryDirectory() as td:
                rdir = pathlib.Path(td) / "ViceHookRunner"
                vp = rdir / vh_marker
                vp.parent.mkdir(parents=True, exist_ok=True)
                vp.write_bytes(b"MZ")
                self.assertTrue(bool(rpc.detect_kerosene_mod([rdir], None)), f"Expected ViceHook for {vh_marker}")
                mods = rpc.detect_detected_mods([rdir], None, use_cache=False)
                self.assertIn("ViceHook", mods)
                self.assertNotIn("Kerosene", mods)

        # 5. detect_mods=False skips detection in status & activity
        with tempfile.TemporaryDirectory() as td:
            td_p = pathlib.Path(td)
            cfg_p = td_p / "config.json"
            cfg = rpc.load_config(cfg_p)
            cfg["display"]["detect_mods"] = False
            rpc.save_config(cfg_p, cfg)
            rdir = td_p / "Runner"
            (rdir / "Kerosene.asi").parent.mkdir(parents=True)
            (rdir / "Kerosene.asi").write_bytes(b"MZ")
            (rdir / "Play-Coop.cmd").write_text("@echo off\n", encoding="utf-8")
            with mock.patch.object(rpc, "find_running_game", return_value=(True, 1700000000, [rdir], "larp")), \
                 mock.patch.object(rpc, "_probe_discord_ipc_once", return_value=(False, "", None)):
                st = rpc.collect_dashboard_status(cfg_p, cfg)
            self.assertEqual(st.get("detected_mods"), [])
            self.assertNotIn("Co-op", str(st.get("rpc_line2") or ""))

        # 6. Single-pass SixM auxiliary hosting detection when GTA VI is running (Linux /proc)
        if sys.platform.startswith("linux"):
            with tempfile.TemporaryDirectory() as td:
                td_p = pathlib.Path(td)
                fake_proc = td_p / "proc"
                rdir = td_p / "Larp"
                rdir.mkdir()
                (rdir / "larp.exe").write_bytes(b"MZ")
                for pid_s, exe_p, comm_s in (
                    ("1001", str(rdir / "larp.exe"), "larp.exe"),
                    ("1002", str(td_p / "sixm-server.exe"), "sixm-server.exe"),
                ):
                    pdir = fake_proc / pid_s
                    pdir.mkdir(parents=True)
                    (pdir / "cmdline").write_bytes(exe_p.encode("utf-8") + b"\x00")
                    (pdir / "comm").write_text(comm_s + "\n", encoding="utf-8")
                    (pdir / "stat").write_text(f"{pid_s} ({comm_s}) S 1 1 1 0 -1 0 0 0 0 0 0 0 0 20 0 1 0 100 0 0 0\n", encoding="utf-8")
                cfg_p = td_p / "config.json"
                cfg = rpc.load_config(cfg_p)
                orig_path = rpc.Path

                def _proc_proxy(arg, *a, **kw):
                    if arg == "/proc":
                        return fake_proc
                    return orig_path(arg, *a, **kw)

                with mock.patch.object(rpc, "Path", side_effect=_proc_proxy), \
                     mock.patch.object(rpc, "_probe_discord_ipc_once", return_value=(False, "", None)):
                    cfg["display"]["show_multiplayer"] = True
                    st_on = rpc.collect_dashboard_status(cfg_p, cfg)
                    cfg["display"]["show_multiplayer"] = False
                    st_off = rpc.collect_dashboard_status(cfg_p, cfg)
                self.assertTrue(st_on["game_running"])
                self.assertIn("Hosting SixM Server", str(st_on.get("rpc_line2") or "") + " " + str(st_on.get("diag_summary") or ""))
                self.assertNotIn("Hosting SixM Server", str(st_off.get("rpc_line2") or ""))

        # 7. build_activity() party size/max & server_name vs show_multiplayer & Listening mode
        base_disp = dict(rpc.DEFAULT_CONFIG["display"], show_multiplayer=True)
        mp_live = {
            "online": True,
            "protagonist": "Jason",
            "activity": "Driving",
            "region": "Vice City",
            "mod_party_size": 4,
            "mod_party_max": 16,
            "mod_server_name": "Leonida Freeroam",
        }
        act_mp = rpc.build_activity(base_disp, rpc.DEFAULT_CONFIG["assets"], mp_live, {}, None, 1000)
        self.assertIsNotNone(act_mp)
        assert act_mp is not None
        self.assertEqual(act_mp["party"]["size"], [4, 16])
        self.assertTrue(act_mp["party"]["id"])
        self.assertIn("Leonida Freeroam", act_mp.get("state", ""))

        # Rejects bool in party_size / party_max
        bool_live = dict(mp_live, mod_party_size=True, mod_party_max=True)
        act_bool = rpc.build_activity(base_disp, rpc.DEFAULT_CONFIG["assets"], bool_live, {}, None, 1000)
        assert act_bool is not None
        self.assertNotIn("party", act_bool)

        # show_multiplayer=False omits party and server_name
        act_mp_off = rpc.build_activity(dict(base_disp, show_multiplayer=False), rpc.DEFAULT_CONFIG["assets"], mp_live, {}, None, 1000)
        assert act_mp_off is not None
        self.assertNotIn("party", act_mp_off)
        self.assertNotIn("Leonida Freeroam", act_mp_off.get("state", ""))

        # Listening mode (type == 2) omits party
        listen_live = dict(
            mp_live,
            mod_song="Out of Touch",
            mod_artist="Hall & Oates",
            mod_station="Flash FM",
            mod_song_elapsed=10.0,
            mod_song_duration=200.0,
        )
        act_listen = rpc.build_activity(
            dict(base_disp, radio_listening_mode=True),
            rpc.DEFAULT_CONFIG["assets"],
            listen_live,
            {},
            None,
            1000,
        )
        assert act_listen is not None
        self.assertEqual(act_listen["type"], 2)
        self.assertNotIn("party", act_listen)

    def test_lan_relay_ip_pin_and_payload_sanitization(self) -> None:
        # 1. is_private_or_loopback_ip strict IPv4/IPv6 + %zone checks
        for good_ip in (
            "10.0.0.1",
            "10.255.255.254",
            "172.16.0.1",
            "172.31.255.254",
            "192.168.0.1",
            "192.168.1.5",
            "127.0.0.1",
            "127.1.2.3",
            "169.254.10.20",
            "::1",
            "[::1]",
            "fc00::1",
            "fd12:3456:789a::1",
            "fe80::1",
            "fe80::1%eth0",
            "[fe80::1%wlan0]",
            "::ffff:192.168.1.5",
            "::ffff:127.0.0.1",
        ):
            self.assertTrue(rpc.is_private_or_loopback_ip(good_ip), f"Should accept {good_ip}")

        for bad_ip in (
            "",
            "8.8.8.8",
            "1.1.1.1",
            "172.15.255.255",
            "172.32.0.1",
            "192.169.1.1",
            "2001:4860:4860::8888",
            "::ffff:8.8.8.8",
            "0.0.0.0",
            "::",
            "100.64.0.1",
            "100.127.255.254",
            "224.0.0.1",
            "ff02::1",
            "localhost",
            "desktop-pc.local",
            "example.com",
            "not-an-ip",
        ):
            self.assertFalse(rpc.is_private_or_loopback_ip(bad_ip), f"Should reject {bad_ip}")

        # 2. normalize_pairing_pin
        self.assertEqual(rpc.normalize_pairing_pin("ab34cd"), "AB34CD")
        self.assertEqual(rpc.normalize_pairing_pin("  7k9m2p "), "7K9M2P")
        for bad_pin in ("", "   ", "AB12", "AB-123", "ABCDEFG", "AB 123", None):
            self.assertFalse(bool(rpc.normalize_pairing_pin(bad_pin)), f"Should reject PIN {bad_pin!r}")

        # 3. sanitize_relay_payload & encode_relay_payload & decode_relay_payload_to_activity
        clear_p = rpc.sanitize_relay_payload(None)
        self.assertEqual(clear_p, {"v": 1, "op": "clear"})
        ok_c, act_c, oa_c = rpc.decode_relay_payload_to_activity(clear_p)
        self.assertTrue(ok_c)
        self.assertIsNone(act_c)
        self.assertFalse(oa_c)

        dirty_act = {
            "type": 0,
            "details": "Driving\n a Banshee in Vice City",
            "state": "Chapter 2\r\t • Leonida",
            "timestamps": {"start": 1700000000, "end": 1700000180},
            "assets": {
                "large_image": "https://files.catbox.moe/custom123.png",
                "large_text": "Grand Theft Auto VI",
                "small_image": "https://127.0.0.1/evil.png",
                "small_text": "Jason",
            },
            "party": {"id": "secret_user_id", "size": [2, 8]},
            "buttons": [{"label": "Evil", "url": "https://evil.example/leak"}],
            "path": "/home/alice/secret",
            "username": "alice",
            "coords": [10.0, 20.0, 30.0],
        }
        clean_p = rpc.sanitize_relay_payload(dirty_act, use_official_app=True)
        for forbidden in ("buttons", "path", "username", "coords", "secret_user_id"):
            self.assertNotIn(forbidden, json.dumps(clean_p))
        self.assertEqual(clean_p["oa"], 1)
        self.assertEqual(clean_p["li"], "https://files.catbox.moe/custom123.png")
        self.assertNotIn("si", clean_p)  # loopback URL rejected by _is_valid_custom_image_url
        self.assertEqual(clean_p["pt"], [2, 8])

        # Reject bools in ts / pt / tp
        bool_act = {
            "type": True,
            "details": "Exploring Vice City",
            "timestamps": {"start": True, "end": False},
            "party": {"size": [True, 4]},
        }
        bool_p = rpc.sanitize_relay_payload(bool_act)
        self.assertEqual(bool_p["tp"], 0)
        self.assertNotIn("ts", bool_p)
        self.assertNotIn("pt", bool_p)

        # Enforce <= 320 bytes even with max-length strings and URLs while preserving valid non-empty "d"
        huge_act = {
            "type": 0,
            "details": "D" * 120,
            "state": "S" * 120,
            "timestamps": {"start": 1700000000, "end": 1700000999},
            "assets": {
                "large_image": "https://files.catbox.moe/" + ("a" * 95) + ".png",
                "large_text": "L" * 64,
                "small_image": "https://files.catbox.moe/" + ("b" * 95) + ".png",
                "small_text": "T" * 64,
            },
            "party": {"size": [4, 32]},
        }
        huge_p = rpc.sanitize_relay_payload(huge_act, use_official_app=True)
        encoded = rpc.encode_relay_payload(huge_p)
        self.assertLessEqual(len(encoded), rpc.LAN_RELAY_MAX_PAYLOAD_BYTES)
        decoded_obj = json.loads(encoded.decode("utf-8"))
        self.assertTrue(decoded_obj.get("d"))
        ok_h, act_h, oa_h = rpc.decode_relay_payload_to_activity(decoded_obj, session_token="sess1")
        self.assertTrue(ok_h)
        assert act_h is not None
        self.assertTrue(act_h["details"])
        self.assertTrue(oa_h)

        # Listening mode payload round-trip omits party and sets status_display_type = 2
        listen_p = rpc.sanitize_relay_payload(
            {
                "type": 2,
                "details": "Midnight City",
                "state": "M83",
                "timestamps": {"start": 1000, "end": 1240},
                "assets": {"large_image": "radio_flash_fm", "large_text": "Flash FM"},
                "party": {"size": [2, 4]},
            }
        )
        self.assertNotIn("pt", listen_p)
        ok_l, act_l, _ = rpc.decode_relay_payload_to_activity(listen_p)
        self.assertTrue(ok_l)
        assert act_l is not None
        self.assertEqual(act_l["type"], 2)
        self.assertEqual(act_l.get("status_display_type"), 2)
        self.assertNotIn("party", act_l)

        # Reject invalid decoded payloads
        for bad_dec in (
            {"v": True, "op": "set", "tp": 0, "d": "Hi"},
            {"v": 2, "op": "set", "tp": 0, "d": "Hi"},
            {"v": 1, "op": "set", "tp": 0, "d": ""},
            {"v": 1, "op": "set", "tp": True, "d": "Hi"},
            {"v": 1, "op": "set", "tp": 0, "d": "Hi", "ts": [200, 100]},
            {"v": 1, "op": "set", "tp": 0, "d": "Hi", "ts": [True]},
            {"v": 1, "op": "set", "tp": 0, "d": "Hi", "pt": [5, 2]},
            {"v": 1, "op": "set", "tp": 0, "d": "Hi", "pt": [True, 4]},
            {"v": 1, "op": "set", "tp": 0, "d": "Hi", "li": "https://127.0.0.1/bad.png"},
        ):
            ok_bad, _, _ = rpc.decode_relay_payload_to_activity(bad_dec)
            self.assertFalse(ok_bad, f"Should reject malformed payload {bad_dec!r}")

    def test_lan_relay_live_loopback_auth_lockout_discovery_and_cli(self) -> None:
        import hmac
        import hashlib
        import subprocess
        from unittest import mock

        # 1. Receiver with empty/invalid PIN refuses auth with pin_not_configured
        bad_port = self._find_free_port()
        rx_bad = self._make_relay_receiver(port=bad_port, discovery_port=0, pin="")
        try:
            rx_bad.start()
            time.sleep(0.08)
            with socket.create_connection(("127.0.0.1", bad_port), timeout=2.5) as cs:
                line = cs.recv(1024).decode("utf-8", errors="ignore").strip()
            resp = json.loads(line)
            self.assertFalse(resp.get("ok"))
            self.assertEqual(resp.get("err"), "pin_not_configured")
        finally:
            rx_bad.stop()

        # 2. Sender refuses empty/invalid PIN and refuses public IP before connecting
        s_nopin = self._make_relay_sender(target_ip="127.0.0.1", target_port=bad_port, pin="")
        ok_np, _ = self._relay_send(s_nopin, {"type": 0, "details": "Test"})
        self.assertFalse(ok_np)

        s_pub = self._make_relay_sender(target_ip="8.8.8.8", target_port=bad_port, pin="AB12CD")
        ok_pub, _ = self._relay_send(s_pub, {"type": 0, "details": "Test"})
        self.assertFalse(ok_pub)

        # 3. Live loopback IPv4 transfer, "oa" round-trip, "clear", and UDP discovery
        tcp_port = self._find_free_port(socket.AF_INET, socket.SOCK_STREAM)
        udp_port = self._find_free_port(socket.AF_INET, socket.SOCK_DGRAM)
        rx = self._make_relay_receiver(port=tcp_port, discovery_port=udp_port, pin="ab12cd", auto_discover=True)
        try:
            rx.start()
            time.sleep(0.08)
            tx = self._make_relay_sender(target_ip="127.0.0.1", target_port=tcp_port, pin="AB12CD")

            act1 = {"type": 0, "details": "Driving a Banshee in Vice City", "state": "Chapter 2"}
            ok1, err1 = self._relay_send(tx, act1, use_official_app=True)
            self.assertTrue(ok1, err1)
            active1, rx_act1, oa1 = self._relay_state(rx)
            self.assertTrue(active1)
            assert rx_act1 is not None
            self.assertEqual(rx_act1["details"], "Driving a Banshee in Vice City")
            self.assertTrue(oa1)

            ok2, err2 = self._relay_send(tx, {"type": 0, "details": "Exploring Bayside"}, use_official_app=False)
            self.assertTrue(ok2, err2)
            active2, rx_act2, oa2 = self._relay_state(rx)
            self.assertTrue(active2)
            assert rx_act2 is not None
            self.assertEqual(rx_act2["details"], "Exploring Bayside")
            self.assertFalse(oa2)

            # Clear operation
            ok_clr, err_clr = self._relay_send(tx, None)
            self.assertTrue(ok_clr, err_clr)
            active_clr, rx_act_clr, _ = self._relay_state(rx)
            self.assertFalse(active_clr)
            self.assertIsNone(rx_act_clr)

            # UDP discovery on loopback
            found = rpc.discover_lan_receivers(discovery_port=udp_port, timeout=0.6, broadcast_addr="127.0.0.1")
            self.assertTrue(any(int(r.get("port", 0)) == tcp_port for r in found), f"Discovery failed: {found}")

            # IPv6 ::1 dual-stack transfer (skip IPv6 check only if host socket cannot connect to ::1)
            ipv6_supported = False
            try:
                probe6 = socket.socket(socket.AF_INET6, socket.SOCK_STREAM)
                probe6.settimeout(0.5)
                probe6.connect(("::1", tcp_port))
                probe6.close()
                ipv6_supported = True
            except OSError:
                ipv6_supported = False
            if ipv6_supported:
                tx6 = self._make_relay_sender(target_ip="::1", target_port=tcp_port, pin="AB12CD")
                ok6, err6 = self._relay_send(tx6, {"type": 0, "details": "IPv6 Loopback Relay"}, use_official_app=True)
                self.assertTrue(ok6, err6)
                active6, rx_act6, oa6 = self._relay_state(rx)
                self.assertTrue(active6)
                assert rx_act6 is not None
                self.assertEqual(rx_act6["details"], "IPv6 Loopback Relay")
                self.assertTrue(oa6)

            # 4. Wrong-PIN rejection + 5-failure pre-challenge lockout
            for attempt in range(5):
                with socket.create_connection(("127.0.0.1", tcp_port), timeout=2.5) as cs:
                    chal_line = cs.recv(1024).decode("utf-8").strip()
                    chal = json.loads(chal_line)["chal"]
                    p_obj = {"v": 1, "op": "set", "tp": 0, "d": "Bad PIN"}
                    p_canon = json.dumps(p_obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
                    bad_mac = hmac.new(b"ZZZZZZ", f"{chal}:{p_canon}".encode("utf-8"), hashlib.sha256).hexdigest()
                    cs.sendall((json.dumps({"v": 1, "chal": chal, "mac": bad_mac, "p": p_obj}) + "\n").encode("utf-8"))
                    res_line = cs.recv(1024).decode("utf-8").strip()
                    res_obj = json.loads(res_line)
                    self.assertFalse(res_obj.get("ok"), f"Attempt {attempt} should fail")
                    self.assertEqual(res_obj.get("err"), "auth_failed")

            # 6th attempt within 30s must be closed immediately BEFORE sending a challenge
            with socket.create_connection(("127.0.0.1", tcp_port), timeout=2.5) as cs:
                locked_data = cs.recv(1024)
                self.assertEqual(locked_data, b"")
            self.assertNotIn("AB12CD", str(getattr(rx, "last_error", "")))
        finally:
            rx.stop()

        # 5. CLI flag parsing (--relay-mode / --relay-pin / --relay-target / --relay-port)
        help_res = subprocess.run(
            [sys.executable, str(REPO_ROOT / "gta6_rpc.py"), "--help"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(help_res.returncode, 0)
        for flag in ("--relay-mode", "--relay-pin", "--relay-target", "--relay-port"):
            self.assertIn(flag, help_res.stdout)

        bad_cli = subprocess.run(
            [sys.executable, str(REPO_ROOT / "gta6_rpc.py"), "--relay-mode", "invalid_mode"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertNotEqual(bad_cli.returncode, 0)

        with tempfile.TemporaryDirectory() as td:
            cfg_p = pathlib.Path(td) / "config.json"
            rpc.save_config(cfg_p, json.loads(json.dumps(rpc.DEFAULT_CONFIG)))
            with mock.patch.object(
                sys,
                "argv",
                [
                    "gta6_rpc.py",
                    "--config-file",
                    str(cfg_p),
                    "--relay-mode",
                    "send",
                    "--relay-pin",
                    "ab12cd",
                    "--relay-target",
                    "192.168.1.50:47625",
                    "--relay-port",
                    "47622",
                    "--status",
                ],
            ), mock.patch.object(rpc, "_probe_discord_ipc_once", return_value=(False, "", None)):
                rc = rpc.main()
            self.assertEqual(rc, 0)

    def test_web_studio_advanced_api_html_and_luau_invariants(self) -> None:
        import urllib.error
        import urllib.request

        # 1. Live Studio server: /api/state, /api/advanced validation, preset/reset preservation, /api/action
        rx_port = self._find_free_port()
        rx = self._make_relay_receiver(port=rx_port, discovery_port=0, pin="ZX78QP", auto_discover=False)
        try:
            rx.start()
            time.sleep(0.08)
            with tempfile.TemporaryDirectory() as td:
                cfg_path = pathlib.Path(td) / "config.json"
                local_cfg = rpc.load_config(cfg_path)
                local_cfg["ps5"]["title_ids"] = ["PPSA38500", "PPSA01547", "PPSA99999"]
                rpc.save_config(cfg_path, local_cfg)
                studio = rpc.CustomImageStudioServer(cfg_path, lambda: local_cfg)
                try:
                    studio.ensure_started()
                    headers = {"X-Studio-Token": studio.token, "Content-Type": "application/json"}

                    # GET /api/state exposes advanced + status.lan_relay + status.detected_mods
                    req_st = urllib.request.Request(
                        f"http://127.0.0.1:{studio.port}/api/state",
                        headers={"X-Studio-Token": studio.token},
                    )
                    with urllib.request.urlopen(req_st, timeout=3) as resp:
                        st = json.loads(resp.read().decode("utf-8"))
                    self.assertTrue(st["ok"])
                    self.assertIn("advanced", st)
                    for k in ("poll_interval_sec", "application_id", "default_application_id", "ps5", "lan_relay", "show_multiplayer", "detect_mods"):
                        self.assertIn(k, st["advanced"])
                    self.assertIsInstance(st["status"].get("detected_mods"), list)
                    self.assertIsInstance(st["status"].get("lan_relay"), dict)

                    # Unauthorized POST /api/advanced -> 403
                    req_unauth = urllib.request.Request(
                        f"http://127.0.0.1:{studio.port}/api/advanced",
                        data=b'{"poll_interval_sec":3.0}',
                        headers={"Content-Type": "application/json"},
                        method="POST",
                    )
                    with self.assertRaises(urllib.error.HTTPError) as cm_unauth:
                        urllib.request.urlopen(req_unauth, timeout=3)
                    self.assertEqual(cm_unauth.exception.code, 403)
                    cm_unauth.exception.close()

                    # Reject public IPs, %zone IPs, hostnames, and out-of-range values with 400
                    for bad_adv in (
                        {"lan_relay": {"mode": "send", "target_ip": "8.8.8.8", "pin": "AB12CD"}},
                        {"lan_relay": {"mode": "send", "target_ip": "fe80::1%eth0", "pin": "AB12CD"}},
                        {"lan_relay": {"mode": "send", "target_ip": "my-pc.local", "pin": "AB12CD"}},
                        {"ps5": {"enabled": True, "ip": "1.1.1.1"}},
                        {"ps5": {"enabled": True, "ip": "fe80::1%eth0"}},
                        {"poll_interval_sec": 0.2},
                        {"application_id": "bad_app_id"},
                        {"lan_relay": {"port": 80}},
                        {"lan_relay": {"pin": "12"}},
                    ):
                        req_bad = urllib.request.Request(
                            f"http://127.0.0.1:{studio.port}/api/advanced",
                            data=json.dumps(bad_adv).encode("utf-8"),
                            headers=headers,
                            method="POST",
                        )
                        with self.assertRaises(urllib.error.HTTPError, msg=f"Expected 400 for {bad_adv}") as cm_bad:
                            urllib.request.urlopen(req_bad, timeout=3)
                        self.assertEqual(cm_bad.exception.code, 400)
                        cm_bad.exception.close()

                    # Valid POST /api/advanced preserves ps5.title_ids, generates PIN, updates toggles
                    valid_adv = {
                        "poll_interval_sec": 3.5,
                        "application_id": "123456789012345678",
                        "ps5": {"enabled": True, "ip": "192.168.1.77", "etahen_port": 8000, "ftp_enabled": True, "ftp_port": 1337, "ftp_path": "auto"},
                        "lan_relay": {"mode": "receive", "port": 47620, "discovery_port": 47621, "generate_pin": True, "auto_discover": True},
                        "show_multiplayer": False,
                        "detect_mods": False,
                    }
                    req_ok = urllib.request.Request(
                        f"http://127.0.0.1:{studio.port}/api/advanced",
                        data=json.dumps(valid_adv).encode("utf-8"),
                        headers=headers,
                        method="POST",
                    )
                    with urllib.request.urlopen(req_ok, timeout=3) as resp:
                        adv_res = json.loads(resp.read().decode("utf-8"))
                    self.assertTrue(adv_res["ok"])
                    gen_pin = adv_res["advanced"]["lan_relay"]["pin"]
                    self.assertRegex(gen_pin, r"^[A-Z0-9]{6}$")
                    self.assertFalse(adv_res["advanced"]["show_multiplayer"])
                    self.assertFalse(adv_res["advanced"]["detect_mods"])

                    saved_cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
                    self.assertEqual(saved_cfg["ps5"]["title_ids"], ["PPSA38500", "PPSA01547", "PPSA99999"])
                    self.assertEqual(saved_cfg["poll_interval_sec"], 3.5)

                    # Diagnostics never leak raw PIN or private IPs
                    with urllib.request.urlopen(req_st, timeout=3) as resp:
                        st_after = json.loads(resp.read().decode("utf-8"))
                    diag_s = str(st_after["status"].get("diag_summary") or "")
                    self.assertNotIn(gen_pin, diag_s)
                    self.assertNotIn("192.168.1.77", diag_s)

                    # Presets and reset=True preserve show_multiplayer & detect_mods
                    for disp_body in (
                        {"preset_mode": "minimal"},
                        {"preset_mode": "max"},
                        {"preset_mode": "streamer"},
                        {"reset": True},
                    ):
                        req_disp = urllib.request.Request(
                            f"http://127.0.0.1:{studio.port}/api/display",
                            data=json.dumps(disp_body).encode("utf-8"),
                            headers=headers,
                            method="POST",
                        )
                        with urllib.request.urlopen(req_disp, timeout=3) as resp:
                            d_res = json.loads(resp.read().decode("utf-8"))
                        self.assertTrue(d_res["ok"])
                        self.assertFalse(d_res["display"]["show_multiplayer"], f"Preset/reset altered show_multiplayer: {disp_body}")
                        self.assertFalse(d_res["display"]["detect_mods"], f"Preset/reset altered detect_mods: {disp_body}")

                    # POST /api/action lan_discover & lan_relay_test
                    req_disc = urllib.request.Request(
                        f"http://127.0.0.1:{studio.port}/api/action",
                        data=b'{"action":"lan_discover"}',
                        headers=headers,
                        method="POST",
                    )
                    with urllib.request.urlopen(req_disc, timeout=5) as resp:
                        disc_res = json.loads(resp.read().decode("utf-8"))
                    self.assertTrue(disc_res["ok"])
                    self.assertIsInstance(disc_res.get("receivers"), list)

                    req_test_ok = urllib.request.Request(
                        f"http://127.0.0.1:{studio.port}/api/action",
                        data=json.dumps({"action": "lan_relay_test", "target_ip": "127.0.0.1", "target_port": rx_port, "pin": "ZX78QP"}).encode("utf-8"),
                        headers=headers,
                        method="POST",
                    )
                    with urllib.request.urlopen(req_test_ok, timeout=4) as resp:
                        t_ok = json.loads(resp.read().decode("utf-8"))
                    self.assertTrue(t_ok["ok"])

                    for bad_test in (
                        {"action": "lan_relay_test", "target_ip": "8.8.8.8", "target_port": rx_port, "pin": "ZX78QP"},
                        {"action": "lan_relay_test", "target_ip": "127.0.0.1", "target_port": rx_port, "pin": ""},
                        {"action": "lan_relay_test", "target_ip": "127.0.0.1", "target_port": rx_port, "pin": "WRONG1"},
                    ):
                        req_test_bad = urllib.request.Request(
                            f"http://127.0.0.1:{studio.port}/api/action",
                            data=json.dumps(bad_test).encode("utf-8"),
                            headers=headers,
                            method="POST",
                        )
                        with self.assertRaises(urllib.error.HTTPError) as cm_tb:
                            urllib.request.urlopen(req_test_bad, timeout=4)
                        self.assertEqual(cm_tb.exception.code, 400)
                        cm_tb.exception.close()
                finally:
                    studio.stop()
        finally:
            rx.stop()

        # 2. Web Studio HTML parity, collapsed-by-default Advanced section, [hidden] CSS, and exact 5 controls
        studio_bytes = (REPO_ROOT / "custom_studio.html").read_bytes()
        docs_bytes = (REPO_ROOT / "docs" / "custom.html").read_bytes()
        self.assertEqual(studio_bytes, docs_bytes, "custom_studio.html and docs/custom.html must be byte-identical")
        html = studio_bytes.decode("utf-8")
        self.assertIn("[hidden] { display: none; }", html)
        self.assertIn("pg-chev", html)
        pane_m = re.search(r'<section id="pane-settings".*?</section>', html, re.S)
        self.assertIsNotNone(pane_m)
        assert pane_m is not None
        pane_html = pane_m.group(0)
        self.assertLess(pane_html.index('id="settingsGrid"'), pane_html.index('id="advToggleBtn"'))
        btn_m = re.search(r'<button[^>]*id="advToggleBtn"[^>]*>', pane_html)
        self.assertIsNotNone(btn_m)
        assert btn_m is not None
        self.assertIn('aria-expanded="false"', btn_m.group(0))
        self.assertIn('aria-controls="advBody"', btn_m.group(0))
        body_m = re.search(r'<div[^>]*id="advBody"[^>]*>(.*?)</div>\s*</article>', pane_html, re.S)
        self.assertIsNotNone(body_m)
        assert body_m is not None
        body_open = pane_html[body_m.start():pane_html.find(">", body_m.start()) + 1]
        self.assertRegex(body_open, r"\bhidden\b")
        adv_inner = body_m.group(1)
        self.assertEqual(len(re.findall(r"<h3\b[^>]*>", adv_inner)), 5, "Expected exact 5 subsections inside #advBody")
        for expected_tok in (
            "LAN RPC Relay",
            "PS5 Beta",
            "Poll Interval",
            "Custom Discord App ID",
            "Multiplayer &amp; Party Size Detection",
            "Co-op &amp; Trainer Mod Detection",
            "advShowMultiplayerSwitch",
            "advDetectModsSwitch",
        ):
            self.assertIn(expected_tok, adv_inner, f"Missing expected Advanced control marker: {expected_tok}")
        self.assertIn("show_multiplayer", html)
        self.assertIn("detect_mods", html)
        for forbidden_tok in ("use_official_app_id", "show_fps", "show_money", "show_radio", "runnerPathInput"):
            self.assertNotIn(forbidden_tok, adv_inner, f"Unexpected extra control inside #advBody: {forbidden_tok}")

        # 3. Luau byte cap (< 250 KB), top-level locals (< 185), sig guard, and Mod-to-Mod MP API
        for rel in ("scripts/discord_rpc.luau", "scripts/lib/discord_rpc_data.luau", "scripts/lib/discord_rpc_web_prefs.luau"):
            p = REPO_ROOT / rel
            self.assertLess(len(p.read_bytes()), 250_000, f"{rel} exceeds 250,000 B cap")
        luau_src = (REPO_ROOT / "scripts/discord_rpc.luau").read_text(encoding="utf-8")
        for tok in ("party_size", "party_max", "server_name", "mod_party_size", "mod_party_max", "mod_server_name"):
            self.assertIn(tok, luau_src, f"Missing Luau multiplayer API token: {tok}")


if __name__ == "__main__":
    unittest.main()
