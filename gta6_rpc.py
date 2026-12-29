#!/usr/bin/env python3
"""
GTA VI Discord Rich Presence Bridge for VISE + Multi-Runner Setups
Copyright (C) 2026 michaelpopi1
SPDX-License-Identifier: GPL-3.0-only

Zero-dependency Python 3 bridge supporting Equibop, Vesktop, and Discord
on Linux (native, Flatpak, Snap) and Windows (named pipes).

Reads strictly read-only from:
  1. VISE Luau storage JSON (Larp/bin/scripts/.data/discord_rpc.json)
  2. Larp save ASAV headers (~/.local/share/larp/data/.../SARC*/v*/0)
  3. Larp play.log (optional live Driving / Flying / Passenger / Cutscene state)

Never modifies any game or Larp files.
"""

from __future__ import annotations

import argparse
import base64
import fnmatch
import ftplib
import glob
import hashlib
import hmac
import http.client
import http.server
import io
import ipaddress
import json
import os
import platform
import re
import secrets
import select
import shutil
import signal
import socket
import struct
import tarfile
import tempfile
import zipfile
import zlib
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import webbrowser
from pathlib import Path, PurePath
from typing import Any, Optional

APP_VERSION = "2.0.3"
OFFICIAL_GTA6_APP_ID = "1445160676522856458"
DASHBOARD_PREFERRED_PORT = 47619
DASHBOARD_SESSION_FILENAME = ".dashboard_session.json"
GITHUB_REPO = "michaelpopi1/GTA-VI-Rich-Presence"
WEBSITE_URL = "https://michaelpopi1.github.io/GTA-VI-Rich-Presence/"
RELEASES_API_URL = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
RELEASES_PAGE_URL = f"https://github.com/{GITHUB_REPO}/releases/latest"
RELEASE_DOWNLOAD_PREFIX = f"https://github.com/{GITHUB_REPO}/releases/download/"
ALLOWED_RELEASE_HOSTS = frozenset({
    "github.com",
    "objects.githubusercontent.com",
    "release-assets.githubusercontent.com",
    "github-releases.githubusercontent.com",
})
MAX_RELEASE_ARCHIVE_BYTES = 64 * 1024 * 1024
MAX_RELEASE_EXTRACTED_BYTES = 128 * 1024 * 1024
MAX_RELEASE_FILES = 2000
HOTFIX_URL = f"https://raw.githubusercontent.com/{GITHUB_REPO}/main/hotfix.json"
PLAYING_HEARTBEAT_URL = "https://gta6-rpc-feedback.michaelpopi1.workers.dev/playing"
PLAYING_HEARTBEAT_INTERVAL_SEC = 300.0
UPDATE_CHECK_INTERVAL_SEC = 12 * 3600
HOTFIX_CHECK_INTERVAL_SEC = 12 * 3600
HOTFIX_MAX_BYTES = 262144

if getattr(sys, "frozen", False):
    SCRIPT_DIR = Path(sys.executable).resolve().parent
else:
    SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_CONFIG_PATH = SCRIPT_DIR / "config.json"
UPDATE_STATE_PATH = SCRIPT_DIR / ".update_state.json"
HOTFIX_CACHE_PATH = SCRIPT_DIR / ".hotfix_cache.json"
SONG_COVER_CACHE_PATH = SCRIPT_DIR / ".song_covers.json"

DEFAULT_CONFIG: dict[str, Any] = {
    "application_id": "1581823566062686361",
    "poll_interval_sec": 2.5,
    "process_names": [
        "game_scarlett_master.exe",
        "larp.exe",
        "larp-znver5.exe",
        "lmb.exe",
        "larpmorebetter.exe",
        "cnf-larp.exe",
        "clancy.exe",
        "kelvaroq-engine.exe",
        "coroq-engine.exe",
        "coroq-engine-znver4.exe",
        "coroq-engine-znver5.exe",
        "victory.exe",
        "victory-runtime.exe",
        "revive-runtime.exe",
        "revictory.exe",
        "nvictory.exe",
        "vodka.exe",
        "vodka-continued.exe",
        "vodka-rdna.exe",
        "vodka-coop.exe",
        "tequila.exe",
        "darner.exe",
        "minixs.exe",
        "hustler.exe",
        "hustler-amd.exe",
        "fidelity-hustler.exe",
        "cointosser.exe",
        "warp-game.exe",
        "suspect-native.exe",
        "beer.exe",
        "larc-linux",
        "vcrr.exe",
        "kestrel-next.exe",
        "mandy.exe",
        "vilocity.exe",
        "x2win.exe",
        "pengvin",
        "pengvin.exe",
        "xmem",
        "xmem.exe",
        "xmem-win.exe",
        "vesper",
        "vesper.exe",
    ],
    "paths": {
        "vise_json": "auto",
        "larp_data_dir": "auto",
        "play_log": "auto",
        "ipc_socket": "auto",
    },
    "assets": {
        "large_image_1": "gtavi_1",
        "large_label_1": "Full Logo",
        "large_image_2": "gtavi_2",
        "large_label_2": "VI Logo",
        "large_image_3": "gtavi_3",
        "large_label_3": "Cover Art",
        "large_image_4": "gtavi_4",
        "large_label_4": "Mono VI",
        "large_label_5": "Dynamic Region Postcards",
        "large_text": "Grand Theft Auto VI",
        "region_images": {
            "vice_city": "region_vice_city",
            "leonida_keys": "region_leonida_keys",
            "grassrivers": "region_grassrivers",
            "port_gellhorn": "region_port_gellhorn",
            "ambrosia": "region_ambrosia",
            "mount_kalaga": "region_mount_kalaga",
        },
        "radio_images": {
            "afrobank_fm": "radio_afrobank_fm",
            "back_country_radio": "radio_back_country",
            "the_chamber_106_6": "radio_the_chamber",
            "circoloco_records_radio": "radio_circoloco",
            "cocoteo_fm": "radio_cocoteo_fm",
            "dirty_south_classics": "radio_dirty_south_classics",
            "emotion_98_3": "radio_emotion",
            "flash_fm": "radio_flash_fm",
            "gloriana_blues_radio": "radio_gloriana_blues",
            "honey_fm": "radio_honey_fm",
            "kaleidoscope_fm": "radio_kaleidoscope",
            "radio_la_ola": "radio_la_ola",
            "leonida_jazz_radio": "radio_leonida_jazz",
            "thrillbilly_mud_club_radio": "radio_mudclub",
            "radio_on_u": "radio_on_u",
            "stockyard_fm": "radio_stockyard_fm",
            "symphony_fm": "radio_symphony_fm",
            "the_vault": "radio_thevault",
            "the_wipe": "radio_the_wipe",
            "vcrr": "radio_vcrr",
            "vice_city_fm": "radio_vice_city_fm",
            "v_rock": "radio_v_rock",
            "wktt": "radio_wktt",
            "worldwide_fm": "radio_worldwide_fm",
            "media_player": "radio_laperle",
            "the_sniper_of_la_perle": "radio_laperle",
        },
        "character_images": {
            "jason": "jason",
            "lucia": "lucia",
            "together": "together",
            "jason_alt": "jason_alt",
            "lucia_alt": "lucia_alt",
            "together_alt": "together_alt",
            "jason_cutesie": "jason_cutesie",
            "lucia_cutesie": "lucia_cutesie",
            "together_cutesie": "together_cutesie",
            "jason_mog": "jason_mog",
            "lucia_mog": "lucia_mog",
            "together_mog": "together_mog",
            "jason_aesthetic": "jason_aesthetic",
            "lucia_aesthetic": "lucia_aesthetic",
            "together_aesthetic": "together_aesthetic",
        },
        "minigame_images": {
            "tenebrae_lux": "game_tenebrae_lux",
            "street_trash_3": "game_street_trash_3",
            "time_jackers": "game_time_jackers",
        },
        "fallback_small_image": "",
        "fallback_small_text": "",
    },
    "buttons": [
        {
            "label": "Get GTA VI RPC Mod",
            "url": WEBSITE_URL,
        },
        {
            "label": "VISE Script Extender",
            "url": "https://github.com/letilav0/VISE",
        },
    ],
    "runners": {
        "larp": {
            "name": "LarpCity",
            "image": "runner_larp",
            "button_label": "LarpCity Runner",
            "button_url": "",
        },
        "larp_more_better": {
            "name": "larp-more-better",
            "image": "runner_larp",
            "button_label": "larp-more-better",
            "button_url": "",
        },
        "kelvaroq": {
            "name": "Kelvaroq",
            "image": "https://raw.githubusercontent.com/michaelpopi1/GTA-VI-Rich-Presence/main/assets/runners/runner_kelvaroq.png",
            "button_label": "Kelvaroq Runner",
            "button_url": "",
        },
        "clancy": {
            "name": "Clancy",
            "image": "https://raw.githubusercontent.com/michaelpopi1/GTA-VI-Rich-Presence/main/assets/runners/runner_clancy.png",
            "button_label": "Clancy Runner",
            "button_url": "",
        },
        "coroq": {
            "name": "Coroq",
            "image": "https://raw.githubusercontent.com/michaelpopi1/GTA-VI-Rich-Presence/main/assets/runners/runner_coroq.png",
            "button_label": "Coroq Runner",
            "button_url": "",
        },
        "darner": {
            "name": "Darner",
            "image": "https://raw.githubusercontent.com/michaelpopi1/GTA-VI-Rich-Presence/main/assets/runners/runner_darner.png",
            "button_label": "Darner Runner",
            "button_url": "",
        },
        "vodka": {
            "name": "VODKA",
            "image": "https://raw.githubusercontent.com/michaelpopi1/GTA-VI-Rich-Presence/main/assets/runner_vodka.gif",
            "fallback_image": "runner_vodka",
            "button_label": "VODKA Runner",
            "button_url": "",
        },
        "vodka_continued": {
            "name": "Vodka Continued",
            "image": "https://raw.githubusercontent.com/michaelpopi1/GTA-VI-Rich-Presence/main/assets/runners/runner_vodka_continued.png",
            "fallback_image": "runner_vodka",
            "button_label": "Vodka Continued",
            "button_url": "",
        },
        "vodka_rdna": {
            "name": "vodka-rdna",
            "image": "https://raw.githubusercontent.com/michaelpopi1/GTA-VI-Rich-Presence/main/assets/runner_vodka.gif",
            "fallback_image": "runner_vodka",
            "button_label": "vodka-rdna Runner",
            "button_url": "",
        },
        "tequila": {
            "name": "Tequila",
            "image": "https://raw.githubusercontent.com/michaelpopi1/GTA-VI-Rich-Presence/main/assets/runners/runner_tequila.png",
            "fallback_image": "runner_vodka",
            "button_label": "Tequila Runner",
            "button_url": "",
        },
        "anachronic": {
            "name": "Anachronic",
            "image": "https://raw.githubusercontent.com/michaelpopi1/GTA-VI-Rich-Presence/main/assets/runners/runner_anachronic.png",
            "button_label": "Anachronic Runner",
            "button_url": "",
        },
        "revive": {
            "name": "Project ReVIve",
            "image": "runner_revive",
            "button_label": "Project ReVIve",
            "button_url": "",
        },
        "victory_bogdy": {
            "name": "VIctory Bogdy",
            "image": "https://raw.githubusercontent.com/michaelpopi1/GTA-VI-Rich-Presence/main/assets/runners/runner_victory_bogdy.png",
            "fallback_image": "runner_revive",
            "button_label": "VIctory Bogdy",
            "button_url": "",
        },
        "pengvin": {
            "name": "PengVIn",
            "image": "runner_pengvin",
            "button_label": "PengVIn Runner",
            "button_url": "",
        },
        "jaxe": {
            "name": "Jaxe",
            "image": "https://raw.githubusercontent.com/michaelpopi1/GTA-VI-Rich-Presence/main/assets/runners/runner_jaxe.png",
            "button_label": "Jaxe Runner",
            "button_url": "",
        },
        "larpsandwich": {
            "name": "LarpSandwich",
            "image": "https://raw.githubusercontent.com/michaelpopi1/GTA-VI-Rich-Presence/main/assets/runners/runner_larpsandwich.png",
            "button_label": "LarpSandwich Runner",
            "button_url": "",
        },
        "cnf_larp": {
            "name": "CNF-Larp",
            "image": "runner_larp",
            "button_label": "CNF-Larp Runner",
            "button_url": "",
        },
        "cointosser": {
            "name": "CoinTosser",
            "image": "",
            "button_label": "CoinTosser Runner",
            "button_url": "",
        },
        "fidelity": {
            "name": "Fidelity",
            "image": "",
            "button_label": "Fidelity Runner",
            "button_url": "",
        },
        "hustler_amd": {
            "name": "Hustler AMD",
            "image": "https://raw.githubusercontent.com/michaelpopi1/GTA-VI-Rich-Presence/main/assets/runners/runner_hustler_amd.png",
            "button_label": "Hustler AMD",
            "button_url": "",
        },
        "polka": {
            "name": "Polka",
            "image": "https://raw.githubusercontent.com/michaelpopi1/GTA-VI-Rich-Presence/main/assets/runners/runner_polka.png",
            "button_label": "Polka Runner",
            "button_url": "",
        },
        "warp": {
            "name": "Warp",
            "image": "https://raw.githubusercontent.com/michaelpopi1/GTA-VI-Rich-Presence/main/assets/runners/runner_warp.png",
            "button_label": "Warp Runner",
            "button_url": "",
        },
        "suspect": {
            "name": "Suspect",
            "image": "https://raw.githubusercontent.com/michaelpopi1/GTA-VI-Rich-Presence/main/assets/runners/runner_suspect.png",
            "button_label": "Suspect Runner",
            "button_url": "",
        },
        "beer": {
            "name": "Beer",
            "image": "https://raw.githubusercontent.com/michaelpopi1/GTA-VI-Rich-Presence/main/assets/runners/runner_beer.png",
            "button_label": "Beer Runner",
            "button_url": "",
        },
        "nerr": {
            "name": "Nerr",
            "image": "",
            "button_label": "Nerr Runner",
            "button_url": "",
        },
        "larc_linux": {
            "name": "larc (Linux)",
            "image": "https://raw.githubusercontent.com/michaelpopi1/GTA-VI-Rich-Presence/main/assets/runners/runner_larc_linux.png",
            "button_label": "larc Runner",
            "button_url": "",
        },
        "vcrr": {
            "name": "VCRR",
            "image": "https://raw.githubusercontent.com/michaelpopi1/GTA-VI-Rich-Presence/main/assets/runners/runner_vcrr.png",
            "button_label": "VCRR Runner",
            "button_url": "",
        },
        "kestrel_next": {
            "name": "Kestrel-Next",
            "image": "https://raw.githubusercontent.com/michaelpopi1/GTA-VI-Rich-Presence/main/assets/runners/runner_kestrel_next.png",
            "button_label": "Kestrel-Next",
            "button_url": "",
        },
        "yotikz": {
            "name": "Yotikz",
            "image": "https://raw.githubusercontent.com/michaelpopi1/GTA-VI-Rich-Presence/main/assets/runners/runner_yotikz.png",
            "button_label": "Yotikz Runner",
            "button_url": "",
        },
        "mandy": {
            "name": "Mandy",
            "image": "https://raw.githubusercontent.com/michaelpopi1/GTA-VI-Rich-Presence/main/assets/runners/runner_mandy.png",
            "button_label": "Mandy Runner",
            "button_url": "",
        },
        "vilocity": {
            "name": "VILocity",
            "image": "https://raw.githubusercontent.com/michaelpopi1/GTA-VI-Rich-Presence/main/assets/runners/runner_vilocity.png",
            "button_label": "VILocity Runner",
            "button_url": "",
        },
        "x2win": {
            "name": "X2Win",
            "image": "https://raw.githubusercontent.com/michaelpopi1/GTA-VI-Rich-Presence/main/assets/runners/runner_x2win.png",
            "button_label": "X2Win Runner",
            "button_url": "",
        },
        "americas_launcher": {
            "name": "Americas Launcher",
            "image": "https://raw.githubusercontent.com/michaelpopi1/GTA-VI-Rich-Presence/main/assets/runners/runner_americas_launcher.png",
            "button_label": "Americas Launcher",
            "button_url": "",
        },
        "ps5_leonida": {
            "name": "PS5 (Leonida Menu)",
            "image": "https://raw.githubusercontent.com/michaelpopi1/GTA-VI-Rich-Presence/main/assets/runners/runner_ps5_leonida.png",
            "button_label": "Leonida SDK (PS5)",
            "button_url": "",
        },
        "ps5_etahen": {
            "name": "PS5 (etaHEN)",
            "image": "https://raw.githubusercontent.com/michaelpopi1/GTA-VI-Rich-Presence/main/assets/runners/runner_ps5_etahen.png",
            "button_label": "etaHEN (PS5)",
            "button_url": "",
        },
        "kyty_ps5": {
            "name": "KytyPS5",
            "image": "https://raw.githubusercontent.com/michaelpopi1/GTA-VI-Rich-Presence/main/assets/runners/runner_kyty_ps5.png",
            "button_label": "KytyPS5 Runner",
            "button_url": "",
        },
    },
    "ps5": {
        "enabled": False,
        "ip": "",
        "etahen_port": 8000,
        "ftp_enabled": True,
        "ftp_port": 1337,
        "ftp_path": "auto",
        "title_ids": ["PPSA38500", "PPSA01547"],
    },
    "lan_relay": {
        "mode": "local",
        "port": 47620,
        "discovery_port": 47621,
        "pin": "",
        "target_ip": "",
        "target_port": 47620,
        "auto_discover": True,
    },
    "display": {
        "enabled": True,
        "show_mission": True,
        "show_chapter": True,
        "show_progress": False,
        "show_location": True,
        "show_precise_location": True,
        "show_character": False,
        "show_character_icon": True,
        "character_icon_style": 1,
        "solo_character_icon": False,
        "icon_option": 1,
        "use_official_app_id": False,
        "show_runner_logo": False,
        "show_activity": True,
        "show_vehicle": True,
        "real_car_names": 1,
        "show_menu_state": True,
        "show_button_1": True,
        "show_button_2": False,
        "button_2_use_runner": True,
        "show_wanted": True,
        "show_radio": True,
        "radio_listening_mode": True,
        "radio_station_icon": True,
        "show_song_cover_art": False,
        "show_song_button": False,
        "song_button_service": 1,
        "show_clock": False,
        "use_12h_clock": True,
        "show_weather": False,
        "show_money": False,
        "show_speed": False,
        "show_fps": False,
        "show_elapsed": True,
        "use_mph": True,
        "show_phone_app": True,
        "phone_icon_match": False,
        "share_active_player_ping": True,
        "show_multiplayer": True,
        "detect_mods": True,
    },
    "prefer_ingame_menu_toggles": True,
    "check_updates": True,
    "auto_hotfixes": True,
    "feedback_url": "https://gta6-rpc-feedback.michaelpopi1.workers.dev/report",
    "custom_images": {
        "large": "",
        "jason": "",
        "lucia": "",
        "together": "",
    },
}

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")


# ---------------------------------------------------------------------------
# Config helpers
# ---------------------------------------------------------------------------


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def load_config(path: Path) -> dict[str, Any]:
    if not path.exists():
        save_config(path, DEFAULT_CONFIG)
        return json.loads(json.dumps(DEFAULT_CONFIG))
    try:
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
        if isinstance(raw, dict):
            merged = deep_merge(DEFAULT_CONFIG, raw)
            # Ensure newly added default runner executables are recognized on existing configs,
            # and strip legacy launcher executables that must never trigger in-game RPC.
            procs = merged.get("process_names")
            if isinstance(procs, list):
                procs[:] = [p for p in procs if _extract_basename(str(p)) not in _NON_GAME_LAUNCHER_EXES]
                existing_low = {str(p).lower() for p in procs}
                for dp in DEFAULT_CONFIG["process_names"]:
                    if dp.lower() not in existing_low:
                        procs.append(dp)
                        existing_low.add(dp.lower())
            # Migrate legacy GitHub-repo Button 1 URL to the official mod website (preserving custom URLs)
            btns = merged.get("buttons")
            if isinstance(btns, list) and btns and isinstance(btns[0], dict):
                b0_url = str(btns[0].get("url") or "").strip().rstrip("/")
                if b0_url == f"https://github.com/{GITHUB_REPO}":
                    btns[0]["url"] = WEBSITE_URL
            # Migrate stale built-in runner URLs / artwork defaults on existing configs without touching custom values
            runners = merged.get("runners")
            if isinstance(runners, dict):
                for rk, rr in runners.items():
                    if isinstance(rr, dict) and rk in DEFAULT_CONFIG["runners"]:
                        cur_u = str(rr.get("button_url") or "").strip().lower()
                        if cur_u and any(h in cur_u for h in (
                            "git.larpcity.xyz", "github.com/larpcity/", "larp-more-better",
                            "git.gtahub.st/", "git.vodka.build/", "skuza-oss/vodka", "vglalala/vodka-rdna",
                            "recompdev/tequila", "fablinoo/kelvaroq", "ka1qux/clancy",
                            "victoryx-dev/revive", "git.victorybogdy.com/", "radicle.network/",
                            "polka-port/polka", "dksus17/suspect", "sh4rron/vcrr",
                            "niansi12580/kestrel", "kosko4578/yotikz", "mandyfr/mandy",
                            "voidopcode0x/vilocity", "codefloe.com/x2win", "kytyps5/kytyps5",
                            "xs3cx/leonida-sdk-ps5", "etahen/etahen",
                        )):
                            rr["button_url"] = ""
                for vk in ("vodka", "vodka_rdna"):
                    vr = runners.get(vk)
                    if isinstance(vr, dict) and vr.get("image") == "runner_vodka":
                        vr["image"] = DEFAULT_CONFIG["runners"][vk]["image"]
                for rk in (
                    "kelvaroq", "clancy", "ps5_leonida", "ps5_etahen", "kyty_ps5",
                    "hustler_amd", "polka", "warp", "suspect", "beer", "larc_linux", "victory_bogdy",
                    "vcrr", "kestrel_next", "yotikz", "mandy", "vilocity", "x2win",
                ):
                    rr = runners.get(rk)
                    if isinstance(rr, dict) and rr.get("image") == "":
                        rr["image"] = DEFAULT_CONFIG["runners"][rk]["image"]
            ps5_cfg = merged.get("ps5")
            if isinstance(ps5_cfg, dict) and isinstance(ps5_cfg.get("title_ids"), list):
                existing_tids = {str(t).strip().upper() for t in ps5_cfg["title_ids"]}
                for dtid in DEFAULT_CONFIG["ps5"]["title_ids"]:
                    if dtid.upper() not in existing_tids:
                        ps5_cfg["title_ids"].append(dtid)
                        existing_tids.add(dtid.upper())
            # Migrate legacy default Cloudflare Workers subdomain to the current relay endpoint
            cur_fb = str(merged.get("feedback_url") or "").strip()
            def_fb = str(DEFAULT_CONFIG.get("feedback_url") or "").strip()
            if cur_fb and cur_fb != def_fb and cur_fb.startswith("https://gta6-rpc-feedback.") and cur_fb.endswith(".workers.dev/report"):
                merged["feedback_url"] = def_fb
            return merged
    except Exception as exc:
        print(f"[warn] failed to read {path}: {exc}; using defaults", file=sys.stderr)
    return json.loads(json.dumps(DEFAULT_CONFIG))


def save_config(path: Path, cfg: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(cfg, indent=2) + "\n"
    tmp = path.with_name(f".{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    try:
        tmp.write_text(payload, encoding="utf-8")
        last_err: Optional[OSError] = None
        for attempt in range(6):
            try:
                tmp.replace(path)
                last_err = None
                break
            except PermissionError as exc:
                last_err = exc
                time.sleep(0.03 * (attempt + 1))
        if last_err is not None:
            raise last_err
    finally:
        try:
            if tmp.exists():
                tmp.unlink()
        except OSError:
            pass


# ---------------------------------------------------------------------------
# Path auto-discovery (cross-platform, strictly read-only)
# ---------------------------------------------------------------------------


_VISE_JSON_NAMES: tuple[str, ...] = ("discord_rpc.json", "gta6-discord-rpc.json")


def _script_hook_settings_files(runner_dirs: Optional[list[Path]] = None) -> list[Path]:
    """Collect candidate Coroq / Kelvaroq JSON settings files (no file extension)."""
    files: list[Path] = []
    seen: set[str] = set()

    def _add(p: Path) -> None:
        key = str(p).lower()
        if key not in seen:
            seen.add(key)
            files.append(p)

    if runner_dirs:
        for rd in runner_dirs:
            for base in (rd, rd.parent):
                _add(base / "settings")
                _add(base / "settings.json")
    if sys.platform == "win32":
        for env_key in ("APPDATA", "LOCALAPPDATA"):
            env_base = os.environ.get(env_key)
            if not env_base:
                continue
            bp = Path(env_base)
            for host in ("Coroq", "Kelvaroq"):
                _add(bp / host / "settings")
                _add(bp / host / "settings.json")
    return files


_JSON_FILE_CACHE: dict[str, tuple[int, int, dict[str, Any]]] = {}


def _read_json_file_cached(path: Path) -> Optional[dict[str, Any]]:
    """Read and parse a small JSON dict file, reusing the parsed dict while (mtime_ns, size) are unchanged."""
    key = str(path)
    try:
        st = path.stat()
    except OSError:
        _JSON_FILE_CACHE.pop(key, None)
        return None
    cached = _JSON_FILE_CACHE.get(key)
    if cached is not None and cached[0] == st.st_mtime_ns and cached[1] == st.st_size:
        return cached[2]
    try:
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        _JSON_FILE_CACHE.pop(key, None)
        return None
    if not isinstance(raw, dict):
        _JSON_FILE_CACHE.pop(key, None)
        return None
    if len(_JSON_FILE_CACHE) >= 64:
        _JSON_FILE_CACHE.clear()
    _JSON_FILE_CACHE[key] = (st.st_mtime_ns, st.st_size, raw)
    return raw


def _read_script_hook_host_settings(
    settings_files: Optional[list[Path]] = None,
    runner_dirs: Optional[list[Path]] = None,
) -> tuple[list[Path], list[Path], Optional[bool]]:
    """
    Read Coroq / Kelvaroq launcher 'settings' JSON files strictly read-only.
    Returns:
      - hook_dirs: parent folders of registered script-hook DLLs (e.g. vise_kelvaroq_hook.dll)
        from top-level 'scriptHooks' and per-game 'library[*].scriptHooks'
      - data_dirs: configured save 'data' path and any player profile folders
      - coroq_discord_active: True if a Coroq settings file has built-in Discord presence enabled
        (discordHidden is False/absent), False if hidden, None if no Coroq settings file found.
    """
    if settings_files is None:
        settings_files = _script_hook_settings_files(runner_dirs)
    hook_dirs: list[Path] = []
    data_dirs: list[Path] = []
    seen_hooks: set[str] = set()
    seen_data: set[str] = set()
    coroq_discord_active: Optional[bool] = None

    def _add_hook_dll(dll_str: Any) -> None:
        if not isinstance(dll_str, str):
            return
        cleaned = dll_str.strip()
        if not cleaned or not cleaned.lower().endswith(".dll"):
            return
        parent = Path(cleaned).parent
        key = str(parent).lower()
        if key and key not in seen_hooks:
            seen_hooks.add(key)
            hook_dirs.append(parent)

    def _add_data_dir(dir_str: Any) -> None:
        if not isinstance(dir_str, str):
            return
        cleaned = dir_str.strip()
        if not cleaned:
            return
        p = Path(cleaned)
        key = str(p).lower()
        if key not in seen_data:
            seen_data.add(key)
            data_dirs.append(p)

    for sf in settings_files:
        raw = _read_json_file_cached(sf)
        if raw is None:
            continue
        is_coroq_file = "coroq" in str(sf).lower()
        if is_coroq_file and coroq_discord_active is None and (
            "schema_version" in raw or "discordHidden" in raw or "scriptHooks" in raw
        ):
            coroq_discord_active = not bool(raw.get("discordHidden", False))

        # Top-level enabled script hooks
        top_hooks = raw.get("scriptHooks")
        if isinstance(top_hooks, list):
            for hp in top_hooks:
                _add_hook_dll(hp)

        # Per-game overrides in library[*].scriptHooks
        library = raw.get("library")
        if isinstance(library, list):
            for entry in library:
                if not isinstance(entry, dict):
                    continue
                gh = entry.get("scriptHooks")
                if isinstance(gh, list):
                    for hp in gh:
                        _add_hook_dll(hp)

        # Active player profile save folder (prioritized) + other profiles + top-level 'data'
        active_prof = str(raw.get("profile") or "").strip()
        profiles = raw.get("profiles")
        if isinstance(profiles, list):
            for prof in profiles:
                if isinstance(prof, dict) and active_prof and str(prof.get("id") or "").strip() == active_prof:
                    _add_data_dir(prof.get("folder"))
            for prof in profiles:
                if isinstance(prof, dict):
                    _add_data_dir(prof.get("folder"))
        _add_data_dir(raw.get("data"))

    return hook_dirs, data_dirs, coroq_discord_active


_VODKA_FAMILY_APP_DIRS: tuple[str, ...] = (
    "app.tequila.launcher",
    "app.skuza.vodka",
    "app.vglalala.vodka-rdna",
    "vodka-continued",
    "app.polka.launcher",
)


def _read_vodka_family_launcher_configs() -> tuple[list[Path], list[Path], Optional[bool]]:
    """
    Read VODKA / Vodka Continued / Tequila / Polka launcher-config.json files (read-only).
    Returns:
      - exe_dirs: runner executable directories (from paths.larpExe / vodkaExe / exePath)
      - data_dirs: configured save data directories (from paths.dataDir / data_dir)
      - tequila_discord_active: True if Tequila's config explicitly enables built-in Discord RPC
    """
    exe_dirs: list[Path] = []
    data_dirs: list[Path] = []
    seen_exes: set[str] = set()
    seen_data: set[str] = set()
    tequila_discord_active: Optional[bool] = None

    roots: list[Path] = []
    if sys.platform == "win32":
        for env_key in ("APPDATA", "LOCALAPPDATA"):
            env_base = os.environ.get(env_key)
            if env_base:
                roots.append(Path(env_base))
    else:
        xdg_data = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
        xdg_cfg = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
        roots.extend([xdg_cfg, xdg_data])

    for base in roots:
        for ldir_name in _VODKA_FAMILY_APP_DIRS:
            lcfg = base / ldir_name / "launcher-config.json"
            raw_lc = _read_json_file_cached(lcfg)
            if raw_lc is None:
                continue
            if ldir_name == "app.tequila.launcher" and tequila_discord_active is None:
                disc_obj = raw_lc.get("discord")
                if isinstance(disc_obj, dict) and isinstance(disc_obj.get("enabled"), bool):
                    tequila_discord_active = disc_obj["enabled"]
                if tequila_discord_active is None:
                    for dk in ("discordRpc", "discord_rpc", "discordRichPresence", "discordPresence"):
                        if dk in raw_lc and isinstance(raw_lc[dk], bool):
                            tequila_discord_active = raw_lc[dk]
                            break
                if tequila_discord_active is None:
                    for sect in ("launcher", "appearance", "general", "settings"):
                        sub = raw_lc.get(sect)
                        if isinstance(sub, dict):
                            for dk in ("discordRpc", "discord_rpc", "discordRichPresence", "discordPresence"):
                                if dk in sub and isinstance(sub[dk], bool):
                                    tequila_discord_active = sub[dk]
                                    break
            paths_obj = raw_lc.get("paths")
            if isinstance(paths_obj, dict):
                for ek in ("larpExe", "larp_exe", "vodkaExe", "vodka_exe", "exePath", "exe_path"):
                    val = paths_obj.get(ek)
                    if isinstance(val, str) and val.strip():
                        ed = Path(val.strip()).parent
                        key = str(ed).lower()
                        if key and key not in seen_exes:
                            seen_exes.add(key)
                            exe_dirs.append(ed)
                for dk in ("dataDir", "data_dir"):
                    val = paths_obj.get(dk)
                    if isinstance(val, str) and val.strip():
                        dd = Path(val.strip())
                        key = str(dd).lower()
                        if key and key not in seen_data:
                            seen_data.add(key)
                            data_dirs.append(dd)

    return exe_dirs, data_dirs, tequila_discord_active


_AMERICAS_PATH_KEYS: tuple[str, ...] = (
    "CustomRunnersDir",
    "VodkaRoot",
    "VodkaInstallDir",
    "VodkaContinuedDir",
    "DarnerFolder",
    "CnfFolder",
    "CnfCommunityFolder",
    "CnfAmdFolder",
    "ReVIctoryFolder",
    "FoxHoundFolder",
    "MiniXsFolder",
    "LmbDir",
    "GameFolder",
)
_LINUX_XDG_RUNNER_DIRS: tuple[str, ...] = (
    "vodka-continued",
    "vodka",
    "darner",
    "coroq",
    "tequila",
    "kelvaroq",
    "clancy",
    "larp",
)


def _read_americas_launcher_config() -> tuple[list[Path], Optional[bool], str]:
    """
    Read Americas Launcher's config.json on Windows and Linux (read-only).
    Returns:
      - runner_dirs: configured runner & custom runner directories
      - discord_rpc_enabled: True if Americas Launcher's built-in DiscordRpcEnabled is on
      - selected_runner_id: SelectedRunnerId string if present
    """
    runner_dirs: list[Path] = []
    seen: set[str] = set()
    discord_rpc_enabled: Optional[bool] = None
    selected_runner_id: str = ""

    def _add_dir(raw_val: Any) -> None:
        if not isinstance(raw_val, str) or not raw_val.strip():
            return
        try:
            p = Path(raw_val.strip()).expanduser()
        except OSError:
            return
        key = str(p).lower()
        if key and key not in seen:
            seen.add(key)
            runner_dirs.append(p)

    al_dirs: list[Path] = []
    if sys.platform == "win32":
        for env_key in ("APPDATA", "LOCALAPPDATA"):
            env_base = os.environ.get(env_key)
            if env_base:
                al_dirs.append(Path(env_base) / "AmericasLauncher")
        al_dirs.append(Path.home() / ".local" / "share" / "AmericasLauncher")
    else:
        xdg_data = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
        xdg_cfg = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
        al_dirs.extend([xdg_data / "AmericasLauncher", xdg_cfg / "AmericasLauncher"])

    found_any_config = False
    for al_dir in al_dirs:
        al_cfg = al_dir / "config.json"
        raw_al = _read_json_file_cached(al_cfg)
        if isinstance(raw_al, dict):
            found_any_config = True
            if isinstance(raw_al.get("DiscordRpcEnabled"), bool):
                if raw_al["DiscordRpcEnabled"]:
                    discord_rpc_enabled = True
                elif discord_rpc_enabled is None:
                    discord_rpc_enabled = False
            if not selected_runner_id and isinstance(raw_al.get("SelectedRunnerId"), str):
                selected_runner_id = raw_al["SelectedRunnerId"].strip()
            for key in _AMERICAS_PATH_KEYS:
                val = raw_al.get(key)
                _add_dir(val)
                if key == "CustomRunnersDir" and isinstance(val, str) and val.strip():
                    croot = Path(val.strip()).expanduser()
                    try:
                        if croot.is_dir():
                            for child in croot.iterdir():
                                if child.is_dir() and not child.is_symlink():
                                    _add_dir(str(child))
                    except OSError:
                        pass
            prf = raw_al.get("PlayerRunnerFolders")
            if isinstance(prf, list):
                for item in prf:
                    _add_dir(item)
            for map_key in ("CustomRunnerLocalFolders", "LinkedRunners"):
                m = raw_al.get(map_key)
                if isinstance(m, dict):
                    for mv in m.values():
                        if isinstance(mv, str):
                            _add_dir(mv)
                        elif isinstance(mv, dict):
                            for sub_k in ("path", "Path", "folder", "Folder", "dir", "Dir", "installDir", "InstallDir"):
                                if isinstance(mv.get(sub_k), str):
                                    _add_dir(mv[sub_k])
                                    break
        runners_sub = al_dir / "runners"
        try:
            if runners_sub.is_dir():
                for child in runners_sub.iterdir():
                    if child.is_dir() and not child.is_symlink():
                        _add_dir(str(child))
        except OSError:
            pass

    if not sys.platform.startswith("win") and found_any_config:
        xdg_data = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
        for sibling in _LINUX_XDG_RUNNER_DIRS:
            sp = xdg_data / sibling
            try:
                if sp.is_dir() and not sp.is_symlink():
                    _add_dir(str(sp))
            except OSError:
                pass

    return runner_dirs, discord_rpc_enabled, selected_runner_id


def _detect_vise_scripts_dir() -> Optional[Path]:
    """Best-effort auto-detection of an installed VISE scripts directory for install.cmd / install.sh."""
    hook_dirs, _, _ = _read_script_hook_host_settings()
    for hd in hook_dirs:
        if (hd / "scripts").is_dir():
            return hd / "scripts"
    for hd in hook_dirs:
        if hd.is_dir():
            return hd / "scripts"
    al_dirs, _, _ = _read_americas_launcher_config()
    al_fallback: Optional[Path] = None
    for ad in al_dirs:
        for cand in (ad / "scripts", ad / "bin" / "scripts", ad / "native" / "scripts", ad / "VISE-Hook" / "scripts"):
            if cand.is_dir():
                if _looks_like_vise_root(cand.parent) or (cand / "discord_rpc.luau").is_file():
                    return cand
                if al_fallback is None:
                    al_fallback = cand
    exe_dirs, _, _ = _read_vodka_family_launcher_configs()
    for ed in exe_dirs:
        for cand in (ed / "scripts", ed / "bin" / "scripts", ed / "native" / "scripts"):
            if cand.is_dir():
                return cand
    if al_fallback is not None:
        return al_fallback
    if sys.platform == "win32":
        local_app = os.environ.get("LOCALAPPDATA")
        if local_app:
            for cand in (
                Path(local_app) / "warp-hustler" / "program" / "scripts",
                Path(local_app) / "Suspect" / "native" / "scripts",
                Path(local_app) / "Suspect" / "native" / "native" / "scripts",
            ):
                if cand.is_dir():
                    return cand
    else:
        xdg_data = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
        for sub_name in _LINUX_XDG_RUNNER_DIRS:
            for cand in (xdg_data / sub_name / "scripts", xdg_data / sub_name / "bin" / "scripts"):
                if cand.is_dir() and (_looks_like_vise_root(cand.parent) or (cand / "discord_rpc.luau").is_file()):
                    return cand
    return None


def detect_vise_json(cfg_val: str, runner_dirs: Optional[list[Path]] = None) -> Optional[Path]:
    explicit_path: Optional[Path] = None
    if cfg_val and cfg_val != "auto":
        explicit_path = Path(cfg_val).expanduser()
    candidates: list[Path] = []
    hook_dirs, _, _ = _read_script_hook_host_settings(runner_dirs=runner_dirs)
    is_script_hook_runner = bool(
        runner_dirs
        and any("coroq" in str(rd).lower() or "kelvaroq" in str(rd).lower() for rd in runner_dirs)
    )
    # Prioritize the LIVE running runner folder before a stale config.json path so build-hopping works seamlessly.
    if runner_dirs:
        runner_hits: list[tuple[float, Path]] = []
        runner_installed: list[Path] = []
        for rd in runner_dirs:
            for jname in _VISE_JSON_NAMES:
                for c in (
                    rd / "scripts" / ".data" / jname,
                    rd / "bin" / "scripts" / ".data" / jname,
                    rd / "VISE-Hook" / "scripts" / ".data" / jname,
                    rd / "engine" / "scripts" / ".data" / jname,
                    rd / "runtime" / "scripts" / ".data" / jname,
                    rd / "runtime" / "bin" / "scripts" / ".data" / jname,
                    rd / "native" / "scripts" / ".data" / jname,
                    rd / "bin" / "native" / "scripts" / ".data" / jname,
                    rd / "amd" / "scripts" / ".data" / jname,
                    rd.parent / "scripts" / ".data" / jname,
                    rd.parent / "bin" / "scripts" / ".data" / jname,
                    rd.parent / "native" / "scripts" / ".data" / jname,
                    rd.parent / "amd" / "scripts" / ".data" / jname,
                    rd.parent / "VISE-Hook" / "scripts" / ".data" / jname,
                ):
                    candidates.append(c)
                    try:
                        if c.is_file():
                            runner_hits.append((c.stat().st_mtime, c))
                        elif is_vise_installed(c):
                            runner_installed.append(c)
                    except OSError:
                        continue
        if is_script_hook_runner:
            for hd in hook_dirs:
                for jname in _VISE_JSON_NAMES:
                    c = hd / "scripts" / ".data" / jname
                    candidates.append(c)
                    try:
                        if c.is_file():
                            runner_hits.append((c.stat().st_mtime, c))
                        elif is_vise_installed(c):
                            runner_installed.append(c)
                    except OSError:
                        continue
        if runner_hits:
            runner_hits.sort(key=lambda item: item[0], reverse=True)
            return runner_hits[0][1]
        if runner_installed:
            return runner_installed[0]
    if explicit_path is not None and is_vise_installed(explicit_path):
        return explicit_path
    for hd in hook_dirs:
        for jname in _VISE_JSON_NAMES:
            candidates.append(hd / "scripts" / ".data" / jname)
    al_runner_dirs, _, _ = _read_americas_launcher_config()
    for ad in al_runner_dirs:
        for jname in _VISE_JSON_NAMES:
            candidates.append(ad / "scripts" / ".data" / jname)
            candidates.append(ad / "bin" / "scripts" / ".data" / jname)
            candidates.append(ad / "native" / "scripts" / ".data" / jname)
            candidates.append(ad / "VISE-Hook" / "scripts" / ".data" / jname)
    vf_exe_dirs, _, _ = _read_vodka_family_launcher_configs()
    for ed in vf_exe_dirs:
        for jname in _VISE_JSON_NAMES:
            candidates.append(ed / "scripts" / ".data" / jname)
            candidates.append(ed / "bin" / "scripts" / ".data" / jname)
            candidates.append(ed / "native" / "scripts" / ".data" / jname)
    warp_home = os.environ.get("WARP_HOME")
    if warp_home:
        for jname in _VISE_JSON_NAMES:
            candidates.append(Path(warp_home).expanduser() / "program" / "scripts" / ".data" / jname)
    for jname in _VISE_JSON_NAMES:
        candidates.extend([
            SCRIPT_DIR.parent / "bin" / "scripts" / ".data" / jname,
            SCRIPT_DIR / "scripts" / ".data" / jname,
            SCRIPT_DIR.parent / "scripts" / ".data" / jname,
        ])
    if sys.platform == "win32":
        local_app = os.environ.get("LOCALAPPDATA")
        app_data = os.environ.get("APPDATA")
        prog_files = os.environ.get("ProgramFiles")
        if local_app or app_data or prog_files:
            for mod_host in ("Kelvaroq", "Coroq"):
                # VISE Manager v1.0.1+ 1-click Coroq/Kelvaroq hook bundle (<host>\VISE-Hook\)
                host_roots: list[Path] = []
                if local_app:
                    host_roots.append(Path(local_app) / mod_host)
                    host_roots.append(Path(local_app) / "Programs" / mod_host)
                if app_data:
                    host_roots.append(Path(app_data) / mod_host)
                if prog_files:
                    host_roots.append(Path(prog_files) / mod_host)
                for host_root in host_roots:
                    if not host_root.is_dir():
                        continue
                    hook_data = host_root / "VISE-Hook" / "scripts" / ".data"
                    if hook_data.is_dir():
                        for jname in _VISE_JSON_NAMES:
                            candidates.append(hook_data / jname)
                if local_app:
                    host_mods = Path(local_app) / mod_host / "mods"
                    if host_mods.is_dir():
                        for jname in _VISE_JSON_NAMES:
                            for pat in (f"scripts/.data/{jname}", f"*/scripts/.data/{jname}", f"*/*/scripts/.data/{jname}"):
                                for hit in host_mods.glob(pat):
                                    candidates.append(hit)
        if local_app:
            vb_versions = Path(local_app) / "VIctoryBogdy" / "launcher" / "versions"
            if vb_versions.is_dir():
                for jname in _VISE_JSON_NAMES:
                    for pat in (f"*/bin/scripts/.data/{jname}", f"*/scripts/.data/{jname}"):
                        for hit in vb_versions.glob(pat):
                            candidates.append(hit)
            for env_base in (local_app, app_data):
                if not env_base:
                    continue
                minixs_dir = Path(env_base) / "MiniXS"
                if minixs_dir.is_dir():
                    for jname in _VISE_JSON_NAMES:
                        for pat in (f"scripts/.data/{jname}", f"bin/scripts/.data/{jname}", f"*/bin/scripts/.data/{jname}"):
                            for hit in minixs_dir.glob(pat):
                                candidates.append(hit)
                for mgr_name in ("ViceLauncher", "Lucid", "Aviary", "aVIary", "Palm"):
                    mgr_dir = Path(env_base) / mgr_name
                    if mgr_dir.is_dir():
                        for jname in _VISE_JSON_NAMES:
                            for pat in (
                                f"scripts/.data/{jname}",
                                f"*/bin/scripts/.data/{jname}",
                                f"*/*/bin/scripts/.data/{jname}",
                                f"*/scripts/.data/{jname}",
                            ):
                                for hit in mgr_dir.glob(pat):
                                    candidates.append(hit)
        if local_app:
            for jname in _VISE_JSON_NAMES:
                candidates.append(Path(local_app) / "warp-hustler" / "program" / "scripts" / ".data" / jname)
                candidates.append(Path(local_app) / "Suspect" / "native" / "scripts" / ".data" / jname)
                candidates.append(Path(local_app) / "Suspect" / "native" / "native" / "scripts" / ".data" / jname)
    else:
        xdg_data = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
        for jname in _VISE_JSON_NAMES:
            candidates.extend([
                Path("/opt/xmem/scripts/.data") / jname,
                xdg_data / "xmem" / "scripts" / ".data" / jname,
                xdg_data / "vesper" / "scripts" / ".data" / jname,
                xdg_data / "warp-hustler" / "program" / "scripts" / ".data" / jname,
            ])
            for sibling in _LINUX_XDG_RUNNER_DIRS:
                candidates.append(xdg_data / sibling / "scripts" / ".data" / jname)
                candidates.append(xdg_data / sibling / "bin" / "scripts" / ".data" / jname)
        pengvin_home = xdg_data / "PengVIn"
        if pengvin_home.is_dir():
            for jname in _VISE_JSON_NAMES:
                candidates.append(pengvin_home / "scripts" / ".data" / jname)
            pengvin_mods = pengvin_home / "mods"
            if pengvin_mods.is_dir():
                for jname in _VISE_JSON_NAMES:
                    for pat in (f"scripts/.data/{jname}", f"*/scripts/.data/{jname}", f"*/*/scripts/.data/{jname}"):
                        for hit in pengvin_mods.glob(pat):
                            candidates.append(hit)
    existing_hits: list[tuple[float, Path]] = []
    for c in candidates:
        try:
            if c.is_file():
                existing_hits.append((c.stat().st_mtime, c))
        except OSError:
            continue
    if existing_hits:
        existing_hits.sort(key=lambda item: item[0], reverse=True)
        return existing_hits[0][1]
    # Preserve explicit config path if nothing else was found on disk
    if explicit_path is not None:
        return explicit_path
    # Default expected path even before first game run
    return candidates[0]


def is_vise_installed(vise_path: Optional[Path]) -> bool:
    """Returns True if VISE's discord_rpc.luau (flat or v1.0.0 package) or storage JSON exists on disk."""
    if not vise_path:
        return False
    try:
        if vise_path.is_file():
            return True
        scripts_dir = vise_path.parent.parent
        if (scripts_dir / "discord_rpc.luau").is_file():
            return True
        pkg_luau = scripts_dir.parent / "packages" / "gta6-discord-rpc" / "scripts" / "discord_rpc.luau"
        return pkg_luau.is_file()
    except OSError:
        return False


def _runner_roots_from_vise(vise_json: Optional[Path]) -> list[Path]:
    roots: list[Path] = []
    if vise_json:
        # <Runner>/bin/scripts/.data/discord_rpc.json -> <Runner>/bin and <Runner>
        for parent in vise_json.parents:
            if parent.name in ("scripts", ".data"):
                continue
            roots.append(parent)
            if len(roots) >= 3:
                break
    return roots


def detect_larp_data_dirs(
    cfg_val: str,
    vise_json: Optional[Path] = None,
    runner_dirs: Optional[list[Path]] = None,
) -> list[Path]:
    """Returns all existing candidate save data directories (Larp, Clancy, Kelvaroq, Vodka, runner roots)."""
    if cfg_val and cfg_val != "auto":
        p = Path(cfg_val).expanduser()
        return [p] if p.is_dir() else []
    xdg_data = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    xdg_cfg = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    larp_home = os.environ.get("LARP_HOME")
    clancy_home = os.environ.get("CLANCY_HOME")
    candidates: list[Path] = []
    if larp_home:
        candidates.append(Path(larp_home).expanduser() / "data")
    if clancy_home:
        candidates.append(Path(clancy_home).expanduser() / "data")
    _, hook_data_dirs, _ = _read_script_hook_host_settings(runner_dirs=runner_dirs)
    candidates.extend(hook_data_dirs)
    _, vf_data_dirs, _ = _read_vodka_family_launcher_configs()
    candidates.extend(vf_data_dirs)
    al_runner_dirs, _, _ = _read_americas_launcher_config()
    for ad in al_runner_dirs:
        candidates.append(ad / "data")
        candidates.append(ad / "native" / "data")
        candidates.append(ad)
    warp_home = os.environ.get("WARP_HOME")
    if warp_home:
        candidates.append(Path(warp_home).expanduser() / "data")
    if sys.platform == "win32":
        for env_key in ("APPDATA", "LOCALAPPDATA"):
            base = os.environ.get(env_key)
            if base:
                bp = Path(base)
                candidates.append(bp / "larp" / "data")
                candidates.append(bp / "larp-epoch3-frontier" / "data")
                candidates.append(bp / "clancy" / "data")
                candidates.append(bp / "Kelvaroq" / "data")
                candidates.append(bp / "Kelvaroq")
                candidates.append(bp / "Coroq" / "data")
                candidates.append(bp / "Coroq")
                candidates.append(bp / "app.skuza.vodka" / "data")
                candidates.append(bp / "app.tequila.launcher" / "data")
                candidates.append(bp / "app.polka.launcher" / "data")
                candidates.append(bp / "VodkaContinued" / "Native" / "data")
                candidates.append(bp / "warp-hustler" / "data")
                candidates.append(bp / "Hustler" / "data")
                candidates.append(bp / "HustlerAMD" / "data")
                candidates.append(bp / "HustlerAMD")
                candidates.append(bp / "Suspect" / "native" / "native" / "data")
                candidates.append(bp / "Suspect" / "native" / "data")
                candidates.append(bp / "Suspect" / "native")
                candidates.append(bp / "Suspect" / "data")
                candidates.append(bp / "Suspect")
    candidates.append(xdg_data / "larp" / "data")
    candidates.append(xdg_data / "clancy" / "data")
    candidates.append(xdg_data / "Kelvaroq" / "data")
    candidates.append(xdg_data / "PengVIn")
    candidates.append(xdg_data / "vodka-continued" / "data")
    candidates.append(xdg_data / "vodka-continued")
    candidates.append(xdg_data / "app.skuza.vodka" / "data")
    candidates.append(xdg_cfg / "app.skuza.vodka" / "data")
    candidates.append(xdg_data / "warp-hustler" / "state" / "data")
    candidates.append(xdg_data / "warp-hustler" / "data")
    candidates.append(xdg_data / "KytyPS5-Native" / "data")
    candidates.append(xdg_data / "KytyPS5-Native" / "package")
    active_runner_cands: list[Path] = []
    if runner_dirs:
        for rd in runner_dirs:
            active_runner_cands.append(rd / "data")
            active_runner_cands.append(rd / "native" / "data")
            active_runner_cands.append(rd)
            active_runner_cands.append(rd.parent / "data")
            active_runner_cands.append(rd.parent)
            active_runner_cands.append(rd.parent.parent / "data")
    for root in _runner_roots_from_vise(vise_json):
        active_runner_cands.append(root / "data")
        active_runner_cands.append(root / "native" / "data")
        active_runner_cands.append(root)
    candidates = active_runner_cands + candidates
    candidates.append(SCRIPT_DIR.parent / "data")
    existing: list[Path] = []
    seen: set[str] = set()
    for c in candidates:
        try:
            if c.is_dir():
                k = str(c.resolve()).lower()
                if k not in seen:
                    seen.add(k)
                    existing.append(c)
        except OSError:
            continue
    return existing


def detect_larp_data_dir(
    cfg_val: str,
    vise_json: Optional[Path] = None,
    runner_dirs: Optional[list[Path]] = None,
) -> Optional[Path]:
    dirs = detect_larp_data_dirs(cfg_val, vise_json, runner_dirs)
    if dirs:
        return dirs[0]
    if cfg_val and cfg_val != "auto":
        return Path(cfg_val).expanduser()
    xdg_data = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    return xdg_data / "larp" / "data"


def detect_play_log(
    cfg_val: str,
    vise_json: Optional[Path] = None,
    runner_dirs: Optional[list[Path]] = None,
) -> Optional[Path]:
    if cfg_val and cfg_val != "auto":
        return Path(cfg_val).expanduser()
    xdg_data = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    larp_home = os.environ.get("LARP_HOME")
    clancy_home = os.environ.get("CLANCY_HOME")
    candidates: list[Path] = []
    if runner_dirs:
        for rd in runner_dirs:
            candidates.append(rd / "logs" / "play.log")
            candidates.append(rd / "play.log")
            candidates.append(rd.parent / "logs" / "play.log")
            candidates.append(rd.parent / "play.log")
            candidates.append(rd.parent.parent / "logs" / "play.log")
    for root in _runner_roots_from_vise(vise_json):
        candidates.append(root / "logs" / "play.log")
        candidates.append(root / "play.log")
    if larp_home:
        candidates.append(Path(larp_home).expanduser() / "play.log")
    if clancy_home:
        candidates.append(Path(clancy_home).expanduser() / "play.log")
    if sys.platform == "win32":
        for env_key in ("APPDATA", "LOCALAPPDATA"):
            base = os.environ.get(env_key)
            if base:
                bp = Path(base)
                candidates.append(bp / "larp" / "play.log")
                candidates.append(bp / "clancy" / "play.log")
                candidates.append(bp / "Kelvaroq" / "logs" / "play.log")
                candidates.append(bp / "Kelvaroq" / "play.log")
                candidates.append(bp / "app.skuza.vodka" / "play.log")
                candidates.append(bp / "app.skuza.vodka" / "logs" / "play.log")
                candidates.append(bp / "app.tequila.launcher" / "play.log")
                candidates.append(bp / "app.tequila.launcher" / "logs" / "play.log")
                candidates.append(bp / "HustlerAMD" / "play.log")
                candidates.append(bp / "HustlerAMD" / "logs" / "play.log")
                candidates.append(bp / "VodkaContinued" / "Native" / "play.log")
    candidates.append(xdg_data / "larp" / "play.log")
    candidates.append(xdg_data / "clancy" / "play.log")
    candidates.append(SCRIPT_DIR.parent / "logs" / "play.log")
    for c in candidates:
        try:
            if c.is_file():
                return c
        except OSError:
            continue
    return candidates[0]


# ---------------------------------------------------------------------------
# Game process detection
# ---------------------------------------------------------------------------


def _linux_boot_time() -> Optional[float]:
    try:
        for line in Path("/proc/stat").read_text(encoding="utf-8", errors="ignore").splitlines():
            if line.startswith("btime "):
                return float(line.split()[1])
    except OSError:
        pass
    return None


def _linux_proc_start_epoch(pid_dir: Path, boot_time: Optional[float]) -> Optional[int]:
    if boot_time is None:
        return None
    try:
        stat_txt = (pid_dir / "stat").read_text(encoding="utf-8", errors="ignore")
        after_comm = stat_txt.rsplit(") ", 1)[1].split()
        # Field 22 (starttime) is index 19 after the ") " delimiter
        start_ticks = int(after_comm[19])
        clk_tck = os.sysconf(os.sysconf_names["SC_CLK_TCK"])
        return int(boot_time + (start_ticks / clk_tck))
    except Exception:
        return None


def _extract_basename(token: str) -> str:
    """Extract lowercase executable basename across both POSIX '/' and Windows '\\' separators."""
    s = token.strip().strip('"').strip("'")
    if not s:
        return ""
    s = s.replace("\\", "/")
    return s.rsplit("/", 1)[-1].lower()


RUNNER_BY_PROCESS: dict[str, str] = {
    "larp.exe": "larp",
    "larp-znver5.exe": "larp_more_better",
    "lmb.exe": "larp_more_better",
    "larpmorebetter.exe": "larp_more_better",
    "cnf-larp.exe": "cnf_larp",
    "clancy.exe": "clancy",
    "kelvaroq-engine.exe": "kelvaroq",
    "coroq-engine.exe": "coroq",
    "coroq-engine-znver4.exe": "coroq",
    "coroq-engine-znver5.exe": "coroq",
    "darner.exe": "darner",
    "jaxe.exe": "jaxe",
    "cointosser.exe": "cointosser",
    "fidelity-hustler.exe": "fidelity",
    "victory.exe": "revive",
    "victory-runtime.exe": "revive",
    "revive-runtime.exe": "revive",
    "revictory.exe": "revive",
    "nvictory.exe": "revive",
    "vodka.exe": "vodka",
    "vodka-continued.exe": "vodka_continued",
    "vodka-rdna.exe": "vodka_rdna",
    "vodka-coop.exe": "vodka",
    "tequila.exe": "tequila",
    "warp-game.exe": "warp",
    "suspect-native.exe": "suspect",
    "beer.exe": "beer",
    "larc-linux": "larc_linux",
    "vcrr.exe": "vcrr",
    "kestrel-next.exe": "kestrel_next",
    "mandy.exe": "mandy",
    "vilocity.exe": "vilocity",
    "x2win.exe": "x2win",
    "kyty_emulator": "kyty_ps5",
    "kyty_emulator.exe": "kyty_ps5",
    "minixs.exe": "minixs",
    "pengvin": "pengvin",
    "pengvin.exe": "pengvin",
    "xmem": "xmem",
    "xmem.exe": "xmem",
    "xmem-win.exe": "xmem",
    "vesper": "vesper",
    "vesper.exe": "vesper",
}

RUNNER_WILDCARD_PATTERNS: tuple[str, ...] = (
    "larp-*.exe",
    "larp_*.exe",
    "lmb*.exe",
    "larpmorebetter*.exe",
    "larpslop.exe",
    "cnf-larp*.exe",
    "vodka-*.exe",
    "vodka_*.exe",
    "tequila*.exe",
    "minixs*.exe",
    "minivi*.exe",
    "darner*.exe",
    "hustler*.exe",
    "fidelity-hustler*.exe",
    "coroq-engine*.exe",
    "cointosser*.exe",
    "warp-game*.exe",
    "suspect-native*.exe",
    "beer*.exe",
    "larc-linux*",
    "kestrel*.exe",
    "bandaid*.exe",
    "ravana*.exe",
    "sandbar*.exe",
    "victory*.exe",
    "revictory*.exe",
    "nvictory*.exe",
    "revive-runtime*.exe",
    "clancy*.exe",
    "kelvaroq-engine*.exe",
    "pengvin*.exe",
    "xmem*.exe",
    "vesper*.exe",
    "game_scarlett*.exe",
    # VISE v1.0.1 extended community GTA VI runners (collision-safe names only)
    "ctavi.exe",
    "dagorhir*.exe",
    "darlinglucia.exe",
    "darp.exe",
    "dilih*.exe",
    "flint-vi*.exe",
    "ghostx-engine.exe",
    "gimmzy*.exe",
    "gimzzy*.exe",
    "goldenhour*.exe",
    "jaxe*.exe",
    "jbox.exe",
    "jhx.exe",
    "justcity.exe",
    "kittygasm*.exe",
    "kovak.exe",
    "kxr.exe",
    "legend-fac.exe",
    "leila.exe",
    "leonida.exe",
    "leonida larp city.exe",
    "oceandrive*.exe",
    "off-record.exe",
    "palmline.exe",
    "ryuki.exe",
    "shadder-v10-engine.exe",
    "sixmoon.exe",
    "sludgemu.exe",
    "sousa*.exe",
    "unvitect.exe",
    "vcrr*.exe",
    "vibox*.exe",
    "vice-tay.exe",
    "viking-engine.exe",
    "vilocity*.exe",
    "mandy*.exe",
    "x2win*.exe",
    "whiskey.exe",
    "xcl.exe",
    "yotikz*.exe",
)

NOT_RUNNER_PATTERNS: tuple[str, ...] = (
    "*launcher*",
    "*setup*",
    "*install*",
    "*crash*",
    "*updat*",
    "*watch*",
    "*cli*",
    "*unins*",
    "*helper*",
    "*service*",
    "*daemon*",
    "*trainer*",
    "pengvin-kernel*",
    "shadermaker*",
    "packtool*",
    "sixm-server*",
    "larpgpufixer*",
    "larp-pack*",
    "larp-convert*",
    "larp-baker*",
    "larp-shader-baker*",
    "make-pack*",
    "ctpack*",
    "darner-native*",
    "polka-native*",
    "polka-core*",
    "polka.exe",
    "vodka-native*",
    "hustleramd*",
    "anachronic.exe",
    "larpsandwich.exe",
    "nerr.exe",
    "fidelity-enhance*",
    "buildengine*",
    "quicksilver*",
    "play-series-*",
    "play-ps5-*",
    "tequila-native*",
    "coroq.exe",
    "coroq-desktop*",
    "coroq-nvprofile*",
    "coroqsetup*",
    "kelvaroq.exe",
)

# Exact non-game launcher/helper binaries that must never trigger RPC even if present in an older config.json
_NON_GAME_LAUNCHER_EXES: frozenset[str] = frozenset({
    "coroq.exe",
    "coroq-desktop.exe",
    "coroq-cli.exe",
    "coroq-nvprofile.exe",
    "coroq-watch.exe",
    "coroqsetup.exe",
    "kelvaroq.exe",
    "kelvaroq-launcher.exe",
    "anachronic.exe",
    "larpsandwich.exe",
    "nerr.exe",
    "hustleramd.exe",
    "polka.exe",
    "polka-core.exe",
    "polka-native.exe",
    "vodka-continued-launcher.exe",
    "vodka-launcher.exe",
    "vodka-native.exe",
    "tequila-launcher.exe",
    "tequila-native.exe",
    "darner-native.exe",
    "fidelity-enhance.exe",
    "beer-launcher.exe",
})


_KYTY_PROCESS_NAMES: frozenset[str] = frozenset({
    "kyty_emulator",
    "kyty_emulator.exe",
})

_KYTY_GTA6_TITLE_HINTS: tuple[str, ...] = (
    "grand theft auto vi",
    "grand theft auto 6",
    "gta vi",
    "gta 6",
    "gta6",
    "gtavi",
    "gta_vi",
    "gta-vi",
    "gta_6",
    "gta-6",
)


def _is_kyty_gta6_text(text: str, ps5_title_ids: Optional[list[str]] = None) -> bool:
    """Return True if a KytyPS5 argument or window title explicitly refers to GTA VI (not another PS5 title)."""
    if not text:
        return False
    low = text.lower()
    tids = [str(t).strip().lower() for t in (ps5_title_ids or DEFAULT_CONFIG["ps5"]["title_ids"]) if str(t).strip()]
    if any(tid in low for tid in tids):
        return True
    return any(hint in low for hint in _KYTY_GTA6_TITLE_HINTS)


def _is_kyty_gta6_cmdline(parts: list[str], ps5_title_ids: Optional[list[str]] = None) -> bool:
    """Return True only when a KytyPS5 process was launched with a GTA VI title ID or game path."""
    return any(_is_kyty_gta6_text(arg, ps5_title_ids) for arg in parts[1:])


def _matches_game_process(proc_name: str, target_set: set[str]) -> bool:
    """Match exact configured process names plus known runner-family wildcards, excluding launchers/helpers."""
    if not proc_name:
        return False
    if proc_name in _NON_GAME_LAUNCHER_EXES or proc_name in _KYTY_PROCESS_NAMES:
        return False
    if proc_name in target_set:
        return True
    if any(fnmatch.fnmatch(proc_name, bad) for bad in NOT_RUNNER_PATTERNS):
        return False
    return any(fnmatch.fnmatch(proc_name, pat) for pat in RUNNER_WILDCARD_PATTERNS)


def infer_runner_id(
    matched_procs: set[str],
    runner_dirs: Optional[list[Path]] = None,
    vise_path: Optional[Path] = None,
) -> Optional[str]:
    """Identify the active GTA VI runner from matched executable names or runner folder paths."""
    paths_to_check: list[Path] = list(runner_dirs or [])
    if vise_path is not None:
        paths_to_check.append(vise_path)
    # Check specific fork paths & native marker DLLs first (e.g. Anachronic / LarpSandwich / Polka / Warp / LMB Moonshot running as larp.exe or darner.exe)
    for p in paths_to_check:
        low = str(p).replace("\\", "/").lower()
        if "larp-more-better" in low or "larp_more_better" in low or "larpmorebetter" in low:
            return "larp_more_better"
        try:
            for marker in ("lmb.toml", "moonshot-setup.json", "lmb_native.dll"):
                if (p / marker).is_file() or (p.parent / marker).is_file():
                    return "larp_more_better"
            if (p / "polka_native.dll").is_file() or (p.parent / "polka_native.dll").is_file():
                return "polka"
            if (p / "warp_game.dll").is_file() or (p.parent / "warp_game.dll").is_file():
                return "warp"
            if (p / "tequila_native.dll").is_file() or (p.parent / "tequila_native.dll").is_file():
                return "tequila"
        except OSError:
            pass
        if "kelvaroq" in low:
            return "kelvaroq"
        if "coroq" in low:
            return "coroq"
        if "clancy" in low:
            return "clancy"
        if "polka" in low:
            return "polka"
        if "suspect" in low:
            return "suspect"
        if "warp-hustler" in low or "/warp/" in low or low.endswith("/warp"):
            return "warp"
        if "hustler-amd" in low or "hustler_amd" in low or "hustleramd" in low:
            return "hustler_amd"
        if "anachronic" in low:
            return "anachronic"
        if "larpsandwich" in low:
            return "larpsandwich"
        if "darner" in low:
            return "darner"
        if "cointosser" in low:
            return "cointosser"
        if "fidelity" in low:
            return "fidelity"
        if "jaxe" in low:
            return "jaxe"
        if "pengvin" in low:
            return "pengvin"
        if "vodka-continued" in low or "vodka_continued" in low or "vodkacontinued" in low:
            return "vodka_continued"
        if "vodka-rdna" in low or "vodka_rdna" in low:
            return "vodka_rdna"
        if "tequila" in low:
            return "tequila"
        if "larp-nerr" in low or "/nerr/" in low or "/nerr-" in low or low.endswith("/nerr"):
            return "nerr"
        if "/beer/" in low or "/beer-" in low or low.endswith("/beer"):
            return "beer"
        if "larc-linux" in low or "larc_linux" in low:
            return "larc_linux"
        if "vcrr" in low:
            return "vcrr"
        if "kestrel" in low:
            return "kestrel_next"
        if "yotikz" in low:
            return "yotikz"
        if "/mandy" in low or "mandy-" in low or "mandy_" in low:
            return "mandy"
        if "vilocity" in low:
            return "vilocity"
        if "x2win" in low:
            return "x2win"
        if "kytyps5" in low or "kyty_emulator" in low:
            return "kyty_ps5"
        if "victorybogdy" in low or "victory-bogdy" in low or "victory_bogdy" in low:
            return "victory_bogdy"
    for proc_name, rid in RUNNER_BY_PROCESS.items():
        if proc_name in matched_procs:
            return rid
    for proc_name in matched_procs:
        if proc_name.startswith("kelvaroq-engine"):
            return "kelvaroq"
        if proc_name.startswith("coroq-engine"):
            return "coroq"
        if proc_name.startswith("clancy"):
            return "clancy"
        if proc_name.startswith("warp-game"):
            return "warp"
        if proc_name.startswith("suspect-native"):
            return "suspect"
        if proc_name.startswith("darner"):
            return "darner"
        if proc_name.startswith("cointosser"):
            return "cointosser"
        if proc_name.startswith("fidelity"):
            return "fidelity"
        if proc_name.startswith("hustler-amd"):
            return "hustler_amd"
        if proc_name.startswith("jaxe"):
            return "jaxe"
        if proc_name.startswith("pengvin"):
            return "pengvin"
        if proc_name.startswith("tequila"):
            return "tequila"
        if proc_name.startswith("beer"):
            return "beer"
        if proc_name.startswith("larc-linux"):
            return "larc_linux"
        if proc_name.startswith("vcrr"):
            return "vcrr"
        if proc_name.startswith("kestrel"):
            return "kestrel_next"
        if proc_name.startswith("yotikz"):
            return "yotikz"
        if proc_name.startswith("mandy"):
            return "mandy"
        if proc_name.startswith("vilocity"):
            return "vilocity"
        if proc_name.startswith("x2win"):
            return "x2win"
        if proc_name.startswith("kyty"):
            return "kyty_ps5"
        if proc_name.startswith(("lmb", "larpmorebetter")):
            return "larp_more_better"
        if proc_name.startswith("cnf-larp"):
            return "cnf_larp"
        if proc_name.startswith("larp-") or proc_name.startswith("larp_"):
            return "larp_more_better" if "znver" in proc_name else "larp"
        if proc_name.startswith("vodka-") or proc_name.startswith("vodka_"):
            if "continued" in proc_name:
                return "vodka_continued"
            return "vodka_rdna" if "rdna" in proc_name else "vodka"
        if proc_name.startswith(("victory", "revictory", "nvictory", "revive-runtime")):
            return "revive"
        if proc_name.startswith("xmem"):
            return "xmem"
        if proc_name.startswith("vesper"):
            return "vesper"
    for p in paths_to_check:
        low = str(p).replace("\\", "/").lower()
        if "cnf-larp" in low or "cnf_larp" in low:
            return "cnf_larp"
        if "vodka" in low:
            return "vodka"
        if "revive" in low or "victory" in low:
            return "revive"
        if "vesper" in low:
            return "vesper"
        if "/larp/" in low or low.endswith("/larp"):
            return "larp"
        if "americaslauncher" in low or "americas-launcher" in low or "americas_launcher" in low:
            return "americas_launcher"
    return None


def _win_pid_has_gta6_window(pid: int, ps5_title_ids: Optional[list[str]] = None) -> bool:
    """Check whether a Windows process owns a window titled with GTA VI or a configured PS5 Title ID."""
    if sys.platform != "win32" or pid <= 0:
        return False
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.windll.user32
    found_match = [False]
    WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def _cb(hwnd: int, _lparam: int) -> bool:
        wpid = wintypes.DWORD(0)
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(wpid))
        if wpid.value == pid:
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0:
                buf = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buf, length + 1)
                if _is_kyty_gta6_text(buf.value, ps5_title_ids):
                    found_match[0] = True
                    return False
        return True

    try:
        user32.EnumWindows(WNDENUMPROC(_cb), 0)
    except Exception:
        return False
    return found_match[0]


_AUX_PROCESS_NAMES: frozenset[str] = frozenset({
    "sixm-server.exe",
    "sixm-server",
    "vodka-coop.exe",
})
_AUX_PROCS_LOCK = threading.Lock()
_LAST_AUX_PROCS: set[str] = set()


def _is_aux_process(proc_name: str) -> bool:
    return bool(proc_name and (proc_name in _AUX_PROCESS_NAMES or proc_name.startswith("sixm-server")))


def get_last_aux_processes() -> set[str]:
    with _AUX_PROCS_LOCK:
        return set(_LAST_AUX_PROCS)


def _set_last_aux_processes(aux: set[str]) -> None:
    with _AUX_PROCS_LOCK:
        _LAST_AUX_PROCS.clear()
        _LAST_AUX_PROCS.update(aux)


def _win_find_running_game(
    target_set: set[str],
    ps5_title_ids: Optional[list[str]] = None,
) -> tuple[bool, Optional[int], list[Path], set[str], set[str]]:
    """
    Zero-subprocess Windows process scan using Kernel32 Toolhelp32Snapshot +
    QueryFullProcessImageNameW with exact basename matching. Avoids spawning tasklist
    every 2.5s and also discovers the runner folder for VISE/save auto-detection.
    """
    import ctypes
    from ctypes import wintypes

    TH32CS_SNAPPROCESS = 0x00000002
    PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
    INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value

    class PROCESSENTRY32W(ctypes.Structure):
        _fields_ = [
            ("dwSize", wintypes.DWORD),
            ("cntUsage", wintypes.DWORD),
            ("th32ProcessID", wintypes.DWORD),
            ("th32DefaultHeapID", ctypes.c_void_p),
            ("th32ModuleID", wintypes.DWORD),
            ("cntThreads", wintypes.DWORD),
            ("th32ParentProcessID", wintypes.DWORD),
            ("pcPriClassBase", wintypes.LONG),
            ("dwFlags", wintypes.DWORD),
            ("szExeFile", wintypes.WCHAR * 260),
        ]

    kernel32 = ctypes.windll.kernel32
    kernel32.CreateToolhelp32Snapshot.restype = wintypes.HANDLE
    kernel32.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
    kernel32.Process32FirstW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
    kernel32.Process32NextW.argtypes = [wintypes.HANDLE, ctypes.POINTER(PROCESSENTRY32W)]
    kernel32.OpenProcess.restype = wintypes.HANDLE
    kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.QueryFullProcessImageNameW.argtypes = [
        wintypes.HANDLE,
        wintypes.DWORD,
        wintypes.LPWSTR,
        ctypes.POINTER(wintypes.DWORD),
    ]

    snap = kernel32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if not snap or snap == INVALID_HANDLE_VALUE:
        raise OSError("CreateToolhelp32Snapshot failed")

    found = False
    runner_dirs: list[Path] = []
    seen_dirs: set[str] = set()
    matched_procs: set[str] = set()
    aux_procs: set[str] = set()
    try:
        pe = PROCESSENTRY32W()
        pe.dwSize = ctypes.sizeof(PROCESSENTRY32W)
        ok = kernel32.Process32FirstW(snap, ctypes.byref(pe))
        while ok:
            exe_name = pe.szExeFile.lower()
            if _is_aux_process(exe_name):
                aux_procs.add(exe_name)
            is_match = _matches_game_process(exe_name, target_set)
            if not is_match and exe_name in _KYTY_PROCESS_NAMES:
                is_match = _win_pid_has_gta6_window(int(pe.th32ProcessID), ps5_title_ids)
            if is_match:
                found = True
                matched_procs.add(exe_name)
                hproc = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pe.th32ProcessID)
                if hproc:
                    try:
                        buf = ctypes.create_unicode_buffer(1024)
                        size = wintypes.DWORD(len(buf))
                        if kernel32.QueryFullProcessImageNameW(hproc, 0, buf, ctypes.byref(size)):
                            pdir = Path(buf.value).parent
                            key = str(pdir).lower()
                            if key not in seen_dirs:
                                seen_dirs.add(key)
                                runner_dirs.append(pdir)
                    finally:
                        kernel32.CloseHandle(hproc)
            ok = kernel32.Process32NextW(snap, ctypes.byref(pe))
    finally:
        kernel32.CloseHandle(snap)
    return found, None, runner_dirs, matched_procs, aux_procs


def find_running_game(
    process_names: list[str],
    ps5_title_ids: Optional[list[str]] = None,
) -> tuple[Optional[bool], Optional[int], list[Path], Optional[str]]:
    """
    Returns (is_running_or_None_on_error, process_start_epoch_or_None, detected_runner_dirs, detected_runner_id).
    Uses exact executable basename matching so e.g. 'larp.exe' does not match 'cnf-larp.exe'.
    """
    target_set = {_extract_basename(n) for n in process_names if n and n.strip()}
    target_set.discard("")
    if not target_set:
        _set_last_aux_processes(set())
        return False, None, [], None

    if sys.platform.startswith("linux"):
        proc = Path("/proc")
        boot_time = _linux_boot_time()
        earliest_start: Optional[int] = None
        found = False
        runner_dirs: list[Path] = []
        seen_dirs: set[str] = set()
        matched_procs: set[str] = set()
        aux_procs: set[str] = set()
        try:
            entries = list(proc.iterdir())
        except OSError:
            return None, None, [], None
        for entry in entries:
            if not entry.name.isdigit():
                continue
            try:
                raw_parts = (entry / "cmdline").read_bytes().split(b"\x00")
                parts = [p.decode("utf-8", "ignore") for p in raw_parts if p]
                if not parts:
                    continue
                if any("gta6_rpc.py" in p.lower() for p in parts):
                    continue
                matched = False
                is_pengvin_title = any(p == "title" for p in parts[1:])
                is_kyty_gta6 = _is_kyty_gta6_cmdline(parts, ps5_title_ids)
                for arg in parts:
                    base = _extract_basename(arg)
                    if _is_aux_process(base):
                        aux_procs.add(base)
                    if base == "pengvin" and not is_pengvin_title:
                        continue
                    arg_matched = _matches_game_process(base, target_set)
                    if not arg_matched and base in _KYTY_PROCESS_NAMES and is_kyty_gta6:
                        arg_matched = True
                    if arg_matched:
                        matched = True
                        matched_procs.add(base)
                        norm_arg = arg.strip().strip('"').strip("'")
                        if len(norm_arg) >= 3 and norm_arg[0] in ("z", "Z") and norm_arg[1] == ":" and norm_arg[2] in ("\\", "/"):
                            norm_arg = "/" + norm_arg[2:].replace("\\", "/").lstrip("/")
                        if "/" in norm_arg:
                            cand = Path(norm_arg).parent
                            if cand.is_dir():
                                k = str(cand)
                                if k not in seen_dirs:
                                    seen_dirs.add(k)
                                    runner_dirs.append(cand)
                if not matched:
                    comm = (entry / "comm").read_text(encoding="utf-8", errors="ignore").strip().lower()
                    if _is_aux_process(comm):
                        aux_procs.add(comm)
                    if comm == "pengvin" and not is_pengvin_title:
                        comm = ""
                    comm_matched = _matches_game_process(comm, target_set)
                    if not comm_matched and comm in _KYTY_PROCESS_NAMES and is_kyty_gta6:
                        comm_matched = True
                    if comm_matched:
                        matched = True
                        matched_procs.add(comm)
                if matched:
                    found = True
                    try:
                        cwd_path = Path(os.readlink(entry / "cwd"))
                        if cwd_path.is_dir() and str(cwd_path) not in ("/", "/tmp"):
                            k = str(cwd_path)
                            if k not in seen_dirs:
                                seen_dirs.add(k)
                                runner_dirs.append(cwd_path)
                    except OSError:
                        pass
                    st = _linux_proc_start_epoch(entry, boot_time)
                    if st is not None and (earliest_start is None or st < earliest_start):
                        earliest_start = st
            except OSError:
                continue
        _set_last_aux_processes(aux_procs)
        return found, earliest_start, runner_dirs, infer_runner_id(matched_procs, runner_dirs)

    if sys.platform == "win32":
        try:
            found, start_ep, rdirs, mprocs, aprocs = _win_find_running_game(target_set, ps5_title_ids=ps5_title_ids)
            _set_last_aux_processes(aprocs)
            return found, start_ep, rdirs, infer_runner_id(mprocs, rdirs)
        except Exception:
            try:
                import csv
                creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
                out = subprocess.check_output(
                    ["tasklist", "/FO", "CSV", "/NH"],
                    stderr=subprocess.DEVNULL,
                    text=True,
                    timeout=5,
                    creationflags=creationflags,
                )
                mprocs_fb: set[str] = set()
                aprocs_fb: set[str] = set()
                for row in csv.reader(out.splitlines()):
                    if row:
                        name_l = row[0].strip().lower()
                        if _is_aux_process(name_l):
                            aprocs_fb.add(name_l)
                        if _matches_game_process(name_l, target_set):
                            mprocs_fb.add(name_l)
                _set_last_aux_processes(aprocs_fb)
                if mprocs_fb:
                    return True, None, [], infer_runner_id(mprocs_fb)
                return False, None, [], None
            except Exception:
                # Transient scan failure: return None so caller does not drop presence/reset timer
                return None, None, [], None

    _set_last_aux_processes(set())
    return False, None, [], None


# ---------------------------------------------------------------------------
# Read-only game state readers (VISE JSON, ASAV saves, play.log)
# ---------------------------------------------------------------------------


_VISE_STATE_CACHE: dict[str, tuple[int, int, Optional[dict[str, Any]], dict[str, Any]]] = {}


def read_vise_state(path: Optional[Path], min_mtime: Optional[float] = None) -> tuple[Optional[dict[str, Any]], dict[str, Any]]:
    """Returns (live_dict_or_None, cfg_overrides_dict). Caches parsed JSON by (mtime_ns, size) to avoid redundant reads."""
    if not path:
        return None, {}
    try:
        st = path.stat()
    except OSError:
        return None, {}
    mtime = st.st_mtime
    mtime_ns = st.st_mtime_ns
    fsize = st.st_size
    cache_key = str(path)
    cached = _VISE_STATE_CACHE.get(cache_key)
    live: Optional[dict[str, Any]]
    overrides: dict[str, Any]
    if cached is not None and cached[0] == mtime_ns and cached[1] == fsize:
        live = dict(cached[2]) if cached[2] is not None else None
        overrides = dict(cached[3])
    else:
        raw: Any = None
        for attempt in range(2):
            try:
                raw = json.loads(path.read_text(encoding="utf-8-sig"))
                if isinstance(raw, dict):
                    break
                return None, {}
            except (OSError, json.JSONDecodeError, ValueError):
                if attempt == 0:
                    time.sleep(0.05)
                    continue
                return None, {}
        if not isinstance(raw, dict):
            return None, {}

        # VISE storage stores values either directly at top-level or under "values"/"entries"
        store = raw
        for wrapper in ("values", "entries", "data"):
            if isinstance(raw.get(wrapper), dict) and "live" in raw[wrapper]:
                store = raw[wrapper]
                break

        raw_live = store.get("live")
        live = dict(raw_live) if isinstance(raw_live, dict) else None

        cfg_map = {
            "cfg_enabled": "enabled",
            "cfg_show_mission": "show_mission",
            "cfg_show_chapter": "show_chapter",
            "cfg_show_progress": "show_progress",
            "cfg_show_location": "show_location",
            "cfg_show_precise_location": "show_precise_location",
            "cfg_show_character": "show_character",
            "cfg_show_character_icon": "show_character_icon",
            "cfg_solo_character_icon": "solo_character_icon",
            "cfg_use_official_app_id": "use_official_app_id",
            "cfg_show_runner_logo": "show_runner_logo",
            "cfg_show_activity": "show_activity",
            "cfg_show_vehicle": "show_vehicle",
            "cfg_show_menu_state": "show_menu_state",
            "cfg_show_button_1": "show_button_1",
            "cfg_show_button_2": "show_button_2",
            "cfg_button_2_use_runner": "button_2_use_runner",
            "cfg_show_wanted": "show_wanted",
            "cfg_show_radio": "show_radio",
            "cfg_radio_listening_mode": "radio_listening_mode",
            "cfg_radio_station_icon": "radio_station_icon",
            "cfg_show_song_cover_art": "show_song_cover_art",
            "cfg_show_song_button": "show_song_button",
            "cfg_show_clock": "show_clock",
            "cfg_use_12h_clock": "use_12h_clock",
            "cfg_show_weather": "show_weather",
            "cfg_show_money": "show_money",
            "cfg_show_speed": "show_speed",
            "cfg_show_fps": "show_fps",
            "cfg_show_elapsed": "show_elapsed",
            "cfg_use_mph": "use_mph",
            "cfg_check_updates": "check_updates",
            "cfg_show_phone_app": "show_phone_app",
            "cfg_phone_icon_match": "phone_icon_match",
        }
        overrides = {}
        # Read legacy top-level cfg_* keys first, then let consolidated single-table "cfg" (v1.3.0+) take precedence.
        for k_src, k_dst in cfg_map.items():
            val = store.get(k_src)
            if isinstance(val, bool):
                overrides[k_dst] = val
        icon_opt = store.get("cfg_icon_option")
        if isinstance(icon_opt, (int, float)) and 1 <= int(icon_opt) <= 6:
            overrides["icon_option"] = int(icon_opt)
        char_style = store.get("cfg_character_icon_style")
        if isinstance(char_style, (int, float)) and 1 <= int(char_style) <= 6:
            overrides["character_icon_style"] = int(char_style)
        song_svc = store.get("cfg_song_button_service")
        if song_svc is not None:
            overrides["song_button_service"] = normalize_song_service(song_svc)
        rc_names = store.get("cfg_real_car_names")
        if isinstance(rc_names, (int, float)) and 1 <= int(rc_names) <= 3:
            overrides["real_car_names"] = int(rc_names)

        cfg_tbl = store.get("cfg")
        if isinstance(cfg_tbl, dict):
            for k_dst in cfg_map.values():
                val = cfg_tbl.get(k_dst)
                if isinstance(val, bool):
                    overrides[k_dst] = val
            tbl_icon = cfg_tbl.get("icon_option")
            if isinstance(tbl_icon, (int, float)) and 1 <= int(tbl_icon) <= 6:
                overrides["icon_option"] = int(tbl_icon)
            tbl_cstyle = cfg_tbl.get("character_icon_style")
            if isinstance(tbl_cstyle, (int, float)) and 1 <= int(tbl_cstyle) <= 6:
                overrides["character_icon_style"] = int(tbl_cstyle)
            tbl_svc = cfg_tbl.get("song_button_service")
            if tbl_svc is not None:
                overrides["song_button_service"] = normalize_song_service(tbl_svc)
            tbl_rc = cfg_tbl.get("real_car_names")
            if isinstance(tbl_rc, (int, float)) and 1 <= int(tbl_rc) <= 3:
                overrides["real_car_names"] = int(tbl_rc)
            tbl_wpr = cfg_tbl.get("web_prefs_rev")
            if isinstance(tbl_wpr, (int, float)) and int(tbl_wpr) >= 0:
                overrides["web_prefs_rev"] = int(tbl_wpr)

        if len(_VISE_STATE_CACHE) >= 16:
            _VISE_STATE_CACHE.clear()
        _VISE_STATE_CACHE[cache_key] = (
            mtime_ns,
            fsize,
            dict(live) if live is not None else None,
            dict(overrides),
        )

    # Treat VISE live state as stale only if explicitly unloaded/inactive or predating this game launch.
    # On VISE 0.6.2+, script ticks pause while the game's Pause Menu is open (no game script ticks), so
    # discord_rpc.json stops refreshing past its heartbeat. Scale the pause threshold from live.heartbeat_s
    # so increasing the heartbeat interval never falsely triggers "In Menu".
    if live is not None:
        age = time.time() - mtime
        hb_s = live.get("heartbeat_s")
        pause_age = max(9.0, float(hb_s) + 3.5) if isinstance(hb_s, (int, float)) and hb_s > 0 else 9.0
        if live.get("active") is False or (min_mtime is not None and mtime < min_mtime):
            live = None
        elif (
            age > pause_age
            and live.get("online")
            and not live.get("loading")
            and not live.get("initial_loading")
            and not live.get("demo")
        ):
            live["paused"] = True

    return live, overrides


def _check_vise_active_fallback(vise_path: Optional[Path], max_age_s: float = 30.0) -> bool:
    """Fallback game-running detector for unrecognized/future runner exe names using fresh VISE telemetry."""
    if not vise_path or not vise_path.is_file():
        return False
    try:
        age = time.time() - vise_path.stat().st_mtime
        if age > max_age_s:
            return False
    except OSError:
        return False
    live, _ = read_vise_state(vise_path)
    return bool(live is not None and live.get("active") is not False)


# ---------------------------------------------------------------------------
# PS5 Beta LAN Bridge (etaHEN port 8000 + Leonida SDK Storage over FTP)
# ---------------------------------------------------------------------------

PS5_MARKER_STR = '{"__gta6rpc__":'
PS5_MARKER_BYTES = PS5_MARKER_STR.encode("ascii")
PS5_MOD_ID = "io.github.michaelpopi1.gta6-rpc"
_PS5_SKIP_EXTS = (
    ".lua", ".luau", ".grant", ".elf", ".prx", ".sprx", ".so",
    ".png", ".jpg", ".jpeg", ".webp", ".gif", ".ttf", ".otf",
    ".mp3", ".wav", ".ogg", ".zip", ".tar", ".gz", ".bak",
)


def _extract_ps5_rpc_json(raw_bytes: bytes) -> Optional[dict[str, Any]]:
    """
    Extract the newest GTA VI PS5 Beta telemetry JSON object from raw bytes.
    Works transparently whether Leonida Menu / Lua4u stores plain UTF-8 JSON or wraps
    it inside Leonida SDK's storage.lua length-prefixed byte envelope (<len>:{...}).
    """
    if not raw_bytes or PS5_MARKER_BYTES not in raw_bytes:
        return None
    text = raw_bytes.decode("utf-8", errors="ignore")
    decoder = json.JSONDecoder()
    idx = text.rfind(PS5_MARKER_STR)
    while idx != -1:
        try:
            obj, _ = decoder.raw_decode(text, idx)
            if isinstance(obj, dict) and obj.get("__gta6rpc__") == 1:
                return obj
        except (ValueError, json.JSONDecodeError):
            pass
        idx = text.rfind(PS5_MARKER_STR, 0, idx)
    return None


def ps5_telemetry_to_live(raw: dict[str, Any], paused: bool = False) -> dict[str, Any]:
    """Convert PS5 Leonida SDK telemetry JSON into gta6_rpc's standard live snapshot dict."""
    online = bool(raw.get("online", True))
    try:
        x = float(raw.get("x", 0.0) or 0.0)
        y = float(raw.get("y", 0.0) or 0.0)
        z = float(raw.get("z", 0.0) or 0.0)
    except (TypeError, ValueError):
        x, y, z = 0.0, 0.0, 0.0
    in_veh = bool(raw.get("in_veh", False))
    try:
        seat = int(raw.get("seat", -1) if raw.get("seat") is not None else (-1 if not in_veh else 0))
    except (TypeError, ValueError):
        seat = 0 if in_veh else -1
    is_drv = bool(raw.get("drv", seat == 0)) if in_veh else False
    try:
        spd_mps = max(0.0, float(raw.get("spd", 0.0) or 0.0))
    except (TypeError, ValueError):
        spd_mps = 0.0
    try:
        stars = max(0, min(6, int(raw.get("stars", 0) or 0)))
    except (TypeError, ValueError):
        stars = 0
    alive = raw.get("alive")
    wasted = alive is False
    try:
        hr = int(raw.get("hr", 0) or 0) % 24
        mn = int(raw.get("min", 0) or 0) % 60
    except (TypeError, ValueError):
        hr, mn = 0, 0

    if in_veh:
        act = "Driving" if is_drv else "Riding as Passenger"
    else:
        act = "On Foot"

    return {
        "online": online,
        "x": x,
        "y": y,
        "z": z,
        "in_vehicle": in_veh,
        "activity": act,
        "speed_mph": int(round(spd_mps * 2.23694)),
        "speed_kph": int(round(spd_mps * 3.6)),
        "wanted_level": stars,
        "wasted": wasted,
        "clock_h": hr,
        "clock_m": mn,
        "paused": bool(paused and online),
        "ps5_beta": True,
        "ps5_plugin_ver": str(raw.get("v") or "0.1.0"),
        "ps5_seq": int(raw.get("seq", 0) or 0),
    }


def _ftp_list_entries(ftp: ftplib.FTP, directory: str) -> list[tuple[str, bool, int]]:
    """Return list of (name, is_dir, size_bytes) in a remote FTP directory safely."""
    entries: list[tuple[str, bool, int]] = []
    # Prefer MLSD if supported by the PS5 FTP server; fall back to LIST / NLST
    try:
        for name, facts in ftp.mlsd(directory):
            if name in (".", ".."):
                continue
            ftype = str(facts.get("type", "")).lower()
            is_dir = ftype in ("dir", "cdir", "pdir")
            try:
                sz = int(facts.get("size", 0) or 0)
            except (TypeError, ValueError):
                sz = 0
            entries.append((name, is_dir, sz))
        return entries
    except Exception:
        pass

    lines: list[str] = []
    try:
        ftp.retrlines(f"LIST {directory}", lines.append)
    except Exception:
        return entries

    for line in lines:
        parts = line.split(None, 8)
        if len(parts) < 9:
            continue
        perms = parts[0]
        name = parts[8].strip()
        if not name or name in (".", ".."):
            continue
        is_dir = perms.startswith("d")
        try:
            sz = int(parts[4])
        except ValueError:
            sz = 0
        entries.append((name, is_dir, sz))
    return entries


def _ftp_read_bytes(ftp: ftplib.FTP, remote_path: str, max_bytes: int = 131072) -> Optional[bytes]:
    """Read up to max_bytes from a remote FTP file without leaving stale socket data."""
    buf = io.BytesIO()
    exceeded = False

    def _cb(chunk: bytes) -> None:
        nonlocal exceeded
        if buf.tell() + len(chunk) > max_bytes:
            exceeded = True
            return
        buf.write(chunk)

    try:
        ftp.retrbinary(f"RETR {remote_path}", _cb)
    except Exception:
        return None
    if exceeded:
        return None
    return buf.getvalue()


def _ftp_discover_leonida_state_file(ftp: ftplib.FTP) -> tuple[Optional[str], Optional[dict[str, Any]]]:
    """
    Bounded BFS under /data/leonida to auto-discover where Lua4u v13 persists L.Storage.set("state", ...).
    Skips scripts (.lua/.luau/.grant), binaries, media, and files > 128 KiB.
    """
    roots = ["/data/leonida", "/data/leonida/storage", "/data/leonida/settings", "/data/leonida/plugins/lua4u"]
    visited_dirs: set[str] = set()
    queue: list[tuple[int, str, int]] = []  # (priority, dir_path, depth)

    def _dir_priority(path: str) -> int:
        low = path.lower()
        if PS5_MOD_ID in low or "gta6-rpc" in low:
            return 0
        if any(tok in low for tok in ("storage", "settings", "store", "state", "data")):
            return 1
        if "lua4u" in low:
            return 2
        return 3

    for r in roots:
        queue.append((_dir_priority(r), r, 0))

    files_checked = 0
    MAX_FILES = 60
    MAX_DEPTH = 3

    while queue and files_checked < MAX_FILES:
        queue.sort(key=lambda item: (item[0], item[2], item[1]))
        _, cur_dir, depth = queue.pop(0)
        norm_dir = cur_dir.rstrip("/") or "/"
        if norm_dir in visited_dirs:
            continue
        visited_dirs.add(norm_dir)

        entries = _ftp_list_entries(ftp, norm_dir)
        # Check candidate files in this directory first, prioritizing filenames matching our mod ID
        file_cands: list[tuple[int, str]] = []
        for name, is_dir, sz in entries:
            full = f"{norm_dir}/{name}"
            if is_dir:
                if depth < MAX_DEPTH and full not in visited_dirs:
                    queue.append((_dir_priority(full), full, depth + 1))
                continue
            low_name = name.lower()
            if low_name.endswith(_PS5_SKIP_EXTS):
                continue
            if sz > 131072:
                continue
            prio = 0 if (PS5_MOD_ID in low_name or "gta6-rpc" in low_name or "state" in low_name) else 1
            file_cands.append((prio, full))

        file_cands.sort()
        for _, fpath in file_cands:
            if files_checked >= MAX_FILES:
                break
            files_checked += 1
            raw = _ftp_read_bytes(ftp, fpath, max_bytes=131072)
            if not raw:
                continue
            parsed = _extract_ps5_rpc_json(raw)
            if parsed is not None:
                return fpath, parsed

    return None, None


class PS5Bridge:
    """
    Optional LAN bridge for jailbroken PS5 (Beta):
      1. etaHEN TCP RPC listener (port 8000): detects active Title ID (e.g. PPSA38500).
      2. etaHEN FTP telemetry reader (port 1337 / 2121): reads Leonida SDK Storage JSON written
         by ps5/GTA6RichPresence.lua (zones, driving, speed, wanted stars, wasted, clock).
    Runs in background daemon threads only when ps5.enabled is True and ps5.ip is configured.
    """

    def __init__(self, ps5_cfg: dict[str, Any], verbose: bool = False) -> None:
        self.ip = str(ps5_cfg.get("ip") or "").strip()
        self.etahen_port = int(ps5_cfg.get("etahen_port", 8000) or 8000)
        self.ftp_enabled = bool(ps5_cfg.get("ftp_enabled", True))
        self.ftp_port = int(ps5_cfg.get("ftp_port", 1337) or 1337)
        self.ftp_path_cfg = str(ps5_cfg.get("ftp_path") or "auto").strip()
        raw_tids = ps5_cfg.get("title_ids") or ["PPSA38500", "PPSA01547"]
        self.title_ids = {str(t).strip().upper() for t in raw_tids if str(t).strip()}
        self.verbose = verbose

        self._lock = threading.Lock()
        self._stop_evt = threading.Event()
        self._threads: list[threading.Thread] = []

        # Shared state protected by self._lock
        self.etahen_connected = False
        self.etahen_title_id = ""
        self.etahen_last_seen = 0.0
        self.ftp_connected_port: Optional[int] = None
        self.discovered_ftp_path: Optional[str] = None if self.ftp_path_cfg.lower() == "auto" else self.ftp_path_cfg
        self.latest_raw: Optional[dict[str, Any]] = None
        self.latest_seq: int = -1
        self.latest_change_mono: float = 0.0
        self.latest_fetch_mono: float = 0.0
        self.last_error: str = ""

    def config_signature(self) -> tuple[Any, ...]:
        return (self.ip, self.etahen_port, self.ftp_enabled, self.ftp_port, self.ftp_path_cfg, tuple(sorted(self.title_ids)))

    def start(self) -> None:
        if not self.ip or self._threads:
            return
        t_eta = threading.Thread(target=self._etahen_loop, name="ps5-etahen", daemon=True)
        t_eta.start()
        self._threads.append(t_eta)
        if self.ftp_enabled:
            t_ftp = threading.Thread(target=self._ftp_loop, name="ps5-ftp", daemon=True)
            t_ftp.start()
            self._threads.append(t_ftp)

    def stop(self) -> None:
        self._stop_evt.set()

    def _is_gta6_title(self, tid: str) -> bool:
        up = tid.strip().upper()
        return bool(up and up in self.title_ids)

    def _etahen_loop(self) -> None:
        backoff = 3.0
        while not self._stop_evt.is_set():
            sock: Optional[socket.socket] = None
            try:
                sock = socket.create_connection((self.ip, self.etahen_port), timeout=4.0)
                try:
                    sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
                except OSError:
                    pass
                sock.settimeout(5.0)
                backoff = 3.0
                with self._lock:
                    self.etahen_connected = True
                    if self.last_error.startswith("etaHEN:"):
                        self.last_error = ""
                if self.verbose:
                    print(f"[ps5] Connected to etaHEN RPC at {self.ip}:{self.etahen_port}")
                buf = ""
                while not self._stop_evt.is_set():
                    try:
                        chunk = sock.recv(1024)
                    except socket.timeout:
                        # Quiet etaHEN builds only push on game switch; keep socket open
                        continue
                    if not chunk:
                        break
                    buf += chunk.decode("utf-8", errors="ignore")
                    lines = buf.splitlines()
                    if not buf.endswith(("\n", "\r")):
                        # etaHEN sometimes sends a single line without trailing newline
                        if lines and len(lines[-1].strip()) >= 9:
                            buf = ""
                        else:
                            buf = lines.pop() if lines else ""
                    else:
                        buf = ""
                    for ln in lines:
                        val = ln.strip()
                        if not val:
                            continue
                        low = val.lower()
                        tid = "" if ("no game running" in low or low == "none") else val
                        with self._lock:
                            prev = self.etahen_title_id
                            self.etahen_title_id = tid
                            self.etahen_last_seen = time.monotonic()
                        if self.verbose and tid != prev:
                            print(f"[ps5] etaHEN Title ID: {tid or '(Home / None)'}")
            except OSError as exc:
                with self._lock:
                    self.etahen_title_id = ""
                    self.last_error = f"etaHEN: {exc}"
            finally:
                if sock is not None:
                    try:
                        sock.close()
                    except OSError:
                        pass
                with self._lock:
                    self.etahen_connected = False
            self._stop_evt.wait(backoff)
            backoff = min(10.0, backoff * 1.5)

    def _connect_ftp(self) -> Optional[ftplib.FTP]:
        ports = [self.ftp_port]
        for fb in (1337, 2121):
            if fb not in ports:
                ports.append(fb)
        for port in ports:
            if self._stop_evt.is_set():
                return None
            ftp = ftplib.FTP()
            try:
                ftp.connect(self.ip, port, timeout=4.0)
                ftp.login()
                with self._lock:
                    self.ftp_connected_port = port
                    if self.last_error.startswith("FTP:"):
                        self.last_error = ""
                return ftp
            except Exception:
                try:
                    ftp.close()
                except Exception:
                    pass
        with self._lock:
            self.ftp_connected_port = None
        return None

    def _close_ftp(self, ftp: Optional[ftplib.FTP]) -> None:
        if ftp is None:
            return
        try:
            ftp.quit()
        except Exception:
            try:
                ftp.close()
            except Exception:
                pass

    def _ftp_loop(self) -> None:
        next_discover_mono = 0.0
        ftp: Optional[ftplib.FTP] = None
        try:
            while not self._stop_evt.is_set():
                with self._lock:
                    eta_up = self.etahen_connected
                    eta_tid = self.etahen_title_id
                    cur_path = self.discovered_ftp_path

                # If etaHEN is connected and confirms another game or Home Screen is active, rest quietly
                if eta_up and not self._is_gta6_title(eta_tid):
                    if ftp is not None:
                        self._close_ftp(ftp)
                        ftp = None
                    self._stop_evt.wait(3.0)
                    continue

                if ftp is None:
                    ftp = self._connect_ftp()
                    if ftp is None:
                        self._stop_evt.wait(5.0)
                        continue

                try:
                    now_m = time.monotonic()
                    parsed: Optional[dict[str, Any]] = None
                    if cur_path:
                        raw = _ftp_read_bytes(ftp, cur_path, max_bytes=131072)
                        parsed = _extract_ps5_rpc_json(raw) if raw else None
                        if parsed is None:
                            # Test whether the persistent connection dropped vs. the file disappeared
                            ftp.voidcmd("NOOP")
                            if self.ftp_path_cfg.lower() == "auto":
                                with self._lock:
                                    self.discovered_ftp_path = None
                    elif now_m >= next_discover_mono:
                        found_path, found_obj = _ftp_discover_leonida_state_file(ftp)
                        next_discover_mono = now_m + 15.0
                        if found_path and found_obj is not None:
                            with self._lock:
                                self.discovered_ftp_path = found_path
                            parsed = found_obj
                            if self.verbose:
                                print(f"[ps5] Discovered Leonida RPC storage via FTP: {found_path}")

                    if parsed is not None:
                        seq_val = int(parsed.get("seq", 0) or 0)
                        now_m = time.monotonic()
                        with self._lock:
                            self.latest_fetch_mono = now_m
                            if seq_val != self.latest_seq or self.latest_raw is None:
                                self.latest_seq = seq_val
                                self.latest_change_mono = now_m
                            self.latest_raw = parsed
                except Exception as exc:
                    with self._lock:
                        self.last_error = f"FTP: {exc}"
                    self._close_ftp(ftp)
                    ftp = None

                self._stop_evt.wait(3.0)
        finally:
            self._close_ftp(ftp)

    def get_state(self) -> tuple[bool, Optional[dict[str, Any]], Optional[str]]:
        """Return (ps5_game_up, live_snapshot_or_None, runner_id_or_None)."""
        now_m = time.monotonic()
        with self._lock:
            eta_up = self.etahen_connected
            eta_gta6 = eta_up and self._is_gta6_title(self.etahen_title_id)
            raw = dict(self.latest_raw) if self.latest_raw is not None else None
            change_age = (now_m - self.latest_change_mono) if self.latest_change_mono > 0 else 9999.0
            fetch_age = (now_m - self.latest_fetch_mono) if self.latest_fetch_mono > 0 else 9999.0

        # Case 1: Fresh live telemetry from our PS5 Leonida SDK plugin (over FTP)
        if raw is not None and fetch_age <= 18.0 and (eta_gta6 or change_age <= 25.0):
            # If etaHEN is connected and says another game/home is active, don't override it
            if eta_up and not eta_gta6:
                return False, None, None
            is_paused = bool(eta_gta6 and change_age > 12.0)
            return True, ps5_telemetry_to_live(raw, paused=is_paused), "ps5_leonida"

        # Case 2: etaHEN confirms GTA VI (PPSA38500) is active on PS5 (no Leonida plugin running yet)
        if eta_gta6:
            return True, {"online": True, "ps5_beta": True, "activity": "On Foot"}, "ps5_etahen"

        return False, None, None

    def status_summary(self) -> dict[str, Any]:
        with self._lock:
            return {
                "ip": self.ip,
                "etahen_port": self.etahen_port,
                "etahen_connected": self.etahen_connected,
                "etahen_title_id": self.etahen_title_id,
                "ftp_enabled": self.ftp_enabled,
                "ftp_port": self.ftp_connected_port or self.ftp_port,
                "ftp_path": self.discovered_ftp_path or self.ftp_path_cfg,
                "latest_seq": self.latest_seq,
                "latest_raw": dict(self.latest_raw) if self.latest_raw else None,
                "last_error": self.last_error,
            }


# ---------------------------------------------------------------------------
# LAN RPC Relay (pure stdlib TCP HMAC-PIN relay + UDP auto-discovery)
# ---------------------------------------------------------------------------

LAN_RELAY_DEFAULT_PORT = 47620
LAN_RELAY_DISCOVERY_PORT = 47621
LAN_RELAY_MAX_PAYLOAD_BYTES = 320
LAN_RELAY_MAX_FRAME_BYTES = 1024
LAN_RELAY_TTL_SEC = 60.0
LAN_RELAY_HEARTBEAT_SEC = 25.0
LAN_RELAY_PIN_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
_LAN_RELAY_PIN_RE = re.compile(r"^[A-Z0-9]{6}$")
_SAFE_RELAY_ASSET_KEY_RE = re.compile(r"^[A-Za-z0-9_]{1,64}$")
_ALLOWED_PRIVATE_V4_NETS = (
    ipaddress.IPv4Network("127.0.0.0/8"),
    ipaddress.IPv4Network("10.0.0.0/8"),
    ipaddress.IPv4Network("172.16.0.0/12"),
    ipaddress.IPv4Network("192.168.0.0/16"),
    ipaddress.IPv4Network("169.254.0.0/16"),
)
_ALLOWED_PRIVATE_V6_NETS = (
    ipaddress.IPv6Network("::1/128"),
    ipaddress.IPv6Network("fc00::/7"),
    ipaddress.IPv6Network("fe80::/10"),
)


def normalize_pairing_pin(raw: Any) -> str:
    """Normalize a 6-character alphanumeric pairing PIN; returns '' if empty or invalid."""
    if raw is None or isinstance(raw, bool):
        return ""
    pin = str(raw).strip().upper()
    return pin if _LAN_RELAY_PIN_RE.fullmatch(pin) else ""


def _generate_pairing_pin() -> str:
    return "".join(secrets.choice(LAN_RELAY_PIN_ALPHABET) for _ in range(6))


def is_private_or_loopback_ip(ip_str: Any) -> bool:
    """Return True iff ip_str is a literal private, link-local, or loopback IPv4/IPv6 address."""
    if not isinstance(ip_str, str):
        return False
    s = ip_str.strip()
    if not s:
        return False
    if s.startswith("[") and s.endswith("]"):
        s = s[1:-1].strip()
    if "%" in s:
        s = s.split("%", 1)[0].strip()
    if not s:
        return False
    try:
        addr = ipaddress.ip_address(s)
    except ValueError:
        return False
    if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is not None:
        addr = addr.ipv4_mapped
    if addr.is_unspecified or addr.is_multicast:
        return False
    if isinstance(addr, ipaddress.IPv4Address):
        return any(addr in net for net in _ALLOWED_PRIVATE_V4_NETS)
    return any(addr in net for net in _ALLOWED_PRIVATE_V6_NETS)


def _is_valid_stored_lan_ip(ip_str: Any) -> bool:
    """Strict validation for stored config/API target_ip and ps5.ip (rejects %zone suffixes and brackets)."""
    if not isinstance(ip_str, str):
        return False
    s = ip_str.strip()
    if not s or "%" in s or "[" in s or "]" in s:
        return False
    return is_private_or_loopback_ip(s)


def _normalize_peer_ip_key(ip_str: str) -> str:
    s = str(ip_str or "").strip()
    if s.startswith("[") and s.endswith("]"):
        s = s[1:-1].strip()
    if "%" in s:
        s = s.split("%", 1)[0].strip()
    try:
        addr = ipaddress.ip_address(s)
        if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped is not None:
            addr = addr.ipv4_mapped
        return str(addr)
    except ValueError:
        return s.lower()


def _sanitize_relay_text(val: Any, max_len: int) -> str:
    if val is None or isinstance(val, bool) or not isinstance(val, str):
        return ""
    cleaned = "".join(ch if (ch.isprintable() and ch not in "\r\n\t") else " " for ch in val)
    return " ".join(cleaned.split()).strip()[:max_len]


def _sanitize_relay_image_ref(val: Any) -> str:
    if not isinstance(val, str):
        return ""
    s = val.strip()
    if not s:
        return ""
    if _SAFE_RELAY_ASSET_KEY_RE.fullmatch(s):
        return s
    if len(s) <= 128 and _is_valid_custom_image_url(s):
        return s
    return ""


def sanitize_relay_payload(
    activity: Optional[dict[str, Any]],
    *,
    use_official_app: bool = False,
) -> dict[str, Any]:
    """Build a strictly whitelisted, PII-free LAN relay payload dict from a Discord activity."""
    if activity is None:
        return {"v": 1, "op": "clear"}
    if not isinstance(activity, dict):
        return {"v": 1, "op": "clear"}

    raw_tp = activity.get("type", 0)
    tp = raw_tp if (isinstance(raw_tp, int) and not isinstance(raw_tp, bool) and raw_tp in (0, 2)) else 0
    details = _sanitize_relay_text(activity.get("details"), 80) or "Grand Theft Auto VI"
    state = _sanitize_relay_text(activity.get("state"), 80)

    out: dict[str, Any] = {
        "v": 1,
        "op": "set",
        "tp": tp,
        "d": details,
    }
    if state:
        out["s"] = state

    raw_ts = activity.get("timestamps")
    if isinstance(raw_ts, dict):
        st_v = raw_ts.get("start")
        en_v = raw_ts.get("end")
        if isinstance(st_v, int) and not isinstance(st_v, bool) and st_v >= 0:
            if en_v is None:
                out["ts"] = [st_v]
            elif isinstance(en_v, int) and not isinstance(en_v, bool) and en_v >= st_v:
                out["ts"] = [st_v, en_v]

    raw_assets = activity.get("assets")
    if isinstance(raw_assets, dict):
        li = _sanitize_relay_image_ref(raw_assets.get("large_image"))
        lt = _sanitize_relay_text(raw_assets.get("large_text"), 48)
        si = _sanitize_relay_image_ref(raw_assets.get("small_image"))
        st = _sanitize_relay_text(raw_assets.get("small_text"), 48)
        if li:
            out["li"] = li
        if lt:
            out["lt"] = lt
        if si:
            out["si"] = si
        if st:
            out["st"] = st

    if tp != 2:
        raw_party = activity.get("party")
        if isinstance(raw_party, dict):
            sz = raw_party.get("size")
            if isinstance(sz, (list, tuple)) and len(sz) == 2:
                cur_p, max_p = sz[0], sz[1]
                if (
                    isinstance(cur_p, int)
                    and not isinstance(cur_p, bool)
                    and isinstance(max_p, int)
                    and not isinstance(max_p, bool)
                    and 1 <= cur_p <= max_p <= 1024
                ):
                    out["pt"] = [cur_p, max_p]

    if use_official_app:
        out["oa"] = 1

    return out


def _dump_relay_json(payload: dict[str, Any]) -> bytes:
    return json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def _truncate_relay_field_to_fit(p: dict[str, Any], key: str, min_chars: int) -> bool:
    """Truncate p[key] cleanly with '...' until _dump_relay_json(p) <= 320B or len < min_chars. Returns True if fits."""
    val = str(p.get(key) or "")
    if len(_dump_relay_json(p)) <= LAN_RELAY_MAX_PAYLOAD_BYTES:
        return True
    if len(val) <= min_chars:
        return False
    # Try longest prefix + '...' with total length >= min_chars
    lo = max(0, min_chars - 3)
    hi = len(val) - 4
    best: Optional[str] = None
    while lo <= hi:
        mid = (lo + hi) // 2
        cand = (val[:mid].rstrip() + "...") if mid > 0 else "..."
        if len(cand) < min_chars:
            lo = mid + 1
            continue
        p[key] = cand
        if len(_dump_relay_json(p)) <= LAN_RELAY_MAX_PAYLOAD_BYTES:
            best = cand
            lo = mid + 1
        else:
            hi = mid - 1
    if best is not None:
        p[key] = best
        return True
    p[key] = val
    return False


def encode_relay_payload(payload: dict[str, Any]) -> bytes:
    """Encode sanitized relay payload to compact UTF-8 JSON guaranteed <= LAN_RELAY_MAX_PAYLOAD_BYTES (320B)."""
    p = dict(payload)
    encoded = _dump_relay_json(p)
    if len(encoded) <= LAN_RELAY_MAX_PAYLOAD_BYTES:
        return encoded

    # Step 1: Drop hover texts
    p.pop("lt", None)
    p.pop("st", None)
    encoded = _dump_relay_json(p)
    if len(encoded) <= LAN_RELAY_MAX_PAYLOAD_BYTES:
        return encoded

    # Step 2: Drop external https:// image URLs if oversized
    if isinstance(p.get("li"), str) and p["li"].startswith("https://"):
        p.pop("li", None)
        encoded = _dump_relay_json(p)
        if len(encoded) <= LAN_RELAY_MAX_PAYLOAD_BYTES:
            return encoded
    if isinstance(p.get("si"), str) and p["si"].startswith("https://"):
        p.pop("si", None)
        encoded = _dump_relay_json(p)
        if len(encoded) <= LAN_RELAY_MAX_PAYLOAD_BYTES:
            return encoded

    # Step 3: Truncate "s" cleanly with "..."; omit if it would shrink < 4 chars
    if isinstance(p.get("s"), str):
        if _truncate_relay_field_to_fit(p, "s", 4):
            return _dump_relay_json(p)
        p.pop("s", None)
        encoded = _dump_relay_json(p)
        if len(encoded) <= LAN_RELAY_MAX_PAYLOAD_BYTES:
            return encoded

    # Step 4: If "d" would shrink < 16 chars, drop "pt", "si", "li" in order before truncating "d"
    if isinstance(p.get("d"), str):
        if _truncate_relay_field_to_fit(p, "d", 16):
            return _dump_relay_json(p)
        for drop_k in ("pt", "si", "li"):
            if drop_k in p:
                p.pop(drop_k, None)
                encoded = _dump_relay_json(p)
                if len(encoded) <= LAN_RELAY_MAX_PAYLOAD_BYTES:
                    return encoded
                if _truncate_relay_field_to_fit(p, "d", 16):
                    return _dump_relay_json(p)

        # Final hard guarantee: shrink "d" down to >= 1 char so encoded <= 320B
        d_val = str(p.get("d") or "GTA VI")
        for keep in range(len(d_val), 0, -1):
            cand = (d_val[: max(1, keep - 3)].rstrip() + "...") if keep >= 4 else d_val[:keep]
            p["d"] = cand or "VI"
            encoded = _dump_relay_json(p)
            if len(encoded) <= LAN_RELAY_MAX_PAYLOAD_BYTES:
                return encoded
        p["d"] = "VI"
        return _dump_relay_json(p)

    return encoded


def decode_relay_payload_to_activity(
    payload: dict[str, Any],
    *,
    session_token: str = "",
) -> tuple[bool, Optional[dict[str, Any]], bool]:
    """Validate and decode a LAN relay payload into (valid, activity_or_None, use_official_app)."""
    if not isinstance(payload, dict):
        return False, None, False
    ver = payload.get("v")
    if isinstance(ver, bool) or ver != 1:
        return False, None, False
    op = payload.get("op")
    if op == "clear":
        return True, None, False
    if op != "set":
        return False, None, False

    tp = payload.get("tp", 0)
    if isinstance(tp, bool) or not isinstance(tp, int) or tp not in (0, 2):
        return False, None, False

    raw_d = payload.get("d")
    if not isinstance(raw_d, str):
        return False, None, False
    clean_d = _sanitize_relay_text(raw_d, 128)
    if not clean_d:
        return False, None, False

    raw_oa = payload.get("oa", 0)
    if isinstance(raw_oa, bool):
        return False, None, False
    use_official_app = bool(raw_oa == 1)

    clean_s = ""
    if "s" in payload and payload["s"] is not None:
        if not isinstance(payload["s"], str):
            return False, None, False
        clean_s = _sanitize_relay_text(payload["s"], 128)

    timestamps: Optional[dict[str, int]] = None
    if "ts" in payload and payload["ts"] is not None:
        ts_val = payload["ts"]
        if not isinstance(ts_val, list) or not (1 <= len(ts_val) <= 2):
            return False, None, False
        if any(isinstance(x, bool) or not isinstance(x, int) or x < 0 for x in ts_val):
            return False, None, False
        if len(ts_val) == 2 and ts_val[0] > ts_val[1]:
            return False, None, False
        timestamps = {"start": ts_val[0]}
        if len(ts_val) == 2:
            timestamps["end"] = ts_val[1]

    assets: dict[str, str] = {}
    for src_k, dst_k in (("li", "large_image"), ("si", "small_image")):
        if src_k in payload and payload[src_k] is not None:
            if not isinstance(payload[src_k], str):
                return False, None, False
            raw_ref = payload[src_k].strip()
            if raw_ref:
                ref = _sanitize_relay_image_ref(raw_ref)
                if not ref:
                    return False, None, False
                assets[dst_k] = ref
    for src_k, dst_k in (("lt", "large_text"), ("st", "small_text")):
        if src_k in payload and payload[src_k] is not None:
            if not isinstance(payload[src_k], str):
                return False, None, False
            txt = _sanitize_relay_text(payload[src_k], 128)
            if txt:
                assets[dst_k] = txt

    party: Optional[dict[str, Any]] = None
    if "pt" in payload and payload["pt"] is not None:
        pt_val = payload["pt"]
        if not isinstance(pt_val, list) or len(pt_val) != 2:
            return False, None, False
        cur_p, max_p = pt_val[0], pt_val[1]
        if (
            isinstance(cur_p, bool)
            or isinstance(max_p, bool)
            or not isinstance(cur_p, int)
            or not isinstance(max_p, int)
            or not (1 <= cur_p <= max_p <= 1024)
        ):
            return False, None, False
        if tp == 0:
            pid = hashlib.sha256(f"{session_token}:{clean_d}".encode("utf-8")).hexdigest()[:16]
            party = {"id": pid, "size": [cur_p, max_p]}

    act: dict[str, Any] = {
        "type": tp,
        "details": clean_d,
    }
    if tp == 2:
        act["status_display_type"] = 2
    if clean_s:
        act["state"] = clean_s
    if timestamps:
        act["timestamps"] = timestamps
    if assets:
        act["assets"] = assets
    if party:
        act["party"] = party
    return True, act, use_official_app


def discover_lan_receivers(
    discovery_port: int = LAN_RELAY_DISCOVERY_PORT,
    timeout: float = 1.2,
    bind_ip: str = "0.0.0.0",
    broadcast_addr: str = "255.255.255.255",
) -> list[dict[str, Any]]:
    """Broadcast a UDP LAN discovery probe and return deduplicated private/loopback receivers."""
    try:
        dport = int(discovery_port)
    except (TypeError, ValueError):
        return []
    if dport < 1024 or dport > 65535:
        return []

    nonce = secrets.token_hex(8)
    probe = json.dumps({"gta6rpc_discover": 1, "v": 1, "nonce": nonce}, separators=(",", ":")).encode("utf-8")
    results: list[dict[str, Any]] = []
    seen: set[tuple[str, int]] = set()
    sock: Optional[socket.socket] = None
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.bind((bind_ip, 0))
        sock.sendto(probe, (broadcast_addr, dport))
        deadline = time.monotonic() + max(0.2, float(timeout))
        while True:
            rem = deadline - time.monotonic()
            if rem <= 0.0:
                break
            sock.settimeout(rem)
            try:
                data, addr = sock.recvfrom(1024)
            except socket.timeout:
                break
            sender_ip = str(addr[0])
            if not is_private_or_loopback_ip(sender_ip):
                continue
            try:
                offer = json.loads(data.decode("utf-8", errors="ignore"))
            except (ValueError, json.JSONDecodeError):
                continue
            if not isinstance(offer, dict):
                continue
            if offer.get("gta6rpc_offer") != 1 or offer.get("v") != 1:
                continue
            if offer.get("nonce") != nonce:
                continue
            port = offer.get("port")
            if isinstance(port, bool) or not isinstance(port, int) or not (1024 <= port <= 65535):
                continue
            clean_ip = _normalize_peer_ip_key(sender_ip)
            key = (clean_ip, port)
            if key in seen:
                continue
            seen.add(key)
            results.append({
                "ip": clean_ip,
                "port": port,
                "name": _sanitize_relay_text(offer.get("name"), 48) or "GTA VI RPC Receiver",
            })
    except OSError:
        pass
    finally:
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass
    return results


def _recv_json_line(sock: socket.socket, deadline: float, max_bytes: int = LAN_RELAY_MAX_FRAME_BYTES) -> Optional[dict[str, Any]]:
    buf = bytearray()
    while True:
        rem = deadline - time.monotonic()
        if rem <= 0.0:
            return None
        sock.settimeout(rem)
        chunk = sock.recv(max_bytes - len(buf) + 1)
        if not chunk:
            return None
        buf.extend(chunk)
        if b"\n" in buf:
            break
        if len(buf) > max_bytes:
            return None
    line = bytes(buf).split(b"\n", 1)[0]
    if len(line) > max_bytes:
        return None
    try:
        obj = json.loads(line.decode("utf-8"))
        return obj if isinstance(obj, dict) else None
    except (UnicodeDecodeError, ValueError, json.JSONDecodeError):
        return None


class LanRelayReceiver:
    """
    Pure-stdlib dual-stack TCP + UDP discovery receiver for LAN RPC Relay.
    Enforces strict private/loopback IP allowlisting, 1-RTT HMAC-SHA256 PIN auth,
    5-failure/30s pre-challenge lockout (max 256 IPs), 8-thread concurrency cap, and 3s deadline.
    """

    _MAX_TRACKED_IPS = 256
    _MAX_CONCURRENT_HANDLERS = 8

    def __init__(
        self,
        port: int = LAN_RELAY_DEFAULT_PORT,
        discovery_port: int = LAN_RELAY_DISCOVERY_PORT,
        pin: str = "",
        auto_discover: bool = True,
        bind_host: str = "",
        verbose: bool = False,
    ) -> None:
        self.port = int(port if port is not None else LAN_RELAY_DEFAULT_PORT)
        self.discovery_port = int(discovery_port if discovery_port is not None else LAN_RELAY_DISCOVERY_PORT)
        self.pin = normalize_pairing_pin(pin)
        self.auto_discover = bool(auto_discover)
        self.bind_host = str(bind_host or "").strip()
        self.verbose = verbose

        self._lock = threading.Lock()
        self._stop_evt = threading.Event()
        self._handler_sem = threading.BoundedSemaphore(self._MAX_CONCURRENT_HANDLERS)
        self._tcp_sock: Optional[socket.socket] = None
        self._udp_sock: Optional[socket.socket] = None
        self._threads: list[threading.Thread] = []
        self._session_token = secrets.token_hex(8)

        self.bound_port: int = 0
        self.bound_discovery_port: int = 0
        self.last_error: str = ""
        self._active_activity: Optional[dict[str, Any]] = None
        self._use_official_app: bool = False
        self._has_payload: bool = False
        self._last_rx_mono: float = 0.0
        # ip_key -> [fail_count, first_fail_mono, locked_until_mono]
        self._auth_failures: dict[str, list[Any]] = {}

    def config_signature(self) -> tuple[Any, ...]:
        return (self.port, self.discovery_port, self.pin, self.auto_discover, self.bind_host)

    def start(self) -> None:
        if self._threads:
            return
        self._stop_evt.clear()
        tcp_sock: Optional[socket.socket] = None
        try:
            if not self.bind_host:
                try:
                    s6 = socket.socket(socket.AF_INET6, socket.SOCK_STREAM)
                    s6.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                    s6.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
                    s6.bind(("::", self.port))
                    tcp_sock = s6
                except OSError:
                    try:
                        s6.close()  # type: ignore[possibly-undefined]
                    except Exception:
                        pass
                    tcp_sock = None
            if tcp_sock is None:
                fam = socket.AF_INET6 if ":" in self.bind_host else socket.AF_INET
                host = self.bind_host or "0.0.0.0"
                s_fb = socket.socket(fam, socket.SOCK_STREAM)
                s_fb.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                s_fb.bind((host, self.port))
                tcp_sock = s_fb
            tcp_sock.listen(16)
            tcp_sock.settimeout(0.5)
            self._tcp_sock = tcp_sock
            self.bound_port = int(tcp_sock.getsockname()[1])
        except OSError as exc:
            self.last_error = f"TCP bind failed on port {self.port}: {exc}"
            if tcp_sock is not None:
                try:
                    tcp_sock.close()
                except OSError:
                    pass
            return

        t_tcp = threading.Thread(target=self._tcp_accept_loop, name="lan-relay-tcp", daemon=True)
        t_tcp.start()
        self._threads.append(t_tcp)

        if self.auto_discover and self.discovery_port > 0:
            udp_sock: Optional[socket.socket] = None
            try:
                udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                udp_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                udp_sock.bind(("0.0.0.0", self.discovery_port))
                udp_sock.settimeout(0.5)
                self._udp_sock = udp_sock
                self.bound_discovery_port = int(udp_sock.getsockname()[1])
                t_udp = threading.Thread(target=self._udp_discovery_loop, name="lan-relay-udp", daemon=True)
                t_udp.start()
                self._threads.append(t_udp)
            except OSError as exc:
                self.last_error = f"Discovery UDP bind failed on port {self.discovery_port}: {exc}"
                if udp_sock is not None:
                    try:
                        udp_sock.close()
                    except OSError:
                        pass

    def stop(self) -> None:
        self._stop_evt.set()
        for attr in ("_tcp_sock", "_udp_sock"):
            s = getattr(self, attr, None)
            setattr(self, attr, None)
            if s is not None:
                try:
                    s.close()
                except OSError:
                    pass
        for t in list(self._threads):
            t.join(timeout=1.5)
        self._threads.clear()

    def _is_ip_locked_out(self, ip_key: str, now_m: float) -> bool:
        with self._lock:
            rec = self._auth_failures.get(ip_key)
            if rec is None:
                return False
            _cnt, first_m, locked_until = rec
            if locked_until > now_m:
                return True
            if (now_m - first_m) > 30.0:
                self._auth_failures.pop(ip_key, None)
            return False

    def _record_auth_failure(self, ip_key: str, now_m: float) -> None:
        with self._lock:
            rec = self._auth_failures.get(ip_key)
            if rec is not None and (now_m - rec[1]) <= 30.0:
                rec[0] += 1
                if rec[0] >= 5:
                    rec[2] = now_m + 30.0
                return
            # Evict expired entries first, then oldest if at cap
            if len(self._auth_failures) >= self._MAX_TRACKED_IPS:
                expired = [
                    k for k, v in self._auth_failures.items()
                    if v[2] <= now_m and (now_m - v[1]) > 30.0
                ]
                for k in expired:
                    self._auth_failures.pop(k, None)
                while len(self._auth_failures) >= self._MAX_TRACKED_IPS:
                    oldest_k = min(self._auth_failures, key=lambda k: self._auth_failures[k][1])
                    self._auth_failures.pop(oldest_k, None)
            self._auth_failures[ip_key] = [1, now_m, 0.0]

    def _clear_auth_failures(self, ip_key: str) -> None:
        with self._lock:
            self._auth_failures.pop(ip_key, None)

    def _tcp_accept_loop(self) -> None:
        while not self._stop_evt.is_set():
            srv = self._tcp_sock
            if srv is None:
                break
            try:
                conn, addr = srv.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            peer_ip = str(addr[0]) if addr else ""
            if not is_private_or_loopback_ip(peer_ip):
                try:
                    conn.close()
                except OSError:
                    pass
                continue
            if not self._handler_sem.acquire(blocking=False):
                try:
                    conn.close()
                except OSError:
                    pass
                continue

            def _runner(c: socket.socket = conn, pip: str = peer_ip) -> None:
                try:
                    self._handle_tcp_client(c, pip)
                finally:
                    try:
                        c.close()
                    except OSError:
                        pass
                    self._handler_sem.release()

            threading.Thread(target=_runner, name="lan-relay-conn", daemon=True).start()

    def _handle_tcp_client(self, conn: socket.socket, peer_ip: str) -> None:
        ip_key = _normalize_peer_ip_key(peer_ip)
        now_m = time.monotonic()
        if self._is_ip_locked_out(ip_key, now_m):
            return
        if not self.pin:
            try:
                conn.settimeout(1.0)
                conn.sendall(b'{"ok":false,"err":"pin_not_configured"}\n')
            except OSError:
                pass
            return

        deadline = now_m + 3.0
        chal = secrets.token_hex(16)
        try:
            rem = deadline - time.monotonic()
            if rem <= 0.0:
                return
            conn.settimeout(rem)
            conn.sendall(json.dumps({"v": 1, "chal": chal}, separators=(",", ":")).encode("utf-8") + b"\n")

            msg = _recv_json_line(conn, deadline, LAN_RELAY_MAX_FRAME_BYTES)
            if not isinstance(msg, dict):
                self._record_auth_failure(ip_key, time.monotonic())
                conn.settimeout(max(0.1, deadline - time.monotonic()))
                conn.sendall(b'{"ok":false,"err":"auth_failed"}\n')
                return

            msg_v = msg.get("v")
            got_chal = msg.get("chal")
            got_mac = msg.get("mac")
            payload = msg.get("p")
            if (
                isinstance(msg_v, bool)
                or msg_v != 1
                or not isinstance(got_chal, str)
                or not isinstance(got_mac, str)
                or len(got_mac) != 64
                or not isinstance(payload, dict)
            ):
                self._record_auth_failure(ip_key, time.monotonic())
                conn.settimeout(max(0.1, deadline - time.monotonic()))
                conn.sendall(b'{"ok":false,"err":"auth_failed"}\n')
                return

            if not hmac.compare_digest(got_chal, chal):
                self._record_auth_failure(ip_key, time.monotonic())
                conn.settimeout(max(0.1, deadline - time.monotonic()))
                conn.sendall(b'{"ok":false,"err":"auth_failed"}\n')
                return

            p_wire = _dump_relay_json(payload)
            if len(p_wire) > LAN_RELAY_MAX_PAYLOAD_BYTES:
                self._record_auth_failure(ip_key, time.monotonic())
                conn.settimeout(max(0.1, deadline - time.monotonic()))
                conn.sendall(b'{"ok":false,"err":"payload_too_large"}\n')
                return

            p_canon = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
            expected_mac = hmac.new(
                self.pin.encode("utf-8"),
                f"{chal}:{p_canon}".encode("utf-8"),
                hashlib.sha256,
            ).hexdigest()
            if not hmac.compare_digest(got_mac.lower(), expected_mac):
                self._record_auth_failure(ip_key, time.monotonic())
                conn.settimeout(max(0.1, deadline - time.monotonic()))
                conn.sendall(b'{"ok":false,"err":"auth_failed"}\n')
                return

            self._clear_auth_failures(ip_key)
            ok_dec, activity, use_oa = decode_relay_payload_to_activity(payload, session_token=self._session_token)
            if not ok_dec:
                conn.settimeout(max(0.1, deadline - time.monotonic()))
                conn.sendall(b'{"ok":false,"err":"invalid_payload"}\n')
                return

            with self._lock:
                if activity is None:
                    self._active_activity = None
                    self._use_official_app = False
                    self._has_payload = False
                    self._last_rx_mono = time.monotonic()
                else:
                    self._active_activity = activity
                    self._use_official_app = use_oa
                    self._has_payload = True
                    self._last_rx_mono = time.monotonic()
                self.last_error = ""

            conn.settimeout(max(0.1, deadline - time.monotonic()))
            conn.sendall(b'{"ok":true}\n')
        except OSError:
            pass

    def _udp_discovery_loop(self) -> None:
        while not self._stop_evt.is_set():
            usock = self._udp_sock
            if usock is None:
                break
            try:
                data, addr = usock.recvfrom(512)
            except socket.timeout:
                continue
            except OSError:
                break
            if not self.auto_discover:
                continue
            peer_ip = str(addr[0]) if addr else ""
            if not is_private_or_loopback_ip(peer_ip):
                continue
            try:
                req = json.loads(data.decode("utf-8", errors="ignore"))
            except (ValueError, json.JSONDecodeError):
                continue
            if not isinstance(req, dict):
                continue
            if req.get("gta6rpc_discover") != 1 or req.get("v") != 1:
                continue
            nonce = req.get("nonce")
            if not isinstance(nonce, str) or not (8 <= len(nonce) <= 64) or not nonce.isalnum():
                continue
            offer = json.dumps(
                {
                    "gta6rpc_offer": 1,
                    "v": 1,
                    "nonce": nonce,
                    "port": self.bound_port or self.port,
                    "name": "GTA VI RPC Receiver",
                },
                separators=(",", ":"),
            ).encode("utf-8")
            try:
                usock.sendto(offer, addr)
            except OSError:
                pass

    def get_state(self, ttl_sec: float = LAN_RELAY_TTL_SEC) -> tuple[bool, Optional[dict[str, Any]], bool]:
        """Return (active, activity_or_None, use_official_app), expiring after ttl_sec."""
        now_m = time.monotonic()
        with self._lock:
            if not self._has_payload or self._active_activity is None:
                return False, None, False
            if (now_m - self._last_rx_mono) > ttl_sec:
                self._active_activity = None
                self._use_official_app = False
                self._has_payload = False
                return False, None, False
            return True, json.loads(json.dumps(self._active_activity)), self._use_official_app

    def status_summary(self) -> dict[str, Any]:
        now_m = time.monotonic()
        with self._lock:
            conn = bool(self._has_payload and (now_m - self._last_rx_mono) <= LAN_RELAY_TTL_SEC)
            return {
                "mode": "receive",
                "active": self._tcp_sock is not None,
                "port": self.bound_port or self.port,
                "target_port": self.bound_port or self.port,
                "has_pin": bool(self.pin),
                "has_target": False,
                "connected": conn,
                "last_error": self.last_error,
            }


class LanRelaySender:
    """
    Pure-stdlib TCP HMAC-PIN sender + background non-blocking dispatcher for LAN RPC Relay.
    Refuses empty/invalid PINs and non-private/loopback target IPs before opening sockets.
    """

    def __init__(
        self,
        target_ip: str = "",
        target_port: int = LAN_RELAY_DEFAULT_PORT,
        pin: str = "",
        discovery_port: int = LAN_RELAY_DISCOVERY_PORT,
        auto_discover: bool = True,
        verbose: bool = False,
    ) -> None:
        self.target_ip = str(target_ip or "").strip()
        self.target_port = int(target_port if target_port is not None else LAN_RELAY_DEFAULT_PORT)
        self.pin = normalize_pairing_pin(pin)
        self.discovery_port = int(discovery_port if discovery_port is not None else LAN_RELAY_DISCOVERY_PORT)
        self.auto_discover = bool(auto_discover)
        self.verbose = verbose

        self._lock = threading.Lock()
        self._cond = threading.Condition(self._lock)
        self._stop_evt = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._pending: Optional[tuple[Optional[dict[str, Any]], bool]] = None
        self._has_pending: bool = False

        self._discovered_ip: str = ""
        self._discovered_port: int = 0
        self._discovered_at: float = 0.0
        self.connected: bool = False
        self.last_error: str = ""

    def config_signature(self) -> tuple[Any, ...]:
        return (self.target_ip, self.target_port, self.pin, self.discovery_port, self.auto_discover)

    def start(self) -> None:
        if self._thread is not None:
            return
        self._stop_evt.clear()
        self._thread = threading.Thread(target=self._worker_loop, name="lan-relay-tx", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop_evt.set()
        with self._cond:
            self._has_pending = False
            self._pending = None
            self._cond.notify_all()
        if self._thread is not None:
            self._thread.join(timeout=1.5)
            self._thread = None

    def _worker_loop(self) -> None:
        while not self._stop_evt.is_set():
            with self._cond:
                while not self._has_pending and not self._stop_evt.is_set():
                    self._cond.wait(timeout=1.0)
                if self._stop_evt.is_set():
                    break
                item = self._pending
                self._pending = None
                self._has_pending = False
            if item is not None:
                act, use_oa = item
                self.send_activity(act, use_official_app=use_oa, timeout=3.0)

    def send_activity_async(self, activity: Optional[dict[str, Any]], *, use_official_app: bool = False) -> None:
        act_copy = json.loads(json.dumps(activity)) if activity is not None else None
        if self._thread is None:
            self.start()
        with self._cond:
            self._pending = (act_copy, bool(use_official_app))
            self._has_pending = True
            self._cond.notify_all()

    def _resolve_target(self) -> tuple[str, int, str]:
        if self.target_ip:
            if not _is_valid_stored_lan_ip(self.target_ip):
                return "", 0, "Target IP must be a private or loopback IPv4/IPv6 address (no hostnames or %zone)."
            if not (1024 <= self.target_port <= 65535):
                return "", 0, "Target port must be between 1024 and 65535."
            return self.target_ip, self.target_port, ""
        if not self.auto_discover:
            return "", 0, "No target IP configured and auto-discovery is disabled."
        now_m = time.monotonic()
        with self._lock:
            if self._discovered_ip and (now_m - self._discovered_at) <= 30.0:
                return self._discovered_ip, self._discovered_port, ""
        found = discover_lan_receivers(discovery_port=self.discovery_port, timeout=1.0)
        if not found:
            return "", 0, "No GTA VI RPC Receiver discovered on LAN."
        first = found[0]
        ip_f = str(first["ip"])
        port_f = int(first["port"])
        with self._lock:
            self._discovered_ip = ip_f
            self._discovered_port = port_f
            self._discovered_at = time.monotonic()
        return ip_f, port_f, ""

    def send_activity(
        self,
        activity: Optional[dict[str, Any]],
        *,
        use_official_app: bool = False,
        timeout: float = 3.0,
    ) -> tuple[bool, str]:
        pin = normalize_pairing_pin(self.pin)
        if not pin:
            err = "Pairing PIN must be 6 alphanumeric characters."
            with self._lock:
                self.connected = False
                self.last_error = err
            return False, err

        ip_use, port_use, r_err = self._resolve_target()
        if r_err or not ip_use or not is_private_or_loopback_ip(ip_use):
            err = r_err or "Target IP must be private or loopback."
            with self._lock:
                self.connected = False
                self.last_error = err
            return False, err

        payload_raw = sanitize_relay_payload(activity, use_official_app=use_official_app)
        encoded_p = encode_relay_payload(payload_raw)
        payload = json.loads(encoded_p.decode("utf-8"))
        p_canon = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)

        deadline = time.monotonic() + max(0.5, float(timeout))
        sock: Optional[socket.socket] = None
        try:
            sock = socket.create_connection((ip_use, port_use), timeout=max(0.5, float(timeout)))
            chal_msg = _recv_json_line(sock, deadline, LAN_RELAY_MAX_FRAME_BYTES)
            if not isinstance(chal_msg, dict):
                raise OSError("Receiver closed connection without challenge.")
            if chal_msg.get("ok") is False:
                err = str(chal_msg.get("err") or "Receiver rejected connection.")
                with self._lock:
                    self.connected = False
                    self.last_error = err
                return False, err
            chal = chal_msg.get("chal")
            if chal_msg.get("v") != 1 or not isinstance(chal, str) or not (8 <= len(chal) <= 64):
                raise OSError("Invalid challenge from receiver.")

            mac = hmac.new(pin.encode("utf-8"), f"{chal}:{p_canon}".encode("utf-8"), hashlib.sha256).hexdigest()
            frame = json.dumps(
                {"v": 1, "chal": chal, "mac": mac, "p": payload},
                separators=(",", ":"),
                ensure_ascii=False,
            ).encode("utf-8") + b"\n"
            rem = deadline - time.monotonic()
            if rem <= 0.0:
                raise TimeoutError("Relay send timed out.")
            sock.settimeout(rem)
            sock.sendall(frame)

            resp = _recv_json_line(sock, deadline, LAN_RELAY_MAX_FRAME_BYTES)
            if not isinstance(resp, dict):
                raise OSError("No response from receiver.")
            if resp.get("ok") is True:
                with self._lock:
                    self.connected = True
                    self.last_error = ""
                return True, "ok"
            err = str(resp.get("err") or "auth_failed")
            with self._lock:
                self.connected = False
                self.last_error = err
            return False, err
        except (OSError, TimeoutError) as exc:
            err = str(exc) or "Connection failed"
            with self._lock:
                self.connected = False
                self.last_error = err
                if not self.target_ip:
                    self._discovered_ip = ""
                    self._discovered_at = 0.0
            return False, err
        finally:
            if sock is not None:
                try:
                    sock.close()
                except OSError:
                    pass

    def test_connection(self, timeout: float = 3.0) -> tuple[bool, str]:
        return self.send_activity(None, timeout=timeout)

    def status_summary(self) -> dict[str, Any]:
        with self._lock:
            has_tgt = bool(self.target_ip or self._discovered_ip)
            return {
                "mode": "send",
                "active": True,
                "port": self.target_port,
                "target_port": self._discovered_port or self.target_port,
                "has_pin": bool(self.pin),
                "has_target": has_tgt,
                "connected": self.connected,
                "last_error": self.last_error,
            }


def _ensure_receive_pin(config_path: Path, cfg: dict[str, Any]) -> str:
    """Auto-generate and persist a 6-character pairing PIN if receive mode has an empty/invalid PIN."""
    lr = cfg.setdefault("lan_relay", dict(DEFAULT_CONFIG["lan_relay"]))
    pin = normalize_pairing_pin(lr.get("pin"))
    if not pin:
        pin = _generate_pairing_pin()
        lr["pin"] = pin
        try:
            save_config(config_path, cfg)
        except OSError:
            pass
    return pin


def read_latest_save_info(data_dirs: Optional[Any]) -> dict[str, Any]:
    """Reads the newest ASAV save header strictly read-only across one or more runner data dirs."""
    if not data_dirs:
        return {}
    dirs: list[Path] = [data_dirs] if isinstance(data_dirs, PurePath) else list(data_dirs)
    dirs = [d for d in dirs if isinstance(d, PurePath) and d.is_dir()]
    if not dirs:
        return {}

    newest_mtime = -1.0
    newest_path: Optional[Path] = None

    # Layouts:
    #   Larp/VODKA/Clancy/Kelvaroq: <data_dir>/<title_id>/saves/<user>/<container>/SARC*/v*/0
    #   Suspect/Native/PengVIn:     <data_dir>/saves/<user>/<container>/SARC*/v*/0,
    #                               <data_dir>/saves/<profile>/SARC*/v*/0,
    #                               <data_dir>/saves/SARC*/v*/0, or <data_dir>/SARC*/v*/0
    for data_dir in dirs:
        patterns = (
            str(data_dir / "*" / "saves" / "*" / "*" / "SARC*" / "v*" / "0"),
            str(data_dir / "*" / "saves" / "*" / "SARC*" / "v*" / "0"),
            str(data_dir / "saves" / "*" / "*" / "SARC*" / "v*" / "0"),
            str(data_dir / "saves" / "*" / "SARC*" / "v*" / "0"),
            str(data_dir / "saves" / "SARC*" / "v*" / "0"),
            str(data_dir / "*" / "SARC*" / "v*" / "0"),
            str(data_dir / "SARC*" / "v*" / "0"),
        )
        for pattern in patterns:
            for match in glob.glob(pattern):
                p = Path(match)
                try:
                    st = p.stat()
                    if st.st_size >= 0x160 and st.st_mtime > newest_mtime:
                        newest_mtime = st.st_mtime
                        newest_path = p
                except OSError:
                    continue

    if not newest_path:
        return {}

    try:
        with newest_path.open("rb") as f:
            hdr = f.read(0x164)
        if len(hdr) < 0x160 or hdr[:4] != b"ASAV":
            return {}

        title_raw = hdr[0x28:0x120]
        end = title_raw.find(b"\x00\x00")
        if end != -1 and end % 2 == 1:
            end += 1
        raw_title = (title_raw[:end] if end != -1 else title_raw).decode("utf-16le", "ignore").strip()
        mission = re.sub(r"^\(Autosave\)\s*", "", raw_title, flags=re.I).strip()

        pct = struct.unpack("<f", hdr[0x158:0x15C])[0]
        if not (0.0 <= pct <= 100.0):
            pct = None

        return {
            "mission": mission or None,
            "completion_pct": round(pct, 2) if pct is not None else None,
            "mtime": newest_mtime,
            "source_tag": _classify_save_source_tag(newest_path),
        }
    except Exception:
        return {}


class PlayLogTailer:
    """Incrementally tails play.log read-only for live vehicle/cutscene state."""

    def __init__(self, path: Optional[Path]):
        self.path = path
        self.offset = 0
        self.inode = None
        self.activity: Optional[str] = None
        self.cinematic = False

    def poll(self, session_start: Optional[int] = None) -> Optional[str]:
        if not self.path or not self.path.is_file():
            return None
        try:
            st = self.path.stat()
            inode = getattr(st, "st_ino", None)
            is_stale_file = session_start is not None and st.st_mtime < (session_start - 15)
            if inode != self.inode or st.st_size < self.offset:
                self.inode = inode
                # If play.log hasn't been touched during this game session, skip past old lines
                # so a stale cutscene/seat from an earlier session never hijacks the RPC.
                self.offset = st.st_size if is_stale_file else max(0, st.st_size - 65536)
                self.activity = None
                self.cinematic = False

            if is_stale_file:
                return None

            if st.st_size == self.offset:
                return "In a Cutscene" if self.cinematic else self.activity

            with self.path.open("rb") as f:
                f.seek(self.offset)
                chunk = f.read(262144)
                self.offset = f.tell()

            for raw_line in chunk.decode("utf-8", "ignore").splitlines():
                line = ANSI_RE.sub("", raw_line)
                if "cinematic camera changed" in line:
                    if "cinematic=true" in line:
                        self.cinematic = True
                    elif "cinematic=false" in line:
                        self.cinematic = False
                elif "seat changed" in line:
                    if "seat=AircraftPilot" in line:
                        self.activity = "Flying"
                    elif "seat=Driver" in line:
                        self.activity = "Driving"
                    elif "seat=Passenger" in line:
                        self.activity = "Riding as Passenger"
                    elif "seat=None" in line:
                        self.activity = "On Foot"
        except OSError:
            return None

        return "In a Cutscene" if self.cinematic else self.activity


# ---------------------------------------------------------------------------
# Cross-platform Discord / Equibop / Vesktop IPC client (pure stdlib)
# ---------------------------------------------------------------------------


class DiscordIPC:
    OP_HANDSHAKE = 0
    OP_FRAME = 1
    OP_CLOSE = 2
    OP_PING = 3
    OP_PONG = 4

    def __init__(self, client_id: str, custom_socket: str = "auto"):
        self.client_id = client_id
        self.custom_socket = custom_socket
        self._sock: Optional[socket.socket] = None
        self._pipe = None
        self.connected_path: Optional[str] = None
        self.user: Optional[dict[str, str]] = None

    @property
    def connected(self) -> bool:
        return self._sock is not None or self._pipe is not None

    def _candidate_unix_sockets(self) -> list[str]:
        if self.custom_socket and self.custom_socket != "auto":
            return [os.path.expanduser(self.custom_socket)]

        runtime_dir = os.environ.get("XDG_RUNTIME_DIR") or f"/run/user/{os.getuid()}"
        dirs = [
            runtime_dir,
            os.path.join(runtime_dir, "app", "io.github.equicord.equibop"),
            os.path.join(runtime_dir, "app", "org.equicord.equibop"),
            os.path.join(runtime_dir, "app", "dev.vencord.Vesktop"),
            os.path.join(runtime_dir, "app", "com.discordapp.Discord"),
            os.path.join(runtime_dir, "snap.discord"),
            os.environ.get("TMPDIR", "/tmp"),
            "/tmp",
        ]
        seen: set[str] = set()
        out: list[str] = []
        for d in dirs:
            if not d or d in seen or not os.path.isdir(d):
                continue
            seen.add(d)
            for i in range(10):
                p = os.path.join(d, f"discord-ipc-{i}")
                if os.path.exists(p):
                    out.append(p)
        return out

    def connect(self) -> bool:
        self.close()
        if not self.client_id:
            return False

        if sys.platform == "win32":
            for i in range(10):
                pipe_path = rf"\\.\pipe\discord-ipc-{i}"
                try:
                    self._pipe = open(pipe_path, "r+b", buffering=0)
                    self.connected_path = pipe_path
                    if self._handshake():
                        return True
                    self.close()
                except OSError:
                    self.close()
            return False

        for sock_path in self._candidate_unix_sockets():
            s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            s.settimeout(3.0)
            try:
                s.connect(sock_path)
                self._sock = s
                self.connected_path = sock_path
                if self._handshake():
                    return True
                self.close()
            except OSError:
                try:
                    s.close()
                except OSError:
                    pass
                self.close()
        return False

    def check_connection(self) -> bool:
        """Detects closed/crashed Equibop/Discord sockets immediately, even when idle."""
        if not self.connected:
            return False
        if self._sock is not None:
            try:
                while True:
                    readable, _, errored = select.select([self._sock], [], [self._sock], 0.0)
                    if errored:
                        self.close()
                        return False
                    if not readable:
                        return True
                    # Peek first to detect clean EOF without blocking
                    peek = self._sock.recv(1, socket.MSG_PEEK)
                    if not peek:
                        self.close()
                        return False
                    op, _ = self._recv()
                    if op == self.OP_CLOSE:
                        self.close()
                        return False
                    if op == self.OP_PING:
                        self._send(self.OP_PONG, {})
            except Exception:
                self.close()
                return False
        if self._pipe is not None and sys.platform == "win32":
            try:
                import ctypes
                import msvcrt
                from ctypes import wintypes

                handle = msvcrt.get_osfhandle(self._pipe.fileno())
                avail = wintypes.DWORD(0)
                kernel32 = ctypes.windll.kernel32
                kernel32.PeekNamedPipe.argtypes = [
                    wintypes.HANDLE,
                    ctypes.c_void_p,
                    wintypes.DWORD,
                    ctypes.c_void_p,
                    ctypes.POINTER(wintypes.DWORD),
                    ctypes.c_void_p,
                ]
                kernel32.PeekNamedPipe.restype = wintypes.BOOL
                while True:
                    ok = kernel32.PeekNamedPipe(handle, None, 0, None, ctypes.byref(avail), None)
                    if not ok:
                        self.close()
                        return False
                    if avail.value == 0:
                        return True
                    op, _ = self._recv()
                    if op == self.OP_CLOSE:
                        self.close()
                        return False
                    if op == self.OP_PING:
                        self._send(self.OP_PONG, {})
            except Exception:
                self.close()
                return False
        return True

    def close(self) -> None:
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None
        if self._pipe is not None:
            try:
                self._pipe.close()
            except OSError:
                pass
            self._pipe = None
        self.connected_path = None
        self.user = None

    def _write_exact(self, data: bytes) -> None:
        if self._sock is not None:
            self._sock.sendall(data)
        elif self._pipe is not None:
            self._pipe.write(data)
            self._pipe.flush()
        else:
            raise OSError("not connected")

    def _read_exact(self, n: int) -> bytes:
        buf = bytearray()
        while len(buf) < n:
            if self._sock is not None:
                chunk = self._sock.recv(n - len(buf))
            elif self._pipe is not None:
                chunk = self._pipe.read(n - len(buf))
            else:
                raise OSError("not connected")
            if not chunk:
                raise EOFError("IPC closed by peer")
            buf.extend(chunk)
        return bytes(buf)

    def _send(self, op: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload).encode("utf-8")
        header = struct.pack("<II", op, len(body))
        self._write_exact(header + body)

    def _recv(self) -> tuple[int, dict[str, Any]]:
        header = self._read_exact(8)
        op, length = struct.unpack("<II", header)
        if length > 1024 * 1024:
            raise ValueError(f"IPC frame too large: {length}")
        body = self._read_exact(length)
        data = json.loads(body.decode("utf-8", "replace")) if body else {}
        return op, data

    @staticmethod
    def _parse_ready_user(raw_user: Any) -> Optional[dict[str, str]]:
        if not isinstance(raw_user, dict):
            return None
        uid = str(raw_user.get("id") or "").strip()
        username = str(raw_user.get("username") or "").strip()
        if not uid or not username:
            return None
        display_name = str(raw_user.get("global_name") or username).strip() or username
        avatar_hash = str(raw_user.get("avatar") or "").strip()
        if avatar_hash and re.fullmatch(r"[A-Za-z0-9_]+", avatar_hash):
            ext = "gif" if avatar_hash.startswith("a_") else "png"
            avatar_url = f"https://cdn.discordapp.com/avatars/{uid}/{avatar_hash}.{ext}?size=256"
        else:
            disc = str(raw_user.get("discriminator") or "0")
            try:
                idx = (int(disc) % 5) if (disc and disc != "0") else ((int(uid) >> 22) % 6)
            except ValueError:
                idx = 0
            avatar_url = f"https://cdn.discordapp.com/embed/avatars/{idx}.png"
        deco_url = ""
        deco = raw_user.get("avatar_decoration_data")
        if isinstance(deco, dict):
            asset = str(deco.get("asset") or "").strip()
            if asset and re.fullmatch(r"[A-Za-z0-9_]+", asset):
                deco_url = f"https://cdn.discordapp.com/avatar-decoration-presets/{asset}.png?size=160&passthrough=true"
        return {
            "id": uid,
            "username": username[:40],
            "display_name": display_name[:40],
            "avatar_url": avatar_url,
            "decoration_url": deco_url,
        }

    def _handshake(self) -> bool:
        try:
            self._send(self.OP_HANDSHAKE, {"v": 1, "client_id": self.client_id})
            op, data = self._recv()
            if op == self.OP_CLOSE:
                return False
            if op == self.OP_FRAME and data.get("evt") == "READY":
                ready_data = data.get("data") if isinstance(data.get("data"), dict) else {}
                self.user = self._parse_ready_user(ready_data.get("user"))
                return True
            return False
        except Exception:
            return False

    def set_activity(self, activity: Optional[dict[str, Any]]) -> bool:
        if not self.connected:
            return False
        payload = {
            "cmd": "SET_ACTIVITY",
            "args": {
                "pid": os.getpid(),
                "activity": activity,
            },
            "nonce": str(uuid.uuid4()),
        }
        try:
            self._send(self.OP_FRAME, payload)
            op, _ = self._recv()
            if op == self.OP_PING:
                self._send(self.OP_PONG, {})
                op, _ = self._recv()
            if op == self.OP_CLOSE:
                self.close()
                return False
            return True
        except Exception:
            self.close()
            return False


# ---------------------------------------------------------------------------
# Precise Leonida place lookup (spoiler-free places.json)
# ---------------------------------------------------------------------------


def load_places(path: Path) -> list[tuple[str, int, float, float, float]]:
    if not path.is_file():
        return []
    try:
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(raw, list):
            return []
        out: list[tuple[str, int, float, float, float]] = []
        for item in raw:
            if isinstance(item, list) and len(item) >= 5:
                out.append((str(item[0]), int(item[1]), float(item[2]), float(item[3]), float(item[4])))
        return out
    except Exception:
        return []


PLACE_NAME_ALIASES: dict[str, str] = {
    "Jason's Keys House": "Jason's House",
}


def format_precise_place(place: str, region: str) -> str:
    clean = PLACE_NAME_ALIASES.get(place, place)
    # Turn "247 - Ocean Beach" into "247 in Ocean Beach"
    if " - " in clean:
        head, tail = clean.split(" - ", 1)
        return f"{head} in {tail}"
    if region and region.lower() not in clean.lower():
        return f"{clean} in {region}"
    return clean


_PLACE_GRID_CELL = 64.0
_PLACE_GRID_CACHE: tuple[int, int, dict[tuple[int, int], list[tuple[str, int, float, float, float]]]] = (0, 0, {})


def _get_place_grid(
    places: list[tuple[str, int, float, float, float]],
) -> dict[tuple[int, int], list[tuple[str, int, float, float, float]]]:
    global _PLACE_GRID_CACHE
    pid, plen = id(places), len(places)
    if _PLACE_GRID_CACHE[0] == pid and _PLACE_GRID_CACHE[1] == plen:
        return _PLACE_GRID_CACHE[2]
    grid: dict[tuple[int, int], list[tuple[str, int, float, float, float]]] = {}
    cell = _PLACE_GRID_CELL
    for entry in places:
        key = (int(entry[2] // cell), int(entry[3] // cell))
        bucket = grid.get(key)
        if bucket is None:
            grid[key] = [entry]
        else:
            bucket.append(entry)
    _PLACE_GRID_CACHE = (pid, plen, grid)
    return grid


def lookup_precise_place(
    places: list[tuple[str, int, float, float, float]],
    x: float,
    y: float,
    z: float,
    max_xy: float = 35.0,
    max_z: float = 16.0,
) -> Optional[str]:
    if not places:
        return None
    best_name: Optional[str] = None
    best_score = float("inf")
    max_xy_sq = max_xy * max_xy
    shop_xy_sq = 28.0 * 28.0
    if max_xy <= _PLACE_GRID_CELL and len(places) >= 32:
        grid = _get_place_grid(places)
        cx0 = int(x // _PLACE_GRID_CELL)
        cy0 = int(y // _PLACE_GRID_CELL)
        for ox in (-1, 0, 1):
            for oy in (-1, 0, 1):
                bucket = grid.get((cx0 + ox, cy0 + oy))
                if not bucket:
                    continue
                for name, tier, px, py, pz in bucket:
                    dx = x - px
                    dy = y - py
                    d2 = dx * dx + dy * dy
                    limit_sq = max_xy_sq if tier == 1 else shop_xy_sq
                    if d2 > limit_sq or abs(z - pz) > max_z:
                        continue
                    score = (d2 ** 0.5) + (tier - 1) * 6.0
                    if score < best_score:
                        best_score = score
                        best_name = name
        return best_name
    for name, tier, px, py, pz in places:
        dx = x - px
        dy = y - py
        d2 = dx * dx + dy * dy
        limit_sq = max_xy_sq if tier == 1 else shop_xy_sq
        if d2 > limit_sq:
            continue
        if abs(z - pz) > max_z:
            continue
        dist = d2 ** 0.5
        # Favor Tier 1 properties (safehouses) slightly, then Tier 2 shops/venues, then Tier 3 landmarks
        score = dist + (tier - 1) * 6.0
        if score < best_score:
            best_score = score
            best_name = name
    return best_name


# ---------------------------------------------------------------------------
# Presence builder
# ---------------------------------------------------------------------------


def load_vehicles(path: Path) -> dict[str, tuple[str, str, str]]:
    """Loads compact vehicles.json mapping 64-bit mm3_64 model hash -> (display_name, verb, real_name)."""
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(raw, dict):
            return {}
        out: dict[str, tuple[str, str, str]] = {}
        for k, v in raw.items():
            if isinstance(v, list) and len(v) >= 2:
                name = str(v[0]).strip()
                verb = str(v[1]).strip() or "Driving"
                real_name = str(v[2]).strip() if len(v) >= 3 and v[2] else ""
                key = str(k).strip().upper()
                if name and key:
                    out[key] = (name, verb, real_name)
        return out
    except Exception:
        return {}


# ---------------------------------------------------------------------------
# Community mod support: Real Car Logos (carswap.dll) & GTA6 Custom Radio
# ---------------------------------------------------------------------------

FICTIONAL_GTA_MAKES: frozenset[str] = frozenset({
    "albany", "annis", "benefactor", "bf", "bollokan", "bravado", "brute",
    "buckingham", "canis", "chariot", "cheval", "classique", "coil",
    "declasse", "dewbauchee", "dinka", "dundreary", "emperor", "enus",
    "fathom", "gallivanter", "grotti", "hijak", "hvy", "imponte", "invetero",
    "jobuilt", "karin", "kraken", "lampadati", "lcc", "maibatsu", "mammoth",
    "maxwell", "mtl", "nagasaki", "obey", "ocelot", "overflod", "pegassi",
    "penaud", "pfister", "principe", "progen", "rune", "schyster", "shitzu",
    "speedophile", "stanley", "truffade", "ubermacht", "vapid", "vulcar",
    "vysser", "weeny", "western", "willard", "zirconium", "cheburek",
    "pegasus", "mammoth", "valkyrie", "vom feuer", "hawk & little",
})

CUSTOM_RADIO_STATION_HASH = 0xF60CF1EA
REAL_CAR_NAMES_LABELS: dict[int, str] = {1: "Auto", 2: "Always On", 3: "Off"}

_MOD_DETECT_CACHE_LOCK = threading.Lock()
_MOD_DETECT_CACHE: dict[str, tuple[float, Optional[Path]]] = {}
_MOD_DETECT_TTL_SEC = 30.0


def _candidate_runner_roots(runner_dirs: Optional[list[Path]], vise_path: Optional[Path]) -> list[Path]:
    roots: list[Path] = []
    seen: set[str] = set()

    def _add(p: Optional[Path]) -> None:
        if p is None:
            return
        try:
            key = str(p)
        except Exception:
            return
        if key and key not in seen:
            seen.add(key)
            roots.append(p)

    for d in runner_dirs or []:
        _add(d)
        if d.parent != d:
            _add(d.parent)
    if vise_path is not None:
        # <root>/bin/scripts/.data/discord_rpc.json -> check bin/ and <root>/
        try:
            sd = vise_path.parent.parent  # scripts/
            _add(sd.parent)
            if sd.parent.parent != sd.parent:
                _add(sd.parent.parent)
        except Exception:
            pass
    return roots


def detect_real_car_logos_mod(
    runner_dirs: Optional[list[Path]] = None,
    vise_path: Optional[Path] = None,
    *,
    use_cache: bool = True,
) -> Optional[Path]:
    """Detect active Real Car Logos mod (mods/carswap.dll + at least one .carpatch or carswap.log)."""
    roots = _candidate_runner_roots(runner_dirs, vise_path)
    cache_key = "rcl|" + "|".join(str(r) for r in roots)
    now_m = time.monotonic()
    if use_cache:
        with _MOD_DETECT_CACHE_LOCK:
            hit = _MOD_DETECT_CACHE.get(cache_key)
            if hit is not None and (now_m - hit[0]) < _MOD_DETECT_TTL_SEC:
                return hit[1]
    found: Optional[Path] = None
    for root in roots:
        for sub in ("mods", "bin/mods"):
            dll = root / sub / "carswap.dll"
            if not dll.is_file():
                continue
            patch_dir = dll.parent / "carswap"
            has_patch = False
            try:
                if patch_dir.is_dir():
                    for child in patch_dir.iterdir():
                        low = child.name.lower()
                        if low.endswith(".carpatch") or low == "carswap.log":
                            has_patch = True
                            break
            except OSError:
                pass
            if has_patch:
                found = dll
                break
        if found is not None:
            break
    if use_cache:
        with _MOD_DETECT_CACHE_LOCK:
            if len(_MOD_DETECT_CACHE) > 32:
                _MOD_DETECT_CACHE.clear()
            _MOD_DETECT_CACHE[cache_key] = (now_m, found)
    return found


def detect_custom_radio_dir(
    runner_dirs: Optional[list[Path]] = None,
    vise_path: Optional[Path] = None,
    *,
    use_cache: bool = True,
) -> Optional[Path]:
    """Detect GTA6 Custom Radio data folder (plugins/gta6-custom-radio or Frontier script-host)."""
    roots = _candidate_runner_roots(runner_dirs, vise_path)
    cache_key = "cr|" + "|".join(str(r) for r in roots)
    now_m = time.monotonic()
    if use_cache:
        with _MOD_DETECT_CACHE_LOCK:
            hit = _MOD_DETECT_CACHE.get(cache_key)
            if hit is not None and (now_m - hit[0]) < _MOD_DETECT_TTL_SEC:
                return hit[1]
    found: Optional[Path] = None
    for root in roots:
        for sub in (
            Path("plugins") / "gta6-custom-radio",
            Path("bin") / "plugins" / "gta6-custom-radio",
            Path("bin") / "script-host" / "gta6-custom-radio",
            Path("script-host") / "gta6-custom-radio",
        ):
            cand = root / sub
            if not cand.is_dir():
                continue
            if (
                (cand / "radio.ini").is_file()
                or (cand / "radio.log").is_file()
                or (cand.parent / "gta6-custom-radio.asi").is_file()
            ):
                found = cand
                break
        if found is not None:
            break
    if use_cache:
        with _MOD_DETECT_CACHE_LOCK:
            if len(_MOD_DETECT_CACHE) > 32:
                _MOD_DETECT_CACHE.clear()
            _MOD_DETECT_CACHE[cache_key] = (now_m, found)
    return found


_DETECTED_MODS_CACHE: dict[str, tuple[float, tuple[str, ...]]] = {}


def _dir_has_named_entry(directory: Path, lower_names: set[str], *, want_dir: bool = False) -> Optional[Path]:
    """Return matching child Path if directory exists and contains an entry matching lower_names."""
    try:
        if not directory.is_dir():
            return None
        for child in directory.iterdir():
            if child.name.lower() in lower_names:
                if want_dir and child.is_dir():
                    return child
                if not want_dir and child.is_file():
                    return child
    except OSError:
        pass
    return None


def detect_4players_coop_mod(
    runner_dirs: Optional[list[Path]] = None,
    vise_path: Optional[Path] = None,
    matched_procs: Optional[set[str]] = None,
) -> bool:
    """Detect confirmed 4-Players Co-op (vyksav/4PlayersCoop) process or file markers."""
    if matched_procs:
        for proc in matched_procs:
            if _extract_basename(str(proc)) == "vodka-coop.exe":
                return True
    roots = _candidate_runner_roots(runner_dirs, vise_path)
    root_markers = {"vodka-coop.exe", "shvi_core.dll", "story_probe.asi", "coop-input.cfg", "play-coop.cmd"}
    sub_markers = {"shvi_core.dll", "story_probe.asi", "coop-input.cfg"}
    for root in roots:
        if _dir_has_named_entry(root, root_markers) is not None:
            return True
        for sub in ("bin", "plugins", "mods", "runtime/shvi"):
            if _dir_has_named_entry(root / sub, sub_markers) is not None:
                return True
        if _dir_has_named_entry(root / "bin", {"vodka-coop.exe", "play-coop.cmd"}) is not None:
            return True
        # Check runtime/shvi/coop.ini under root or root/bin
        for base in (root, root / "bin", root / "mods", root / "plugins"):
            if _dir_has_named_entry(base / "runtime" / "shvi", {"coop.ini"}) is not None:
                return True
        if root.name.lower() == "shvi" and root.parent.name.lower() == "runtime":
            if _dir_has_named_entry(root, {"coop.ini"}) is not None:
                return True
    return False


def detect_menyoo_dx12_mod(
    runner_dirs: Optional[list[Path]] = None,
    vise_path: Optional[Path] = None,
) -> Optional[Path]:
    """
    Detect confirmed Menyoo-DX12 markers (menyooConfig.ini, menyooStuff/menyooConfig.ini,
    menyooStuff/ directory, Install-Menyoo.cmd). Never triggers on bare dxgi.dll or version.dll.
    """
    roots = _candidate_runner_roots(runner_dirs, vise_path)
    for root in roots:
        for sub in ("", "bin", "mods", "plugins"):
            base = root / sub if sub else root
            if not base.is_dir():
                continue
            ms_dir = _dir_has_named_entry(base, {"menyoostuff"}, want_dir=True)
            if ms_dir is not None:
                cfg_hit = _dir_has_named_entry(ms_dir, {"menyooconfig.ini"})
                return cfg_hit if cfg_hit is not None else ms_dir
            file_hit = _dir_has_named_entry(base, {"menyooconfig.ini", "install-menyoo.cmd"})
            if file_hit is not None:
                return file_hit
    return None


def detect_kerosene_mod(
    runner_dirs: Optional[list[Path]] = None,
    vise_path: Optional[Path] = None,
) -> Optional[str]:
    """Detect confirmed Kerosene ('Kerosene') or standalone ViceHook ('ViceHook') markers."""
    roots = _candidate_runner_roots(runner_dirs, vise_path)
    subdirs = ("", "bin", "plugins", "mods", "scripts")
    found_vicehook = False
    for root in roots:
        for sub in subdirs:
            base = root / sub if sub else root
            if _dir_has_named_entry(base, {"kerosene.asi"}) is not None:
                return "Kerosene"
            if not found_vicehook and _dir_has_named_entry(base, {"vicehook.dll", "vicelua.asi"}) is not None:
                found_vicehook = True
    return "ViceHook" if found_vicehook else None


def detect_detected_mods(
    runner_dirs: Optional[list[Path]] = None,
    vise_path: Optional[Path] = None,
    matched_procs: Optional[set[str]] = None,
    *,
    use_cache: bool = True,
    display_cfg: Optional[dict[str, Any]] = None,
) -> list[str]:
    """Return cached (30s TTL) list of active confirmed mod labels; respects display.detect_mods."""
    if display_cfg is not None and not bool(display_cfg.get("detect_mods", True)):
        return []
    roots = _candidate_runner_roots(runner_dirs, vise_path)
    procs_key = ",".join(sorted(_extract_basename(str(p)) for p in (matched_procs or ()) if p))
    cache_key = "mods|" + "|".join(str(r) for r in roots) + "|" + procs_key
    now_m = time.monotonic()
    if use_cache:
        with _MOD_DETECT_CACHE_LOCK:
            hit = _DETECTED_MODS_CACHE.get(cache_key)
            if hit is not None and (now_m - hit[0]) < _MOD_DETECT_TTL_SEC:
                return list(hit[1])

    detected: list[str] = []
    if detect_4players_coop_mod(runner_dirs, vise_path, matched_procs=matched_procs):
        detected.append("4-Players Co-op")
    if detect_menyoo_dx12_mod(runner_dirs, vise_path) is not None:
        detected.append("Menyoo-DX12")
    ker = detect_kerosene_mod(runner_dirs, vise_path)
    if ker:
        detected.append(ker)
    if detect_real_car_logos_mod(runner_dirs, vise_path, use_cache=use_cache) is not None:
        detected.append("Real Car Logos")
    if detect_custom_radio_dir(runner_dirs, vise_path, use_cache=use_cache) is not None:
        detected.append("GTA6 Custom Radio")

    if use_cache:
        with _MOD_DETECT_CACHE_LOCK:
            if len(_DETECTED_MODS_CACHE) > 32:
                _DETECTED_MODS_CACHE.clear()
            _DETECTED_MODS_CACHE[cache_key] = (now_m, tuple(detected))
    return detected


def _combine_game_vehicle_name(make: str, model: str) -> str:
    """Combine GTA VI vehicle make & model text labels cleanly without duplication."""
    clean_model = " ".join(re.sub(r"~[^~]+~", " ", str(model or "")).split()).strip()
    clean_make = " ".join(re.sub(r"~[^~]+~", " ", str(make or "")).split()).strip()
    if not clean_model:
        return ""
    if clean_model.upper() in ("NULL", "CARNOTFOUND", "NONE"):
        return ""
    if clean_make.upper() in ("NULL", "NONE", "-"):
        clean_make = ""
    if not clean_make or clean_make.lower() in clean_model.lower():
        return clean_model[:56]
    m_yr = re.match(r"^('\d{2})\s+(.+)$", clean_model)
    if m_yr:
        return f"{m_yr.group(1)} {clean_make} {m_yr.group(2)}"[:56]
    return f"{clean_make} {clean_model}"[:56]


def _resolve_vehicle_display(
    vm_key: str,
    vehicles: Optional[dict[str, Any]],
    addon_name: str,
    addon_cat: str,
    raw_activity: str,
    game_name: str,
    game_make: str,
    real_car_names_mode: int,
    real_car_logos_installed: bool,
) -> tuple[str, str]:
    """Resolve vehicle display name & verb with Real Car Logos + live GXT2 support."""
    fictional = ""
    veh_verb = ""
    table_real = ""
    if vehicles and vm_key and vm_key in vehicles:
        entry = vehicles[vm_key]
        if isinstance(entry, (tuple, list)) and len(entry) >= 2:
            fictional = str(entry[0] or "").strip()
            veh_verb = str(entry[1] or "").strip()
            if len(entry) >= 3 and entry[2]:
                table_real = str(entry[2]).strip()

    live_combined = _combine_game_vehicle_name(game_make, game_name)
    make_low = " ".join(str(game_make or "").split()).strip().lower()
    live_is_real_make = bool(make_low and make_low not in ("null", "none", "-") and make_low not in FICTIONAL_GTA_MAKES)

    chosen = ""
    if real_car_names_mode == 3:
        # Fictional Only
        chosen = fictional
    elif real_car_names_mode == 2:
        # Always On (prefer real-world names even without carswap.dll)
        if live_combined and live_is_real_make:
            chosen = live_combined
        elif table_real:
            chosen = table_real
        elif live_combined and real_car_logos_installed and (not fictional or game_name.strip().lower() != fictional.lower()):
            chosen = live_combined
        else:
            chosen = fictional
    else:
        # Mode 1: Auto — activate real car names whenever Real Car Logos or a live non-fictional make is detected
        if live_combined and live_is_real_make:
            chosen = live_combined
        elif real_car_logos_installed:
            if live_combined and (table_real or (fictional and game_name.strip().lower() != fictional.lower())):
                chosen = live_combined
            elif table_real:
                chosen = table_real
            else:
                chosen = fictional
        else:
            chosen = fictional

    if not chosen and addon_name:
        chosen = addon_name
        cat_low = addon_cat.lower()
        if any(k in cat_low for k in ("boat", "water", "marine", "yacht", "sub")):
            veh_verb = "Boating"
        elif any(k in cat_low for k in ("heli", "plane", "air", "jet", "aircraft")):
            veh_verb = "Flying"
        elif any(k in cat_low for k in ("moto", "atv", "quad")) or cat_low in ("bike", "bikes"):
            veh_verb = "Riding"
        elif any(k in cat_low for k in ("bicycle", "bmx")) or cat_low in ("cycle", "cycles"):
            veh_verb = "Cycling"
        elif "bike" in cat_low:
            veh_verb = "Riding"
        else:
            veh_verb = raw_activity if raw_activity in ("Driving", "Boating", "Flying", "Riding", "Cycling") else "Driving"
    elif not chosen and live_combined:
        chosen = live_combined
        if not veh_verb:
            veh_verb = raw_activity if raw_activity in ("Driving", "Boating", "Flying", "Riding", "Cycling") else "Driving"

    # Live native aircraft / watercraft / bicycle classification from VISE always wins over a generic Driving fallback
    if raw_activity in ("Flying", "Boating", "Cycling") and veh_verb in ("", "Driving"):
        veh_verb = raw_activity

    return chosen, veh_verb


def _clean_custom_radio_fields(
    raw_station: str,
    raw_title: str,
    raw_artist: str,
    ini_station_name: str = "",
    radio_hash: int = 0,
) -> tuple[str, str, str]:
    """Normalize Custom Radio station name, song title, artist, and station-group lines."""
    station = " ".join(re.sub(r"~n~", " | ", str(raw_station or "")).split()).strip()
    title = " ".join(str(raw_title or "").split()).strip()
    artist = " ".join(str(raw_artist or "").split()).strip()

    # If wheel_text was customized (e.g. "{station} | {song}"), keep only the station prefix
    if " | " in station:
        station = station.split(" | ", 1)[0].strip()
    if radio_hash == CUSTOM_RADIO_STATION_HASH and ini_station_name:
        if not station or station.lower() == "custom" or (title and title.lower() in station.lower()):
            station = ini_station_name

    # Handle Custom Radio station groups: title = "Station (1 of 3)", artist = "Artist - Track"
    m_grp = re.match(r"^(.+?)\s*\(\d+\s+of\s+\d+\)$", title)
    if m_grp:
        grp_station = m_grp.group(1).strip()
        if grp_station:
            station = grp_station
        if artist and " - " in artist:
            g_art, g_title = artist.split(" - ", 1)
            artist, title = g_art.strip(), g_title.strip()
        elif artist:
            title, artist = artist, ""
        else:
            title = ""

    # Fallback: if title is "Artist - Song" and artist is blank, split cleanly
    if title and not artist and " - " in title:
        p_art, p_title = title.split(" - ", 1)
        if p_art.strip() and p_title.strip():
            artist, title = p_art.strip(), p_title.strip()

    return station[:48], title[:80], artist[:80]


def read_audio_duration_sec(path: Path) -> float:
    """Zero-dependency audio duration reader for WAV, FLAC, OGG (Vorbis/Opus), M4A/MP4, and MP3."""
    try:
        size = path.stat().st_size
    except OSError:
        return 0.0
    if size < 32:
        return 0.0
    ext = path.suffix.lower()
    try:
        with path.open("rb") as f:
            head = f.read(64)
            # 1. WAV (RIFF/WAVE)
            if head[:4] == b"RIFF" and head[8:12] == b"WAVE":
                f.seek(12)
                byte_rate = 0
                data_size = 0
                while True:
                    ch = f.read(8)
                    if len(ch) < 8:
                        break
                    cid, csz = ch[:4], struct.unpack("<I", ch[4:8])[0]
                    if cid == b"fmt " and csz >= 16:
                        fmt = f.read(16)
                        if len(fmt) >= 12:
                            byte_rate = struct.unpack("<I", fmt[8:12])[0]
                        skip = max(0, csz - 16) + (csz & 1)
                        if skip > 0:
                            f.seek(skip, os.SEEK_CUR)
                    elif cid == b"data":
                        data_size = csz
                        break
                    else:
                        f.seek(csz + (csz & 1), os.SEEK_CUR)
                if byte_rate > 0 and data_size > 0:
                    return float(data_size) / float(byte_rate)
                return 0.0

            # 2. FLAC (fLaC + STREAMINFO)
            if head[:4] == b"fLaC" and len(head) >= 42:
                if (head[4] & 0x7F) == 0:
                    blk_len = int.from_bytes(head[5:8], "big")
                    if blk_len >= 18:
                        # STREAMINFO bytes 10..17 hold sample_rate (20b), ch (3b), bps (5b), total_samples (36b)
                        raw8 = int.from_bytes(head[18:26], "big")
                        sample_rate = (raw8 >> 44) & 0xFFFFF
                        total_samples = raw8 & 0xFFFFFFFFF
                        if sample_rate > 0 and total_samples > 0:
                            return float(total_samples) / float(sample_rate)
                return 0.0

            # 3. OGG (Vorbis / Opus)
            if head[:4] == b"OggS":
                f.seek(0)
                first_chunk = f.read(min(size, 4096))
                sample_rate = 0
                v_idx = first_chunk.find(b"\x01vorbis")
                if v_idx != -1 and v_idx + 16 <= len(first_chunk):
                    sample_rate = struct.unpack("<I", first_chunk[v_idx + 12 : v_idx + 16])[0]
                elif b"OpusHead" in first_chunk:
                    sample_rate = 48000
                if sample_rate > 0:
                    tail_len = min(size, 65536)
                    f.seek(size - tail_len)
                    tail = f.read(tail_len)
                    pos = tail.rfind(b"OggS")
                    while pos != -1:
                        if pos + 14 <= len(tail):
                            granule = struct.unpack("<q", tail[pos + 6 : pos + 14])[0]
                            if granule > 0:
                                return float(granule) / float(sample_rate)
                        pos = tail.rfind(b"OggS", 0, pos)
                return 0.0

            # 4. M4A / MP4 (ftyp + moov -> mvhd)
            if len(head) >= 12 and head[4:8] == b"ftyp":
                f.seek(0)
                offset = 0
                while offset + 8 <= size:
                    f.seek(offset)
                    ah = f.read(8)
                    if len(ah) < 8:
                        break
                    asz, atype = struct.unpack(">I4s", ah)
                    hdr_len = 8
                    if asz == 1:
                        ext_sz = f.read(8)
                        if len(ext_sz) < 8:
                            break
                        asz = struct.unpack(">Q", ext_sz)[0]
                        hdr_len = 16
                    elif asz == 0:
                        asz = size - offset
                    if asz < hdr_len:
                        break
                    if atype == b"moov":
                        # Scan direct children of moov for mvhd
                        child_off = offset + hdr_len
                        moov_end = min(size, offset + asz)
                        while child_off + 8 <= moov_end:
                            f.seek(child_off)
                            ch = f.read(8)
                            if len(ch) < 8:
                                break
                            csz, ctype = struct.unpack(">I4s", ch)
                            chdr = 8
                            if csz == 1:
                                esz = f.read(8)
                                if len(esz) < 8:
                                    break
                                csz = struct.unpack(">Q", esz)[0]
                                chdr = 16
                            elif csz == 0:
                                csz = moov_end - child_off
                            if csz < chdr:
                                break
                            if ctype == b"mvhd":
                                body = f.read(min(32, csz - chdr))
                                if len(body) >= 20 and body[0] == 0:
                                    ts, dur = struct.unpack(">II", body[12:20])
                                    if ts > 0 and dur > 0:
                                        return float(dur) / float(ts)
                                elif len(body) >= 32 and body[0] == 1:
                                    ts, dur = struct.unpack(">IQ", body[20:32])
                                    if ts > 0 and dur > 0:
                                        return float(dur) / float(ts)
                                return 0.0
                            child_off += csz
                        break
                    offset += asz
                return 0.0

            # 5. MP3 (ID3v2 skip + Xing/Info/VBRI VBR or CBR frame header)
            if ext == ".mp3" or head[:3] == b"ID3" or (head[0] == 0xFF and (head[1] & 0xE0) == 0xE0):
                audio_start = 0
                if head[:3] == b"ID3" and len(head) >= 10:
                    tag_sz = (
                        ((head[6] & 0x7F) << 21)
                        | ((head[7] & 0x7F) << 14)
                        | ((head[8] & 0x7F) << 7)
                        | (head[9] & 0x7F)
                    )
                    audio_start = 10 + tag_sz + (10 if (head[5] & 0x10) else 0)
                f.seek(min(audio_start, size))
                scan = f.read(min(16384, max(0, size - audio_start)))
                sr_tbl = {
                    3: (44100, 48000, 32000),  # MPEG1
                    2: (22050, 24000, 16000),  # MPEG2
                    0: (11025, 12000, 8000),   # MPEG2.5
                }
                br_v1_l3 = (0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 0)
                br_v2_l3 = (0, 8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160, 0)
                for i in range(max(0, len(scan) - 4)):
                    b0, b1, b2, b3 = scan[i], scan[i + 1], scan[i + 2], scan[i + 3]
                    if b0 != 0xFF or (b1 & 0xE0) != 0xE0:
                        continue
                    ver = (b1 >> 3) & 0x03
                    layer = (b1 >> 1) & 0x03
                    br_idx = (b2 >> 4) & 0x0F
                    sr_idx = (b2 >> 2) & 0x03
                    if ver == 1 or layer != 1 or br_idx in (0, 15) or sr_idx == 3:
                        continue
                    sr = sr_tbl[ver][sr_idx]
                    br = (br_v1_l3[br_idx] if ver == 3 else br_v2_l3[br_idx]) * 1000
                    if sr <= 0 or br <= 0:
                        continue
                    spf = 1152 if ver == 3 else 576
                    # Check Xing / Info VBR header
                    ch_mode = (b3 >> 6) & 0x03
                    side = (17 if ch_mode == 3 else 32) if ver == 3 else (9 if ch_mode == 3 else 17)
                    x_off = i + 4 + side
                    if x_off + 12 <= len(scan) and scan[x_off : x_off + 4] in (b"Xing", b"Info"):
                        flags = struct.unpack(">I", scan[x_off + 4 : x_off + 8])[0]
                        if flags & 0x01:
                            frames = struct.unpack(">I", scan[x_off + 8 : x_off + 12])[0]
                            if frames > 0:
                                return (float(frames) * float(spf)) / float(sr)
                    # Check VBRI header (always 32 bytes after 4-byte frame header)
                    v_off = i + 36
                    if v_off + 18 <= len(scan) and scan[v_off : v_off + 4] == b"VBRI":
                        frames = struct.unpack(">I", scan[v_off + 14 : v_off + 18])[0]
                        if frames > 0:
                            return (float(frames) * float(spf)) / float(sr)
                    # CBR estimate
                    audio_bytes = max(0, size - (audio_start + i))
                    if size >= 128:
                        f.seek(size - 128)
                        if f.read(3) == b"TAG":
                            audio_bytes = max(0, audio_bytes - 128)
                    return (float(audio_bytes) * 8.0) / float(br)
    except (OSError, struct.error, ValueError):
        return 0.0
    return 0.0


_WINDOWS_SMTC_PS_SCRIPT = r"""
$ErrorActionPreference = 'SilentlyContinue'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager,Windows.Media.Control,ContentType=WindowsRuntime]
$null = [Windows.Media.Control.GlobalSystemMediaTransportControlsSessionMediaProperties,Windows.Media.Control,ContentType=WindowsRuntime]
$asTaskGeneric = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' })[0]
function Await-WinRT($op, $resultType) {
    if ($null -eq $op -or $null -eq $asTaskGeneric) { return $null }
    $t = $asTaskGeneric.MakeGenericMethod($resultType).Invoke($null, @($op))
    $t.Wait(1500) | Out-Null
    if ($t.IsCompleted -and -not $t.IsFaulted) { return $t.Result }
    return $null
}
$mgr = Await-WinRT ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager]::RequestAsync()) ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionManager])
if ($null -eq $mgr) { exit 1 }
while ($true) {
    $line = [Console]::In.ReadLine()
    if ($null -eq $line -or $line -eq 'QUIT') { break }
    $items = @()
    $nowUtc = [DateTimeOffset]::UtcNow
    try {
        foreach ($s in $mgr.GetSessions()) {
            try {
                $props = Await-WinRT ($s.TryGetMediaPropertiesAsync()) ([Windows.Media.Control.GlobalSystemMediaTransportControlsSessionMediaProperties])
                if ($null -eq $props -or [string]::IsNullOrWhiteSpace($props.Title)) { continue }
                $tl = $s.GetTimelineProperties()
                $pb = $s.GetPlaybackInfo()
                $playing = ($null -ne $pb -and [int]$pb.PlaybackStatus -eq 4)
                $dur = 0.0
                $pos = 0.0
                if ($null -ne $tl) {
                    $dur = [double]$tl.EndTime.TotalSeconds - [double]$tl.StartTime.TotalSeconds
                    if ($dur -lt 0) { $dur = [double]$tl.EndTime.TotalSeconds }
                    $pos = [double]$tl.Position.TotalSeconds - [double]$tl.StartTime.TotalSeconds
                    if ($pos -lt 0) { $pos = [double]$tl.Position.TotalSeconds }
                    if ($playing -and $tl.LastUpdatedTime.Year -gt 2000) {
                        $delta = ($nowUtc - $tl.LastUpdatedTime).TotalSeconds
                        if ($delta -gt 0 -and $delta -lt 7200) { $pos += $delta }
                    }
                    if ($dur -gt 0 -and $pos -gt $dur) { $pos = $dur }
                }
                $items += [pscustomobject]@{
                    title = [string]$props.Title
                    artist = [string]$props.Artist
                    pos_s = [math]::Round($pos, 2)
                    dur_s = [math]::Round($dur, 2)
                    playing = $playing
                }
            } catch {}
        }
    } catch {}
    $out = @{ sessions = $items } | ConvertTo-Json -Compress -Depth 4
    [Console]::Out.WriteLine($out)
    [Console]::Out.Flush()
}
""".strip()


class _OSMediaSessionPoller:
    """Lazy, low-overhead background poller for Windows SMTC / Linux MPRIS media timeline."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._sessions: list[dict[str, Any]] = []
        self._updated_at: float = 0.0
        self._last_needed_at: float = 0.0
        self._stop_evt = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._ps_proc: Optional[subprocess.Popen[str]] = None

    def touch(self) -> None:
        """Mark media session polling as actively needed (auto-starts worker lazily)."""
        now_m = time.monotonic()
        with self._lock:
            self._last_needed_at = now_m
            if self._thread is None or not self._thread.is_alive():
                self._stop_evt.clear()
                self._thread = threading.Thread(target=self._run, daemon=True)
                self._thread.start()

    def stop(self) -> None:
        self._stop_evt.set()
        self._close_ps()

    def _close_ps(self) -> None:
        proc = self._ps_proc
        self._ps_proc = None
        if proc is None:
            return
        try:
            if proc.stdin:
                proc.stdin.write("QUIT\n")
                proc.stdin.flush()
                proc.stdin.close()
        except Exception:
            pass
        try:
            proc.terminate()
            proc.wait(timeout=1.5)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass

    def _poll_windows(self) -> list[dict[str, Any]]:
        if self._ps_proc is None or self._ps_proc.poll() is not None:
            self._close_ps()
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            ps_exe = shutil.which("powershell.exe") or shutil.which("powershell")
            if not ps_exe:
                return []
            try:
                self._ps_proc = subprocess.Popen(
                    [ps_exe, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", _WINDOWS_SMTC_PS_SCRIPT],
                    stdin=subprocess.PIPE,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    creationflags=flags,
                )
            except OSError:
                self._ps_proc = None
                return []
        proc = self._ps_proc
        if proc is None or proc.stdin is None or proc.stdout is None:
            return []
        try:
            proc.stdin.write("POLL\n")
            proc.stdin.flush()
            line = proc.stdout.readline()
            if not line:
                self._close_ps()
                return []
            raw = json.loads(line.strip())
            sess = raw.get("sessions") if isinstance(raw, dict) else []
            if isinstance(sess, dict):
                sess = [sess]
            return [s for s in (sess or []) if isinstance(s, dict)]
        except Exception:
            self._close_ps()
            return []

    def _poll_linux(self) -> list[dict[str, Any]]:
        pctl = shutil.which("playerctl")
        if pctl:
            try:
                res = subprocess.run(
                    [pctl, "--all-players", "metadata", "--format", "{{status}}\t{{title}}\t{{artist}}\t{{position}}\t{{mpris:length}}"],
                    capture_output=True,
                    text=True,
                    timeout=1.5,
                    check=False,
                )
                out: list[dict[str, Any]] = []
                for line in (res.stdout or "").splitlines():
                    parts = line.split("\t")
                    if len(parts) < 5:
                        continue
                    status, title, artist, pos_raw, dur_raw = parts[:5]
                    if not title.strip():
                        continue
                    try:
                        pos_s = float(pos_raw) / 1_000_000.0 if pos_raw.strip() else 0.0
                    except ValueError:
                        pos_s = 0.0
                    try:
                        dur_s = float(dur_raw) / 1_000_000.0 if dur_raw.strip() else 0.0
                    except ValueError:
                        dur_s = 0.0
                    out.append({
                        "title": title.strip(),
                        "artist": artist.strip(),
                        "pos_s": max(0.0, pos_s),
                        "dur_s": max(0.0, dur_s),
                        "playing": status.strip().lower() == "playing",
                    })
                return out
            except (OSError, subprocess.SubprocessError):
                return []
        gdbus = shutil.which("gdbus")
        if gdbus:
            try:
                ls = subprocess.run(
                    [gdbus, "call", "--session", "--dest", "org.freedesktop.DBus",
                     "--object-path", "/org/freedesktop/DBus", "--method", "org.freedesktop.DBus.ListNames"],
                    capture_output=True, text=True, timeout=1.5, check=False,
                )
                players = re.findall(r"org\.mpris\.MediaPlayer2\.[A-Za-z0-9_.-]+", ls.stdout or "")
                out = []
                for bus in players[:6]:
                    res = subprocess.run(
                        [gdbus, "call", "--session", "--dest", bus,
                         "--object-path", "/org/mpris/MediaPlayer2",
                         "--method", "org.freedesktop.DBus.Properties.GetAll",
                         "org.mpris.MediaPlayer2.Player"],
                        capture_output=True, text=True, timeout=1.5, check=False,
                    )
                    txt = res.stdout or ""
                    m_t = re.search(r"'xesam:title':\s*<'([^']+)'>", txt)
                    if not m_t:
                        continue
                    m_a = re.search(r"'xesam:artist':\s*<\[(?:'([^']+)')", txt)
                    m_l = re.search(r"'mpris:length':\s*<(?:int64|uint64)?\s*(\d+)>", txt)
                    m_p = re.search(r"'Position':\s*<(?:int64)?\s*(\d+)>", txt)
                    m_s = re.search(r"'PlaybackStatus':\s*<'([^']+)'>", txt)
                    dur_s = float(m_l.group(1)) / 1_000_000.0 if m_l else 0.0
                    pos_s = float(m_p.group(1)) / 1_000_000.0 if m_p else 0.0
                    playing = (m_s.group(1).lower() == "playing") if m_s else True
                    out.append({
                        "title": m_t.group(1).strip(),
                        "artist": m_a.group(1).strip() if m_a else "",
                        "pos_s": max(0.0, pos_s),
                        "dur_s": max(0.0, dur_s),
                        "playing": playing,
                    })
                return out
            except (OSError, subprocess.SubprocessError):
                return []
        return []

    def _run(self) -> None:
        try:
            while not self._stop_evt.is_set():
                with self._lock:
                    idle_s = time.monotonic() - self._last_needed_at
                if idle_s > 30.0:
                    break
                sessions = self._poll_windows() if sys.platform == "win32" else self._poll_linux()
                now_t = time.time()
                with self._lock:
                    self._sessions = sessions
                    self._updated_at = now_t
                self._stop_evt.wait(2.0)
        finally:
            self._close_ps()

    def match_session(self, title: str, artist: str) -> Optional[tuple[float, float, bool]]:
        """Return (live_pos_s, dur_s, is_playing) if an OS media session matches (title, artist)."""
        if not title:
            return None
        now_t = time.time()
        with self._lock:
            if not self._sessions or (now_t - self._updated_at) > 15.0:
                return None
            snap = list(self._sessions)
            age_s = max(0.0, now_t - self._updated_at)
        best: Optional[tuple[int, float, float, bool]] = None
        for s in snap:
            st = str(s.get("title") or "").strip()
            sa = str(s.get("artist") or "").strip()
            sc = _score_cover_candidate(title, artist, st, sa)
            if sc < 3:
                continue
            try:
                dur_s = float(s.get("dur_s") or 0.0)
                pos_s = float(s.get("pos_s") or 0.0)
            except (TypeError, ValueError):
                continue
            playing = bool(s.get("playing", True))
            if playing and age_s > 0.0:
                pos_s += age_s
            if dur_s > 0.0:
                pos_s = min(pos_s, dur_s)
            if best is None or sc > best[0]:
                best = (sc, max(0.0, pos_s), max(0.0, dur_s), playing)
        if best is None:
            return None
        return best[1], best[2], best[3]


class CustomRadioCompanion:
    """Companion reader & 4-tier progress bar resolver for GTA6 Custom Radio."""

    _AUDIO_EXTS = frozenset({".mp3", ".flac", ".wav", ".ogg", ".opus", ".m4a", ".mp4", ".aac"})

    def __init__(self, *, enable_os_media: bool = True) -> None:
        self._enable_os_media = enable_os_media
        self._os_poller = _OSMediaSessionPoller() if enable_os_media else None
        self._radio_dir: Optional[Path] = None
        self._ini_cache: tuple[Optional[Path], float, str] = (None, -1.0, "")
        self._state_cache: tuple[Optional[Path], float, str, float] = (None, -1.0, "", 0.0)
        self._log_cache: tuple[Optional[Path], int, str, str, str, float] = (None, -1, "", "", "", 0.0)
        self._audio_index_dir: Optional[Path] = None
        self._audio_index_at: float = 0.0
        self._audio_files: dict[str, Path] = {}
        self._dur_by_path: dict[str, float] = {}
        self._anchor_key: Optional[tuple[str, str, str]] = None
        self._anchor_started_at: float = 0.0
        self._saw_live_luau_title: bool = False

    def stop(self) -> None:
        if self._os_poller is not None:
            self._os_poller.stop()

    def set_radio_dir(self, radio_dir: Optional[Path]) -> None:
        self._radio_dir = radio_dir

    @property
    def radio_dir(self) -> Optional[Path]:
        return self._radio_dir

    def _read_ini_station_name(self) -> str:
        if self._radio_dir is None:
            return ""
        ini = self._radio_dir / "radio.ini"
        try:
            mt = ini.stat().st_mtime
        except OSError:
            return ""
        if self._ini_cache[0] == ini and self._ini_cache[1] == mt:
            return self._ini_cache[2]
        name = ""
        try:
            for line in ini.read_text(encoding="utf-8-sig", errors="ignore").splitlines():
                s = line.strip()
                if not s or s.startswith(";") or s.startswith("#") or "=" not in s:
                    continue
                k, v = s.split("=", 1)
                if k.strip().lower() == "station_name":
                    name = v.split(";", 1)[0].strip().strip('"')
                    break
        except OSError:
            pass
        self._ini_cache = (ini, mt, name)
        return name

    def _read_state_resume(self) -> tuple[str, float, float]:
        """Read (resume_song, resume_pos_s, file_mtime) from state.ini when remember_position=1."""
        if self._radio_dir is None:
            return "", 0.0, 0.0
        st = self._radio_dir / "state.ini"
        try:
            mt = st.stat().st_mtime
        except OSError:
            return "", 0.0, 0.0
        if self._state_cache[0] == st and self._state_cache[1] == mt:
            return self._state_cache[2], self._state_cache[3], mt
        rsong = ""
        rpos = 0.0
        try:
            for line in st.read_text(encoding="utf-8-sig", errors="ignore").splitlines():
                s = line.strip()
                if not s or s.startswith(";") or "=" not in s:
                    continue
                k, v = s.split("=", 1)
                kl = k.strip().lower()
                if kl == "resume_song":
                    rsong = v.strip()
                elif kl == "resume_pos":
                    try:
                        rpos = max(0.0, float(v.strip()))
                    except ValueError:
                        rpos = 0.0
        except OSError:
            pass
        self._state_cache = (st, mt, rsong, rpos)
        return rsong, rpos, mt

    def _read_log_last_card(self) -> tuple[str, str, str, float]:
        """Tail radio.log for the newest 'card: [Station] Title - Artist (...)' entry."""
        if self._radio_dir is None:
            return "", "", "", 0.0
        lg = self._radio_dir / "radio.log"
        try:
            st = lg.stat()
            fsize, mt = st.st_size, st.st_mtime
        except OSError:
            return "", "", "", 0.0
        if self._log_cache[0] == lg and self._log_cache[1] == fsize:
            return self._log_cache[2], self._log_cache[3], self._log_cache[4], self._log_cache[5]
        c_station, c_title, c_artist = "", "", ""
        try:
            with lg.open("rb") as f:
                if fsize > 16384:
                    f.seek(fsize - 16384)
                chunk = f.read().decode("utf-8", errors="ignore")
            for line in reversed(chunk.splitlines()):
                m = re.search(r"card:\s*\[([^\]]+)\]\s*(.+?)\s*\([^)]*\)\s*$", line)
                if not m:
                    continue
                c_station = m.group(1).strip()
                body = m.group(2).strip()
                if " - " in body:
                    t_part, a_part = body.split(" - ", 1)
                    c_title, c_artist = t_part.strip(), a_part.strip()
                else:
                    c_title, c_artist = body, ""
                break
        except OSError:
            pass
        self._log_cache = (lg, fsize, c_station, c_title, c_artist, mt)
        return c_station, c_title, c_artist, mt

    def _refresh_audio_index(self) -> None:
        if self._radio_dir is None:
            return
        now_m = time.monotonic()
        if self._audio_index_dir == self._radio_dir and (now_m - self._audio_index_at) < 60.0:
            return
        self._audio_index_dir = self._radio_dir
        self._audio_index_at = now_m
        idx: dict[str, Path] = {}
        for sub in ("music", "stations", "cache"):
            base = self._radio_dir / sub
            if not base.is_dir():
                continue
            try:
                count = 0
                for root, _dirs, files in os.walk(base):
                    for fn in files:
                        p = Path(root) / fn
                        if p.suffix.lower() not in self._AUDIO_EXTS:
                            continue
                        norm_stem = re.sub(r"[^a-z0-9]+", " ", p.stem.lower()).strip()
                        if norm_stem and norm_stem not in idx:
                            idx[norm_stem] = p
                        count += 1
                        if count >= 4000:
                            break
                    if count >= 4000:
                        break
            except OSError:
                continue
        self._audio_files = idx

    def _lookup_local_duration(self, title: str, artist: str, resume_song: str = "") -> float:
        if self._radio_dir is None:
            return 0.0
        # Direct resume_song file path match first (exact!)
        if resume_song:
            rp = Path(resume_song)
            if rp.is_file():
                key = str(rp)
                if key not in self._dur_by_path:
                    self._dur_by_path[key] = read_audio_duration_sec(rp)
                if self._dur_by_path[key] > 5.0:
                    return self._dur_by_path[key]
        self._refresh_audio_index()
        if not self._audio_files:
            return 0.0
        want_tokens = _normalize_track_tokens(f"{artist} {title}")
        title_tokens = _normalize_track_tokens(title)
        if not title_tokens:
            return 0.0
        best_path: Optional[Path] = None
        best_score = -9999
        for stem_norm, fpath in self._audio_files.items():
            stoks = {t for t in stem_norm.split() if len(t) >= 2}
            if not stoks or not title_tokens.issubset(stoks):
                continue
            sc = len(title_tokens) * 10 + len(want_tokens & stoks) * 6 - abs(len(stoks) - len(want_tokens))
            if sc > best_score:
                best_score = sc
                best_path = fpath
        if best_path is None:
            return 0.0
        key = str(best_path)
        if key not in self._dur_by_path:
            self._dur_by_path[key] = read_audio_duration_sec(best_path)
        return self._dur_by_path[key]

    def resolve(
        self,
        raw_station: str,
        raw_title: str,
        raw_artist: str,
        *,
        radio_hash: int = 0,
        in_vehicle: bool = True,
        allow_fetch: bool = True,
        now_epoch: Optional[float] = None,
    ) -> tuple[str, str, str, float, float, bool]:
        """Resolve (station, title, artist, pos_s, dur_s, is_playing) for Custom Radio."""
        now_t = time.time() if now_epoch is None else now_epoch
        ini_station = self._read_ini_station_name()
        station, title, artist = _clean_custom_radio_fields(
            raw_station, raw_title, raw_artist, ini_station_name=ini_station, radio_hash=radio_hash
        )
        if title:
            self._saw_live_luau_title = True

        # Fallback to radio.log 'card:' line only when live Luau text isn't available
        # (custom_text=0, older VISE without VISE::_GET_TEXT_LABEL, or on-foot portable speaker
        # where song_hook is intentionally not queried). Never resurrect a stale log song during
        # an in-car ad break or empty station once live Luau titles are confirmed working.
        if not title and (not self._saw_live_luau_title or not in_vehicle):
            l_st, l_t, l_a, l_mt = self._read_log_last_card()
            if l_t and (now_t - l_mt) < 600.0:
                title, artist = l_t[:80], l_a[:80]
                if l_st and (not station or station.lower() == "custom"):
                    station = l_st[:48]

        if not title:
            self._anchor_key = None
            return station, "", "", 0.0, 0.0, True

        # Update song-change anchor clock
        akey = (title.lower(), artist.lower(), station.lower())
        if self._anchor_key != akey:
            self._anchor_key = akey
            self._anchor_started_at = now_t

        # Tier 1: Live OS media session (Windows SMTC / Linux MPRIS — Spotify, Apple Music, TIDAL, browser)
        if self._os_poller is not None:
            self._os_poller.touch()
            smtc = self._os_poller.match_session(title, artist)
            if smtc is not None:
                s_pos, s_dur, s_playing = smtc
                if s_dur > 5.0:
                    return station, title, artist, s_pos, s_dur, s_playing

        # Tier 2: state.ini (remember_position=1) live position sync
        r_song, r_pos, r_mt = self._read_state_resume()
        state_pos: Optional[float] = None
        if r_song and r_mt > 0.0 and (now_t - r_mt) < 180.0:
            rtoks = _normalize_track_tokens(Path(r_song).stem if ("\\" in r_song or "/" in r_song) else r_song)
            ttoks = _normalize_track_tokens(title)
            if ttoks and ttoks.issubset(rtoks):
                state_pos = max(0.0, r_pos + max(0.0, now_t - r_mt))

        # Tier 3: Local audio file duration (music/, stations/, cache/)
        dur_s = self._lookup_local_duration(title, artist, resume_song=r_song if state_pos is not None else "")

        # Tier 4: iTunes / Deezer duration (shared cache with album cover art — zero extra requests!)
        if dur_s <= 5.0:
            _, meta_dur = get_song_meta(title, artist, allow_fetch=allow_fetch)
            if meta_dur > 5.0:
                dur_s = meta_dur

        if dur_s > 5.0:
            pos_s = state_pos if state_pos is not None else max(0.0, now_t - self._anchor_started_at)
            if pos_s <= dur_s + 5.0:
                return station, title, artist, min(pos_s, dur_s), dur_s, True
            return station, title, artist, 0.0, 0.0, True

        return station, title, artist, 0.0, 0.0, True


def load_map_regions(path: Path) -> list[tuple[str, int, str, tuple[float, float, float, float], list[tuple[float, float]]]]:
    """Loads compact map_regions.json: [(display_name, prio, postcard_key, bbox, polygon), ...]."""
    if not path.is_file():
        return []
    try:
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(raw, list):
            return []
        out: list[tuple[str, int, str, tuple[float, float, float, float], list[tuple[float, float]]]] = []
        for item in raw:
            if not isinstance(item, list) or len(item) < 5:
                continue
            name = str(item[0]).strip()
            prio = int(item[1])
            postcard = str(item[2]).strip()
            b = item[3]
            pts_raw = item[4]
            if not name or not isinstance(b, list) or len(b) < 4 or not isinstance(pts_raw, list) or len(pts_raw) < 3:
                continue
            bbox = (float(b[0]), float(b[1]), float(b[2]), float(b[3]))
            pts = [(float(p[0]), float(p[1])) for p in pts_raw if isinstance(p, list) and len(p) >= 2]
            if len(pts) >= 3:
                out.append((name, prio, postcard, bbox, pts))
        return out
    except Exception:
        return []


def _point_in_polygon(x: float, y: float, poly: list[tuple[float, float]]) -> bool:
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def lookup_map_region(
    map_regions: Optional[list[tuple[str, int, str, tuple[float, float, float, float], list[tuple[float, float]]]]],
    x: float,
    y: float,
) -> Optional[tuple[str, str]]:
    """Returns (official_region_name, postcard_key) for world coordinates (x, y), or None."""
    if not map_regions:
        return None
    for name, _prio, postcard, (min_x, max_x, min_y, max_y), poly in map_regions:
        if min_x <= x <= max_x and min_y <= y <= max_y:
            if _point_in_polygon(x, y, poly):
                return name, postcard
    return None


def _is_gun_store_place(place: str) -> bool:
    low = place.lower()
    return any(
        k in low
        for k in (
            "gun store",
            "gun supply",
            "guns aplenty",
            "guns & ammo",
            "tequesta guns",
            "tactical outlet guns",
            "ammu-nation",
            "firearms",
            "hunting supplies",
            "richardson hunting",
            "pawn & gun",
            "gun & pawn",
        )
    )


def _is_clothing_store_place(place: str) -> bool:
    low = place.lower()
    return any(
        k in low
        for k in (
            "clothes store",
            "clothing",
            "boutique",
            "suburban",
            "swimwear",
            "island wear",
            "shoe store",
            "we have shoes",
        )
    )


def _is_garage_place(place: str) -> bool:
    return "garage" in place.lower()


def _is_mod_shop_place(place: str) -> bool:
    low = place.lower()
    if "food store" in low or low.endswith(" gas"):
        return False
    return any(
        k in low
        for k in (
            "pay 'n' spray",
            "mod shop",
            "customs",
            "auto care",
            "autocare",
            "auto repair",
            "auto shop",
        )
    )


def _is_car_wash_place(place: str) -> bool:
    return "car wash" in place.lower()


def _indefinite_article(name: str) -> str:
    """Return grammatically natural English indefinite article ('a' or 'an') for vehicle names."""
    s = name.strip()
    if not s:
        return "a"
    # Leading apostrophe decade years: '90 Elegy -> a, '80 Impaler -> an, '05 -> an, '11/'18 -> an
    m_yr = re.match(r"^'(\d{2})\b", s)
    if m_yr:
        yr = m_yr.group(1)
        if yr.startswith(("0", "8")) or yr in ("11", "18"):
            return "an"
        return "a"
    # Leading bare numbers: 8F / 80 / 811 -> an, 015 -> an, 11/18 -> an, 300-H / 190z / 700 GT -> a
    m_num = re.match(r"^(\d+)", s)
    if m_num:
        digits = m_num.group(1)
        if digits.startswith(("0", "8")):
            return "an"
        if digits in ("11", "18") or (len(digits) == 4 and digits[:2] in ("11", "18")):
            return "an"
        return "a"
    # Leading all-caps initialism starting with a vowel-sound letter (F, H, L, M, N, R, S, X)
    tok = re.split(r"[\s\-/]+", s)[0]
    if tok and tok.isupper() and tok[:1] in ("F", "H", "L", "M", "N", "R", "S", "X") and len(tok) <= 4:
        has_digit = any(ch.isdigit() for ch in tok)
        has_vowel = any(ch in "AEIOUY" for ch in tok)
        if has_digit or len(tok) <= 2 or not has_vowel or tok in ("SUV", "ATV", "MPV", "HEV", "MUV"):
            return "an"
    low = s.lower()
    if low[:1] in ("a", "e", "i", "o", "u"):
        if low.startswith(("uni", "eu", "use", "one ", "one-")):
            return "a"
        return "an"
    return "a"


def format_vehicle_phrase(verb: str, vehicle_name: str) -> str:
    """Format e.g. 'Driving a Banshee', 'Driving a '90 Elegy', 'Driving an 8F Drafter', 'Flying a Maverick'."""
    clean = vehicle_name.strip()
    art = _indefinite_article(clean)
    if verb == "Boating":
        return f"Boating in {art} {clean}"
    if verb == "Cycling":
        return f"Cycling on {art} {clean}"
    return f"{verb} {art} {clean}"


SONG_BUTTON_SERVICES: dict[int, tuple[str, str]] = {
    1: ("Spotify", "https://open.spotify.com/search/{q}"),
    2: ("YouTube Music", "https://music.youtube.com/search?q={q}"),
    3: ("Apple Music", "https://music.apple.com/us/search?term={q}"),
    4: ("YouTube", "https://www.youtube.com/results?search_query={q}"),
    5: ("SoundCloud", "https://soundcloud.com/search?q={q}"),
}

SONG_BUTTON_SERVICE_ALIASES: dict[str, int] = {
    "spotify": 1,
    "youtube_music": 2,
    "youtubemusic": 2,
    "ytm": 2,
    "yt_music": 2,
    "apple_music": 3,
    "applemusic": 3,
    "apple": 3,
    "youtube": 4,
    "yt": 4,
    "soundcloud": 5,
    "sc": 5,
}


def normalize_song_service(val: Any) -> int:
    if isinstance(val, (int, float)) and not isinstance(val, bool):
        n = int(val)
        if 1 <= n <= len(SONG_BUTTON_SERVICES):
            return n
    if isinstance(val, str):
        key = val.strip().lower().replace(" ", "_").replace("-", "_")
        if key.isdigit():
            n = int(key)
            if 1 <= n <= len(SONG_BUTTON_SERVICES):
                return n
        if key in SONG_BUTTON_SERVICE_ALIASES:
            return SONG_BUTTON_SERVICE_ALIASES[key]
    return 1


def build_song_button(song_title: str, song_artist: str, service: Any) -> Optional[dict[str, str]]:
    title = song_title.strip()
    artist = song_artist.strip()
    query = f"{title} {artist}".strip() if artist else title
    if not query:
        return None
    svc_id = normalize_song_service(service)
    svc_name, url_tpl = SONG_BUTTON_SERVICES.get(svc_id, SONG_BUTTON_SERVICES[1])
    encoded = urllib.parse.quote(query, safe="")
    return {
        "label": f"Listen on {svc_name}"[:32],
        "url": url_tpl.format(q=encoded),
    }


_SONG_COVER_LOCK = threading.Lock()
_SONG_COVER_CACHE: dict[str, str] = {}
_SONG_DURATION_CACHE: dict[str, float] = {}
_SONG_COVER_LOADED = False
_SONG_COVER_INFLIGHT: set[str] = set()
_SONG_COVER_MISSES: set[str] = set()
_SONG_COVER_MAX_CACHE = 500


def _song_cover_cache_key(song_title: str, song_artist: str) -> str:
    return f"{song_artist.strip().lower()}||{song_title.strip().lower()}"


def _normalize_track_tokens(text: str) -> set[str]:
    cleaned = re.sub(r"\([^)]*\)|\[[^\]]*\]", " ", text.lower())
    cleaned = re.sub(r"\b(feat|ft|featuring|remastered|remaster|radio edit|edit|mix|version)\b", " ", cleaned)
    return {tok for tok in re.findall(r"[a-z0-9]+", cleaned) if len(tok) >= 2}


def _score_cover_candidate(want_title: str, want_artist: str, got_title: str, got_artist: str) -> int:
    wt = _normalize_track_tokens(want_title)
    gt = _normalize_track_tokens(got_title)
    if not wt or not gt:
        return 0
    t_overlap = len(wt & gt)
    if t_overlap == 0:
        return 0
    score = t_overlap * 3
    if wt == gt:
        score += 6
    elif wt.issubset(gt):
        score += 3
    wa = _normalize_track_tokens(want_artist)
    ga = _normalize_track_tokens(got_artist)
    if wa:
        a_overlap = len(wa & ga)
        if a_overlap == 0:
            return 0
        score += a_overlap * 4
        if wa == ga or wa.issubset(ga):
            score += 4
    low_got = f"{got_title} {got_artist}".lower()
    if any(bad in low_got for bad in ("karaoke", "tribute", "ringtone", "lullaby", "8-bit", "8 bit")):
        score -= 8
    return score


def _load_song_cover_cache_locked() -> None:
    global _SONG_COVER_LOADED
    if _SONG_COVER_LOADED:
        return
    _SONG_COVER_LOADED = True
    if not SONG_COVER_CACHE_PATH.is_file():
        return
    try:
        raw = json.loads(SONG_COVER_CACHE_PATH.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            for k, v in raw.items():
                if not isinstance(k, str):
                    continue
                if isinstance(v, str) and v.startswith("https://") and len(v) <= 256:
                    _SONG_COVER_CACHE[k] = v
                elif isinstance(v, dict):
                    u = str(v.get("url") or "").strip()
                    if u.startswith("https://") and len(u) <= 256:
                        _SONG_COVER_CACHE[k] = u
                    try:
                        d = float(v.get("dur") or 0.0)
                        if 5.0 < d < 86400.0:
                            _SONG_DURATION_CACHE[k] = d
                    except (TypeError, ValueError):
                        pass
    except (OSError, json.JSONDecodeError, ValueError):
        pass


def _save_song_cover_cache_locked() -> None:
    try:
        # Trim oldest entries if cache grows past max size
        while len(_SONG_COVER_CACHE) > _SONG_COVER_MAX_CACHE:
            old_k = next(iter(_SONG_COVER_CACHE))
            _SONG_COVER_CACHE.pop(old_k, None)
            _SONG_DURATION_CACHE.pop(old_k, None)
        while len(_SONG_DURATION_CACHE) > _SONG_COVER_MAX_CACHE:
            _SONG_DURATION_CACHE.pop(next(iter(_SONG_DURATION_CACHE)), None)
        out: dict[str, Any] = {}
        all_keys = list(dict.fromkeys(list(_SONG_COVER_CACHE.keys()) + list(_SONG_DURATION_CACHE.keys())))
        for k in all_keys:
            u = _SONG_COVER_CACHE.get(k, "")
            d = _SONG_DURATION_CACHE.get(k, 0.0)
            if d > 5.0:
                out[k] = {"url": u, "dur": round(d, 1)}
            elif u:
                out[k] = u
        tmp = SONG_COVER_CACHE_PATH.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(out, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        os.replace(tmp, SONG_COVER_CACHE_PATH)
    except OSError:
        pass


def _fetch_song_meta_sync(song_title: str, song_artist: str, timeout: float = 4.0) -> tuple[Optional[str], float]:
    """Query free, keyless iTunes Search API (with Deezer fallback) for album cover URL + track duration."""
    title = song_title.strip()
    artist = song_artist.strip()
    if not title:
        return None, 0.0
    query = f"{artist} {title}".strip() if artist else title
    headers = {"User-Agent": f"GTA-VI-Rich-Presence/{APP_VERSION}"}

    # 1. iTunes Search API (fast, keyless, crisp 600x600 artwork + exact trackTimeMillis)
    try:
        url = "https://itunes.apple.com/search?" + urllib.parse.urlencode(
            {"term": query, "entity": "song", "limit": "6"}
        )
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8", errors="ignore"))
        best_url: Optional[str] = None
        best_dur: float = 0.0
        best_score = 0
        for item in payload.get("results") or []:
            if not isinstance(item, dict):
                continue
            art = str(item.get("artworkUrl100") or item.get("artworkUrl60") or "").strip()
            sc = _score_cover_candidate(
                title, artist, str(item.get("trackName") or ""), str(item.get("artistName") or "")
            )
            if sc > best_score:
                hi_res: Optional[str] = None
                if art.startswith("https://"):
                    cand_art = re.sub(r"/\d+x\d+bb\.", "/600x600bb.", art)
                    if len(cand_art) <= 256:
                        hi_res = cand_art
                try:
                    ms = float(item.get("trackTimeMillis") or 0.0)
                    dur_s = ms / 1000.0 if 5000.0 < ms < 86400000.0 else 0.0
                except (TypeError, ValueError):
                    dur_s = 0.0
                if hi_res or dur_s > 5.0:
                    best_score = sc
                    best_url = hi_res
                    best_dur = dur_s
        if best_score >= 3 and (best_url or best_dur > 5.0):
            return best_url, best_dur
    except Exception:
        pass

    # 2. Deezer Public Search API fallback (500x500 album cover + exact duration in seconds)
    try:
        dz_q = f'artist:"{artist}" track:"{title}"' if artist else title
        url = "https://api.deezer.com/search?" + urllib.parse.urlencode({"q": dz_q, "limit": "6"})
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8", errors="ignore"))
        best_url = None
        best_dur = 0.0
        best_score = 0
        for item in payload.get("data") or []:
            if not isinstance(item, dict):
                continue
            alb = item.get("album") or {}
            art_obj = item.get("artist") or {}
            art = str(alb.get("cover_big") or alb.get("cover_medium") or "").strip()
            sc = _score_cover_candidate(
                title, artist, str(item.get("title") or ""), str(art_obj.get("name") or "")
            )
            if sc > best_score:
                cand_art = art if (art.startswith("https://") and len(art) <= 256) else None
                try:
                    d_val = float(item.get("duration") or 0.0)
                    dur_s = d_val if 5.0 < d_val < 86400.0 else 0.0
                except (TypeError, ValueError):
                    dur_s = 0.0
                if cand_art or dur_s > 5.0:
                    best_score = sc
                    best_url = cand_art
                    best_dur = dur_s
        if best_score >= 3 and (best_url or best_dur > 5.0):
            return best_url, best_dur
    except Exception:
        pass

    return None, 0.0


def _fetch_song_cover_sync(song_title: str, song_artist: str, timeout: float = 4.0) -> Optional[str]:
    """Query free, keyless iTunes Search API (with Deezer fallback) for a song's HTTPS album cover URL."""
    url, _ = _fetch_song_meta_sync(song_title, song_artist, timeout=timeout)
    return url


def get_song_meta(song_title: str, song_artist: str, *, allow_fetch: bool = True) -> tuple[Optional[str], float]:
    """Non-blocking cached lookup returning (cover_url, duration_sec)."""
    title = song_title.strip()
    artist = song_artist.strip()
    if not title:
        return None, 0.0
    key = _song_cover_cache_key(title, artist)
    with _SONG_COVER_LOCK:
        _load_song_cover_cache_locked()
        cached_url = _SONG_COVER_CACHE.get(key)
        cached_dur = _SONG_DURATION_CACHE.get(key, 0.0)
        if cached_url or cached_dur > 5.0:
            # If we already have URL from an old cache entry without duration and caller wants duration,
            # allow one background refresh to populate duration too.
            if cached_dur > 5.0 or not allow_fetch or key in _SONG_COVER_INFLIGHT or key in _SONG_COVER_MISSES:
                return cached_url, cached_dur
        if not allow_fetch or key in _SONG_COVER_INFLIGHT or key in _SONG_COVER_MISSES:
            return cached_url, cached_dur
        _SONG_COVER_INFLIGHT.add(key)

    def _worker() -> None:
        found_url, found_dur = _fetch_song_meta_sync(title, artist)
        with _SONG_COVER_LOCK:
            _SONG_COVER_INFLIGHT.discard(key)
            if found_url or found_dur > 5.0:
                if found_url:
                    _SONG_COVER_CACHE[key] = found_url
                if found_dur > 5.0:
                    _SONG_DURATION_CACHE[key] = found_dur
                _save_song_cover_cache_locked()
            else:
                _SONG_COVER_MISSES.add(key)

    threading.Thread(target=_worker, daemon=True).start()
    return cached_url, cached_dur


def get_song_cover_url(song_title: str, song_artist: str, *, allow_fetch: bool = True) -> Optional[str]:
    """Non-blocking cached cover-art lookup. Returns cached HTTPS URL immediately or starts a background fetch."""
    url, _ = get_song_meta(song_title, song_artist, allow_fetch=allow_fetch)
    return url


WEATHER_GROUPS: dict[str, tuple[int, ...]] = {
    "Clear": (0x03B6A39B, 0x194E77F6, 0x1FEF95B5, 0x2ADBAD80, 0x36A83D84, 0x3A274B89, 0x4965BB04, 0x4C4EFB9C, 0x510B3E60, 0x552C0D4B, 0x5FC97822, 0x6014DE95, 0x628E100A, 0x631A746F, 0x666C0C6D, 0x66A5C215, 0x7CB2C46A, 0x8063D721, 0x8547D6E5, 0x8AE060C5, 0x8F5BD925, 0x93874CE2, 0x99B2C992, 0xA0730CC0, 0xB5DE659A, 0xB6D609DB, 0xBDE8630A, 0xC08AA363, 0xCF3A0F21, 0xE7392360, 0xF1444588, 0xF5A87B65),
    "Cloudy": (0x30FDAF5C, 0x744768B7, 0x8C065E51, 0xA12D089E, 0xA981634B, 0xED00A767),
    "Drizzle": (0x1A537E25, 0x42E1B4E4, 0x67523C6F, 0x748A55E2, 0x7FD1ED76, 0x995C7F44),
    "Foggy": (0x03F7CF58, 0x5F2A5843, 0x6563BA05, 0x675355EA, 0x8B0F7305, 0x9033FF87, 0x9837EAC2, 0xAE737644, 0xAEB5CE91, 0xB2AF5041, 0xC8702166, 0xD61BDE01, 0xE20F6B29, 0xE6BD6234),
    "Hail": (0x75A9E268,),
    "Hazy": (0x10DCF4B5, 0x1FE6D881, 0x379A9462, 0x39B6473A, 0x5299CDA2, 0x825BB78A, 0xCFC8C858, 0xF9355365),
    "Heavy Rain": (0x2CEDDAA8, 0x3FD1FE72, 0x4C70F697, 0x504870D9, 0x58882776, 0x5F161BE1, 0x638B5A04, 0x69826357, 0xC989B7CA, 0xF5D36C70),
    "Hurricane": (0x03653F47, 0x2392C7AC, 0x320D0951),
    "Misty": (0x098EF45B, 0x536616C0, 0x5974E8E5, 0x600EB461, 0x649B7554, 0x75565573, 0x839EF13C, 0x9B48E592, 0xA8ABA221),
    "Overcast": (0x0F245231, 0x19D4F1D9, 0x1A562D08, 0x338D5A98, 0x4329EF95, 0x5EBC0DF0, 0xBB898D2D, 0xBCA2F75C, 0xCC230BC1, 0xCD489A71, 0xEB89E1AB, 0xFFC32DA9),
    "Partly Cloudy": (0x1CC021E0, 0x3A56B2B2, 0x43F7D610, 0x4C624F34, 0x5D5771EB, 0x5F207315, 0x6C34436A, 0x7CA23E01, 0x84AFB8DC, 0xA16949BE, 0xA3B49346, 0xA710CC6B, 0xAAF11679, 0xB6FBE7B4, 0xC1806B5A, 0xD544E88C, 0xD8EB1714, 0xE606165B, 0xEB29AE48, 0xF0D2DFEE, 0xF54C62EE),
    "Rain": (0x2F55E2BE, 0x2FA24E77, 0x53C9E2F1, 0x54A69840, 0xB277204A),
    "Sandstorm": (0xB17F6111,),
    "Showers": (0x01596B6E, 0x09A18F8E, 0x15E652CD, 0x28591695, 0x29FEDF36, 0x33001E02, 0x36B0AE4D, 0x4049FA3A, 0x414EA9A1, 0x45FE30AC, 0x4686F736, 0x8A190DDB, 0x8A3BC54C, 0x92B2C984, 0xABF218CE, 0xC804E97E, 0xC9FDCC1F, 0xD7247F6A, 0xE72679D5, 0xFB24BC2D, 0xFFD5D8B7),
    "Snowy": (0xEFB6EFF6,),
    "Sunny": (0x065B91AE, 0x47AE791A, 0x57F53C65, 0x5C46EF51, 0x614A1F91, 0x73E28C8A, 0x939FDE02, 0x97AA0A79),
    "Thunderstorm": (0x12704DF4, 0x437DDD7D, 0x5B0FC684, 0x65579A43, 0x770D508E, 0x7C1C4A13, 0x84FD42DC, 0xB677829F, 0xCAE7FD46, 0xCE56F454, 0xCF40F840, 0xD3219601, 0xFA4D667F),
    "Tropical Storm": (0x06695AA4, 0x0B40AF36, 0x48277893),
    "Windy": (0x35369828,),
}
WEATHER_BY_HASH: dict[int, str] = {h: lbl for lbl, hs in WEATHER_GROUPS.items() for h in hs}
_RAIN_ONLY_WEATHERS: frozenset[str] = frozenset({"Heavy Rain", "Rain", "Showers", "Drizzle"})
_WET_WEATHERS: frozenset[str] = _RAIN_ONLY_WEATHERS | frozenset({"Thunderstorm", "Tropical Storm", "Hurricane", "Hail"})


def lookup_weather(
    weather_hash: Any,
    next_hash: Any = 0,
    rain_level: Any = -1.0,
    weather_blend: Any = -1.0,
    clock_h: Any = None,
) -> str:
    try:
        ph = int(weather_hash or 0) & 0xFFFFFFFF
    except (TypeError, ValueError):
        ph = 0
    try:
        nh = int(next_hash or 0) & 0xFFFFFFFF
    except (TypeError, ValueError):
        nh = 0
    try:
        rl = float(rain_level) if rain_level is not None else -1.0
    except (TypeError, ValueError):
        rl = -1.0
    try:
        bl = float(weather_blend) if weather_blend is not None else -1.0
    except (TypeError, ValueError):
        bl = -1.0

    prev_lbl = WEATHER_BY_HASH.get(ph, "") if ph else ""
    next_lbl = WEATHER_BY_HASH.get(nh, "") if nh else ""
    lbl = next_lbl if (0.50 <= bl <= 1.0 and next_lbl) else (prev_lbl or next_lbl)

    # React immediately when driving out of or into rain before RAGE finishes blending PREV -> NEXT
    if 0.0 <= rl <= 1.0:
        if lbl in _RAIN_ONLY_WEATHERS and rl < 0.05:
            if next_lbl and next_lbl not in _RAIN_ONLY_WEATHERS:
                lbl = next_lbl
            elif prev_lbl and prev_lbl not in _RAIN_ONLY_WEATHERS:
                lbl = prev_lbl
            else:
                lbl = "Partly Cloudy" if lbl == "Showers" else "Overcast"
        elif lbl == "Heavy Rain" and rl < 0.35:
            lbl = next_lbl if next_lbl in ("Rain", "Showers", "Drizzle") else "Rain"
        elif lbl not in _WET_WEATHERS and rl >= 0.12:
            if next_lbl in _WET_WEATHERS:
                lbl = next_lbl
            elif prev_lbl in _WET_WEATHERS:
                lbl = prev_lbl
            else:
                lbl = "Heavy Rain" if rl >= 0.55 else "Rain"

    if lbl == "Clear":
        if isinstance(clock_h, (int, float)) and not isinstance(clock_h, bool):
            h24 = int(clock_h) % 24
            return "Clear Skies" if 6 <= h24 < 19 else "Clear Night"
        return "Clear Skies"
    return lbl


def load_radio_tracks(path: Path) -> tuple[list[tuple[str, str, float]], dict[int, int]]:
    """Loads compact radio_tracks.json mapping 32-bit track/song hashes to (title, artist, duration_s)."""
    if not path.is_file():
        return [], {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(raw, dict):
            return [], {}
        tracks_raw = raw.get("tracks") or []
        hashes_raw = raw.get("hashes") or {}
        tracks: list[tuple[str, str, float]] = []
        for item in tracks_raw:
            if isinstance(item, list) and len(item) >= 2:
                title = str(item[0]).strip()
                artist = str(item[1]).strip()
                dur = float(item[2]) if len(item) >= 3 and item[2] else 0.0
                tracks.append((title, artist, dur))
        hashes: dict[int, int] = {}
        for k, v in hashes_raw.items():
            try:
                idx = int(v)
                if 0 <= idx < len(tracks):
                    hashes[int(k)] = idx
            except (TypeError, ValueError):
                continue
        return tracks, hashes
    except Exception:
        return [], {}


def lookup_radio_track(
    radio_tracks: Optional[tuple[list[tuple[str, str, float]], dict[int, int]]],
    track_hash: Any,
    song_text_hash: Any = 0,
) -> Optional[tuple[str, str, float]]:
    if not radio_tracks:
        return None
    tracks, hashes = radio_tracks
    if not tracks or not hashes:
        return None
    for raw_h in (track_hash, song_text_hash):
        try:
            h = int(raw_h or 0) & 0xFFFFFFFF
        except (TypeError, ValueError):
            continue
        if h and h in hashes:
            return tracks[hashes[h]]
    return None


def format_clock(clock_h: int, clock_m: int, use_12h: bool = True) -> str:
    h = int(clock_h) % 24
    m = int(clock_m) % 60
    if use_12h:
        ampm = "AM" if h < 12 else "PM"
        h12 = h % 12 or 12
        return f"{h12}:{m:02d} {ampm}"
    return f"{h:02d}:{m:02d}"


def build_activity(
    display_cfg: dict[str, Any],
    assets_cfg: dict[str, Any],
    vise_live: Optional[dict[str, Any]],
    save_info: dict[str, Any],
    log_activity: Optional[str],
    session_start: int,
    places: Optional[list[tuple[str, int, float, float, float]]] = None,
    buttons_cfg: Optional[list[dict[str, Any]]] = None,
    vise_installed: bool = False,
    session_age_s: Optional[float] = None,
    radio_tracks: Optional[tuple[list[tuple[str, str, float]], dict[int, int]]] = None,
    track_clock: Optional[dict[str, Any]] = None,
    vehicles: Optional[dict[str, Any]] = None,
    map_regions: Optional[list[tuple[str, int, str, tuple[float, float, float, float], list[tuple[float, float]]]]] = None,
    detected_runner: Optional[str] = None,
    runners_cfg: Optional[dict[str, Any]] = None,
    custom_images: Optional[dict[str, Any]] = None,
    real_car_logos_installed: bool = False,
    custom_radio: Optional[CustomRadioCompanion] = None,
    detected_mods: Optional[list[str]] = None,
    hosting_sixm_server: bool = False,
) -> Optional[dict[str, Any]]:
    if not display_cfg.get("enabled", True):
        return None

    is_demo = bool(vise_live and vise_live.get("demo"))
    show_mission = bool(display_cfg.get("show_mission", True))
    show_chapter = bool(display_cfg.get("show_chapter", True))
    show_progress = bool(display_cfg.get("show_progress", True)) or (is_demo and bool(vise_live and vise_live.get("demo_show_progress")))
    show_location = bool(display_cfg.get("show_location", True))
    show_precise = bool(display_cfg.get("show_precise_location", True))
    show_character = bool(display_cfg.get("show_character", True)) or (is_demo and bool(vise_live and vise_live.get("demo_show_character")))
    show_activity = bool(display_cfg.get("show_activity", True))
    show_vehicle = bool(display_cfg.get("show_vehicle", True))
    raw_rc = display_cfg.get("real_car_names", 1)
    real_car_names_mode = int(raw_rc) if isinstance(raw_rc, (int, float)) and 1 <= int(raw_rc) <= 3 else 1
    show_menu_state = bool(display_cfg.get("show_menu_state", True))
    show_wanted = bool(display_cfg.get("show_wanted", True))
    show_radio = bool(display_cfg.get("show_radio", False)) or (is_demo and bool(vise_live and vise_live.get("demo_show_radio")))
    radio_listening_mode = bool(display_cfg.get("radio_listening_mode", False)) or (is_demo and bool(vise_live and vise_live.get("demo_listening_mode")))
    radio_station_icon = bool(display_cfg.get("radio_station_icon", False)) or (is_demo and bool(vise_live and vise_live.get("demo_radio_station_icon")))
    show_song_cover_art = bool(display_cfg.get("show_song_cover_art", False))
    show_song_button = bool(display_cfg.get("show_song_button", False))
    song_button_service = normalize_song_service(display_cfg.get("song_button_service", 1))
    show_clock = bool(display_cfg.get("show_clock", False)) or (is_demo and bool(vise_live and vise_live.get("demo_show_clock")))
    use_12h_clock = bool(display_cfg.get("use_12h_clock", True))
    show_weather = bool(display_cfg.get("show_weather", False)) or (is_demo and bool(vise_live and vise_live.get("demo_show_weather")))
    show_money = bool(display_cfg.get("show_money", False))
    show_speed = bool(display_cfg.get("show_speed", False)) or (is_demo and bool(vise_live and vise_live.get("demo_show_speed")))
    show_elapsed = bool(display_cfg.get("show_elapsed", True))
    use_mph = bool(display_cfg.get("use_mph", True))
    show_multiplayer = bool(display_cfg.get("show_multiplayer", True))
    detect_mods = bool(display_cfg.get("detect_mods", True))

    online = bool(vise_live and vise_live.get("online"))
    in_mission = bool(vise_live and vise_live.get("in_mission"))
    paused = bool(vise_live and vise_live.get("paused"))
    loading = bool(vise_live and vise_live.get("loading"))
    initial_loading = bool(vise_live and vise_live.get("initial_loading"))
    phone_open = bool(vise_live and vise_live.get("phone_open")) if online and vise_live else False
    on_call = bool(vise_live and vise_live.get("on_call")) if online and vise_live else False
    phone_ringing = bool(vise_live and vise_live.get("phone_ringing")) if online and vise_live else False
    phone_app = " ".join(str(vise_live.get("phone_app", "")).split())[:40] if (online and vise_live and not is_demo) else ""
    switching_char = bool(vise_live and vise_live.get("switching_char")) if online and vise_live else False
    wasted = bool(vise_live and vise_live.get("wasted")) if online and vise_live else False
    busted = bool(vise_live and vise_live.get("busted")) if online and vise_live else False
    in_shootout = bool(vise_live and vise_live.get("in_shootout")) if online and vise_live else False
    in_melee = bool(vise_live and vise_live.get("in_melee")) if online and vise_live else False
    in_race = bool(vise_live and vise_live.get("in_race")) if online and vise_live else False
    in_mod_shop = bool(vise_live and vise_live.get("in_mod_shop")) if online and vise_live else False
    minigame = str(vise_live.get("minigame", "")).strip() if online and vise_live else ""
    mod_details = " ".join(str(vise_live.get("mod_details", "")).split())[:96] if (online and vise_live and not is_demo) else ""
    mod_state = " ".join(str(vise_live.get("mod_state", "")).split())[:96] if (online and vise_live and not is_demo) else ""
    mod_activity = " ".join(str(vise_live.get("mod_activity", "")).split())[:48] if (online and vise_live and not is_demo) else ""
    mod_song = " ".join(str(vise_live.get("mod_song", "")).split())[:80] if (online and vise_live and not is_demo) else ""
    mod_artist = " ".join(str(vise_live.get("mod_artist", "")).split())[:80] if (online and vise_live and not is_demo) else ""
    mod_station = " ".join(str(vise_live.get("mod_station", "")).split())[:48] if (online and vise_live and not is_demo) else ""
    raw_srv_name = (vise_live.get("mod_server_name") or vise_live.get("server_name") or "") if (online and vise_live and not is_demo) else ""
    mod_server_name = " ".join(str(raw_srv_name).split())[:48]
    raw_mod_url = str(vise_live.get("mod_song_url", "") or "").strip() if (online and vise_live and not is_demo) else ""
    mod_song_url = raw_mod_url if (raw_mod_url.startswith("https://") and not any(c.isspace() for c in raw_mod_url)) else ""
    if minigame == "Watching TV" and in_mission:
        minigame = "On the JoySystem"
    weather_label = (
        lookup_weather(
            vise_live.get("weather_hash", 0),
            next_hash=vise_live.get("weather_next_hash", 0),
            rain_level=vise_live.get("rain_level", -1.0),
            weather_blend=vise_live.get("weather_blend", -1.0),
            clock_h=vise_live.get("clock_h"),
        )
        if (online and vise_live and show_weather)
        else ""
    )
    radio_station = str(vise_live.get("radio_station", "")).strip() if online and vise_live else ""
    radio_is_custom = bool(vise_live and vise_live.get("radio_is_custom")) if (online and vise_live and not is_demo) else False
    try:
        radio_hash_val = int(vise_live.get("radio_hash", 0) or 0) & 0xFFFFFFFF if (online and vise_live) else 0
    except (TypeError, ValueError):
        radio_hash_val = 0
    if radio_hash_val == CUSTOM_RADIO_STATION_HASH:
        radio_is_custom = True
    cr_song_title = ""
    cr_song_artist = ""
    cr_pos_s = 0.0
    cr_dur_s = 0.0
    cr_playing = True
    if online and vise_live and not is_demo and radio_is_custom:
        raw_cr_t = str(vise_live.get("radio_song_title", "") or "").strip()
        raw_cr_a = str(vise_live.get("radio_song_artist", "") or "").strip()
        if custom_radio is not None:
            radio_station, cr_song_title, cr_song_artist, cr_pos_s, cr_dur_s, cr_playing = custom_radio.resolve(
                radio_station,
                raw_cr_t,
                raw_cr_a,
                radio_hash=radio_hash_val,
                in_vehicle=bool(vise_live.get("in_vehicle")),
                allow_fetch=True,
            )
        else:
            radio_station, cr_song_title, cr_song_artist = _clean_custom_radio_fields(
                radio_station, raw_cr_t, raw_cr_a, radio_hash=radio_hash_val
            )
    region = str(vise_live.get("region", "")).strip() if online and vise_live else ""
    region_postcard = ""
    if online and vise_live and map_regions and ("x" in vise_live and "y" in vise_live):
        try:
            mx = float(vise_live.get("x", 0.0))
            my = float(vise_live.get("y", 0.0))
            if mx != 0.0 or my != 0.0:
                hit_reg = lookup_map_region(map_regions, mx, my)
                if hit_reg is not None:
                    region, region_postcard = hit_reg
        except (TypeError, ValueError):
            pass

    veh_name = ""
    veh_verb = ""
    if online and vise_live and vise_live.get("in_vehicle"):
        raw_vm = vise_live.get("vehicle_model")
        vm_key = raw_vm.strip().upper() if isinstance(raw_vm, str) else ""
        addon_name = " ".join(str(vise_live.get("vehicle_addon_name") or "").split())[:48]
        addon_cat = str(vise_live.get("vehicle_addon_category") or "").strip()
        raw_act = str(vise_live.get("activity") or "").strip()
        game_vname = str(vise_live.get("vehicle_game_name") or "").strip() if not is_demo else ""
        game_vmake = str(vise_live.get("vehicle_game_make") or "").strip() if not is_demo else ""
        veh_name, veh_verb = _resolve_vehicle_display(
            vm_key,
            vehicles,
            addon_name,
            addon_cat,
            raw_act,
            game_vname,
            game_vmake,
            real_car_names_mode,
            real_car_logos_installed,
        )

    protagonist = str(vise_live.get("protagonist", "")).strip() if online and vise_live else ""
    together = bool(vise_live and vise_live.get("together")) if online and vise_live else False
    wanted = int(vise_live.get("wanted_level", 0) or 0) if online and vise_live else 0

    # Combine VISE + play.log activity (skip play.log override when a VISE Demo Preset is active)
    eff_log = None if is_demo else log_activity
    in_cutscene = bool(online and vise_live and vise_live.get("in_cutscene"))
    is_passenger = bool(online and vise_live and vise_live.get("is_passenger"))
    activity_label = ""
    if in_cutscene or eff_log == "In a Cutscene":
        activity_label = "In a Cutscene"
    elif is_passenger or eff_log == "Riding as Passenger":
        activity_label = "Riding as Passenger"
    elif eff_log == "Flying":
        activity_label = "Flying"
    elif veh_verb:
        activity_label = veh_verb
    elif online and vise_live and vise_live.get("activity"):
        activity_label = str(vise_live["activity"])
    elif eff_log:
        activity_label = eff_log

    save_mission = save_info.get("mission")
    completion_pct = save_info.get("completion_pct")
    live_active_mission = str(vise_live.get("active_mission", "")).strip() if online and vise_live else ""
    live_last_mission = str(vise_live.get("last_mission", "")).strip() if online and vise_live else ""
    try:
        story_chapter = int(vise_live.get("story_chapter", 0) or 0) if online and vise_live else 0
    except (TypeError, ValueError):
        story_chapter = 0
    eff_mission = (live_active_mission or save_mission or "") if in_mission else (live_last_mission or save_mission or "")
    chapter_label = f"Chapter {story_chapter}" if (show_chapter and 1 <= story_chapter <= 5) else ""

    # --- Top line (details): In Menu / Loading OR natural "Exploring Vice Keys as Jason" ---
    # Show "Main Menu / Loading" when:
    # 1. VISE explicitly reports not-in-world or initial loading, OR
    # 2. Game is still booting (Rockstar intro / Account Picker) before VISE attaches
    #    (up to 180s if VISE is installed, or 45s in no-VISE mode) and play.log has no gameplay yet.
    # Never trap no-VISE or disabled-VISE setups on "Main Menu / Loading" permanently.
    age_s = session_age_s if session_age_s is not None else max(0.0, time.time() - session_start)
    boot_window_s = 180.0 if vise_installed else 45.0
    booting_without_vise = vise_live is None and log_activity is None and age_s <= boot_window_s
    in_main_or_boot = (vise_live is not None and (not online or initial_loading)) or booting_without_vise
    in_menu_override = show_menu_state and (in_main_or_boot or loading or paused)
    char_label = ("Jason & Lucia" if together else protagonist) if (
        show_character and protagonist and protagonist not in ("Unknown", "None", "Offline")
    ) else ""

    interior_id = int(vise_live.get("interior_id", 0) or 0) if online and vise_live else 0
    in_vehicle = bool(vise_live and vise_live.get("in_vehicle")) if online and vise_live else False
    speed_mph_val = int(vise_live.get("speed_mph", 0) or 0) if online and vise_live else 0

    precise_place: Optional[str] = None
    if show_location and show_precise and online and vise_live and places:
        try:
            px = float(vise_live.get("x", 0.0))
            py = float(vise_live.get("y", 0.0))
            pz = float(vise_live.get("z", 0.0))
            if not in_vehicle:
                precise_place = lookup_precise_place(places, px, py, pz)
            elif speed_mph_val <= 5:
                # Allow drive-in Mod Shops, Garages, and Car Washes when stopped/slow inside or right at the bay
                rad = 26.0 if interior_id > 0 else 14.0
                cand_place = lookup_precise_place(places, px, py, pz, max_xy=rad)
                if cand_place:
                    if _is_car_wash_place(cand_place):
                        precise_place = cand_place
                    elif speed_mph_val <= 2 and (_is_mod_shop_place(cand_place) or _is_garage_place(cand_place)):
                        precise_place = cand_place
        except (TypeError, ValueError):
            precise_place = None

    # Repairing/customizing a vehicle at a mod shop, garage, or car wash uses RAGE's short camera switch;
    # never mistake it for a Jason <-> Lucia character switch.
    if switching_char and in_vehicle and precise_place and (
        _is_mod_shop_place(precise_place) or _is_garage_place(precise_place) or _is_car_wash_place(precise_place)
    ):
        switching_char = False

    # Keep Line 1 under ~33 chars so Discord's compact profile card never cuts off "as Ja..."
    MAX_COMPACT_LINE = 33
    char_moved_to_state = False
    region_moved_to_state = False
    short_place_details: Optional[str] = None
    is_console_game = bool(minigame and ("JoySystem" in minigame or "Bang For Your Buck" in minigame))

    if show_menu_state and in_main_or_boot:
        details = "Main Menu / Loading"
    elif show_menu_state and loading:
        details = "Loading Screen"
    elif show_menu_state and paused:
        details = "In Menu"
    elif show_activity and mod_details:
        details = mod_details
    elif show_activity and switching_char:
        details = "Switching Characters"
    elif show_activity and is_console_game:
        details = minigame
    elif show_activity and minigame:
        short_place = ""
        if show_location and precise_place:
            clean_p = PLACE_NAME_ALIASES.get(precise_place, precise_place)
            short_place = clean_p.split(" - ", 1)[0].strip() if " - " in clean_p else clean_p
        mg_low = minigame.lower()
        generic_echo = short_place.lower() in ("tattoo parlor", "barbershop", "clothes store", "gun store", "garage")
        if short_place and not generic_echo and " at " not in mg_low and not mg_low.startswith("at ") and len(f"{minigame} at {short_place}") <= MAX_COMPACT_LINE + 4:
            details, short_place_details = f"{minigame} at {short_place}", minigame
        elif show_location and region:
            details, short_place_details = f"{minigame} in {region}", minigame
        else:
            details, short_place_details = minigame, minigame
        if char_label and char_label.lower() not in details.lower():
            with_char = f"{details} as {char_label}"
            if len(with_char) <= MAX_COMPACT_LINE:
                details = with_char
            elif short_place_details and len(f"{short_place_details} as {char_label}") <= MAX_COMPACT_LINE:
                if show_location and region and region.lower() not in short_place_details.lower():
                    region_moved_to_state = True
                details = f"{short_place_details} as {char_label}"
            else:
                char_moved_to_state = True
    elif show_activity and activity_label == "In a Cutscene":
        details = "In a Cutscene"
    else:
        short_place = ""
        if show_location and precise_place:
            clean_p = PLACE_NAME_ALIASES.get(precise_place, precise_place)
            short_place = clean_p.split(" - ", 1)[0].strip() if " - " in clean_p else clean_p

        def _with_place(prefix: str, allow_precise: bool = True) -> tuple[str, str]:
            if allow_precise and short_place:
                cand = f"{prefix} at {short_place}"
                if len(cand) <= MAX_COMPACT_LINE + 4:
                    return cand, prefix
            if show_location and region:
                return f"{prefix} in {region}", prefix
            return prefix, prefix

        if show_activity and wasted:
            details, short_place_details = _with_place("Wasted")
        elif show_activity and busted:
            details, short_place_details = _with_place("Busted")
        elif show_activity and in_shootout:
            details, short_place_details = _with_place("In a Shootout")
        elif show_activity and in_melee:
            details, short_place_details = _with_place("In a Fight")
        elif show_activity and on_call:
            details, short_place_details = _with_place("On a Phone Call")
        elif show_activity and phone_ringing:
            details, short_place_details = _with_place("Incoming Call")
        elif show_activity and phone_open:
            details, short_place_details = _with_place(f"Using {phone_app}" if phone_app else "On the Phone")
        elif show_activity and mod_activity:
            details, short_place_details = _with_place(mod_activity)
        elif show_activity and in_race:
            if show_vehicle and veh_name and activity_label != "Riding as Passenger":
                race_phrase = format_vehicle_phrase("Racing", veh_name)
                if show_location and region:
                    full_race = f"{race_phrase} in {region}"
                    if len(full_race) <= MAX_COMPACT_LINE:
                        details = full_race
                        short_place_details = race_phrase
                    else:
                        details = race_phrase
                        region_moved_to_state = True
                else:
                    details = race_phrase
            else:
                details, short_place_details = _with_place("Racing", allow_precise=False)
        elif show_mission and online and in_mission:
            if show_location and precise_place:
                details = f"On a Mission at {format_precise_place(precise_place, region)}"
                short_place_details = f"On a Mission at {PLACE_NAME_ALIASES.get(precise_place, precise_place)}"
            elif show_location and region:
                details = f"On a Mission in {region}"
            else:
                details = "On a Mission"
        elif show_activity and (in_mod_shop or (precise_place and in_vehicle and _is_mod_shop_place(precise_place))):
            if show_vehicle and veh_name:
                cust_phrase = f"Customizing {_indefinite_article(veh_name)} {veh_name}"
                if show_location and precise_place and short_place and len(f"{cust_phrase} at {short_place}") <= MAX_COMPACT_LINE + 4:
                    details, short_place_details = f"{cust_phrase} at {short_place}", cust_phrase
                elif show_location and region and len(f"{cust_phrase} in {region}") <= MAX_COMPACT_LINE + 4:
                    details, short_place_details = f"{cust_phrase} in {region}", cust_phrase
                else:
                    details, short_place_details = cust_phrase, cust_phrase
                    if show_location and region:
                        region_moved_to_state = True
            elif show_location and precise_place and short_place and len(f"Customizing at {short_place}") <= MAX_COMPACT_LINE + 4:
                details, short_place_details = f"Customizing at {short_place}", "Customizing a Vehicle"
            elif show_location and region and len(f"Customizing a Vehicle in {region}") <= MAX_COMPACT_LINE + 4:
                details, short_place_details = f"Customizing a Vehicle in {region}", "Customizing a Vehicle"
            else:
                details, short_place_details = "Customizing a Vehicle", "Customizing a Vehicle"
        elif precise_place and _is_garage_place(precise_place) and (interior_id > 0 or (in_vehicle and speed_mph_val <= 2)):
            if short_place.lower() == "garage":
                details = f"In a Garage in {region}" if region else "In a Garage"
                short_place_details = "In a Garage"
            else:
                details = f"In {format_precise_place(precise_place, region)}"
                short_place_details = f"In {short_place}"
        elif precise_place and in_vehicle and _is_car_wash_place(precise_place):
            details = f"At {format_precise_place(precise_place, region)}"
            short_place_details = f"At {short_place}"
        elif precise_place and not in_vehicle and interior_id > 0 and show_activity and _is_gun_store_place(precise_place):
            if short_place and short_place.lower() != "gun store" and len(f"Buying Guns at {short_place}") <= MAX_COMPACT_LINE + 4:
                details, short_place_details = f"Buying Guns at {short_place}", "Buying Guns"
            elif region:
                details, short_place_details = f"Buying Guns in {region}", "Buying Guns"
            else:
                details, short_place_details = "Buying Guns", "Buying Guns"
        elif precise_place and not in_vehicle and interior_id > 0 and show_activity and _is_clothing_store_place(precise_place):
            if short_place and short_place.lower() not in ("clothes store", "shoe store") and len(f"Shopping for Clothes at {short_place}") <= MAX_COMPACT_LINE + 4:
                details, short_place_details = f"Shopping for Clothes at {short_place}", "Shopping for Clothes"
            elif region:
                details, short_place_details = f"Shopping for Clothes in {region}", "Shopping for Clothes"
            else:
                details, short_place_details = "Shopping for Clothes", "Shopping for Clothes"
        elif precise_place and activity_label not in ("Diving", "Swimming", "Boating", "Skydiving", "Parachuting", "Flying", "Riding", "Cycling"):
            details = f"At {format_precise_place(precise_place, region)}"
            short_place_details = f"At {PLACE_NAME_ALIASES.get(precise_place, precise_place)}"
        elif show_activity and show_vehicle and veh_name and activity_label != "Riding as Passenger":
            eff_verb = "Flying" if (veh_verb == "Flying" or activity_label == "Flying") else (veh_verb or "Driving")
            veh_phrase = format_vehicle_phrase(eff_verb, veh_name)
            prep = "over" if eff_verb == "Flying" else "in"
            if show_location and region:
                # Avoid awkward double-"in" ("Boating in a Jetmax in Capri") by placing region on line 2
                full_veh = f"{veh_phrase} {prep} {region}"
                if eff_verb != "Boating" and len(full_veh) <= MAX_COMPACT_LINE:
                    details = full_veh
                    short_place_details = veh_phrase
                else:
                    details = veh_phrase
                    region_moved_to_state = True
            else:
                details = veh_phrase
        elif show_activity and activity_label:
            if show_location and region:
                if activity_label == "Flying":
                    details = f"Flying over {region}"
                elif activity_label == "Skydiving":
                    details = f"Skydiving over {region}"
                elif activity_label == "Parachuting":
                    details = f"Parachuting over {region}"
                elif activity_label == "Boating":
                    details = "Boating on the Ocean" if region == "Leonida" else f"Boating in {region}"
                elif activity_label == "Diving":
                    details = "Diving in the Ocean" if region == "Leonida" else f"Diving in {region}"
                elif activity_label == "Swimming":
                    details = "Swimming in the Ocean" if region == "Leonida" else f"Swimming in {region}"
                elif activity_label == "Driving":
                    details = f"Driving in {region}"
                elif activity_label == "Riding":
                    details = f"Riding in {region}"
                elif activity_label == "Cycling":
                    details = f"Cycling in {region}"
                elif activity_label == "Riding as Passenger":
                    details = f"Riding in {region}"
                else:
                    details = f"Exploring {region}"
            else:
                details = "Exploring Leonida" if activity_label == "On Foot" else activity_label
        elif show_location and region:
            details = f"In {region}"
        else:
            details = "Exploring Leonida"

        if char_label and char_label.lower() not in details.lower():
            with_char = f"{details} as {char_label}"
            if len(with_char) <= MAX_COMPACT_LINE:
                details = with_char
            elif short_place_details and len(f"{short_place_details} as {char_label}") <= MAX_COMPACT_LINE:
                if show_location and region and region.lower() not in short_place_details.lower():
                    region_moved_to_state = True
                details = f"{short_place_details} as {char_label}"
            else:
                char_moved_to_state = True

    if not in_menu_override and not wasted and not busted and show_speed and show_activity and online and vise_live and vise_live.get("in_vehicle"):
        spd = vise_live.get("speed_mph", 0) if use_mph else vise_live.get("speed_kph", 0)
        unit = "MPH" if use_mph else "KM/H"
        with_spd = f"{details} ({spd} {unit})"
        if len(with_spd) > MAX_COMPACT_LINE + 2 and short_place_details and len(f"{short_place_details} ({spd} {unit})") <= MAX_COMPACT_LINE + 2:
            if show_location and region and region.lower() not in short_place_details.lower():
                region_moved_to_state = True
            details = f"{short_place_details} ({spd} {unit})"
        else:
            details = with_spd

    # --- Bottom line (state): story progress, wanted, radio, clock, weather, and live cash at the end ---
    # Keep live cash visible while paused ("In Menu"); only hide on Main Menu / Loading before a save is active.
    money_str = ""
    if not in_main_or_boot and not loading and show_money and online and vise_live:
        raw_money = vise_live.get("money")
        if isinstance(raw_money, (int, float)) and not isinstance(raw_money, bool) and raw_money >= 0:
            money_str = f"${int(raw_money):,}"

    bot_parts: list[str] = []
    if not in_menu_override and show_activity and mod_state:
        bot_parts.append(mod_state)
    if not in_menu_override and show_multiplayer and mod_server_name:
        if not mod_state or mod_server_name.lower() not in mod_state.lower():
            bot_parts.append(mod_server_name)
    if not in_menu_override and show_multiplayer and (hosting_sixm_server or bool(vise_live and vise_live.get("hosting_sixm_server"))):
        if not mod_state or "sixm" not in mod_state.lower():
            bot_parts.append("Hosting SixM Server")
    if (
        online
        and not in_menu_override
        and show_multiplayer
        and detect_mods
        and not mod_details
        and not mod_state
        and not mod_server_name
        and not hosting_sixm_server
        and detected_mods
        and "4-Players Co-op" in detected_mods
    ):
        bot_parts.append("Co-op")
    if region_moved_to_state and region:
        bot_parts.append(region)
    if char_moved_to_state and char_label:
        bot_parts.append(char_label)

    # Compact "Chapter X" -> "Ch. X" when Line 2 has multiple items so more fits in Discord's ~35-char card
    eff_chapter_label = chapter_label
    has_other_state = bool(
        bot_parts
        or (show_mission and eff_mission)
        or (not in_menu_override and show_wanted and wanted > 0)
        or money_str
    )
    if eff_chapter_label and has_other_state:
        eff_chapter_label = f"Ch. {story_chapter}"

    if eff_chapter_label and show_mission and eff_mission and show_progress and completion_pct is not None:
        bot_parts.append(eff_chapter_label)
        bot_parts.append(f"{eff_mission} ({completion_pct:.1f}%)")
    elif eff_chapter_label and show_mission and eff_mission:
        bot_parts.append(eff_chapter_label)
        bot_parts.append(eff_mission)
    elif eff_chapter_label and show_progress and completion_pct is not None:
        bot_parts.append(f"{eff_chapter_label} ({completion_pct:.1f}%)")
    elif eff_chapter_label:
        bot_parts.append(eff_chapter_label)
    elif show_mission and eff_mission and show_progress and completion_pct is not None:
        bot_parts.append(f"{eff_mission} ({completion_pct:.1f}%)")
    elif show_mission and eff_mission:
        bot_parts.append(eff_mission)
    elif show_progress and completion_pct is not None:
        bot_parts.append(f"{completion_pct:.1f}% Complete")

    if not in_menu_override and show_wanted and wanted > 0:
        stars = "★" * min(5, wanted)
        bot_parts.append(f"{stars} Wanted")

    eff_radio_station = radio_station or mod_station
    if not in_menu_override and not wasted and not busted and (show_radio or radio_listening_mode) and eff_radio_station:
        bot_parts.append(f"♪ {eff_radio_station}")

    if show_clock and online and vise_live:
        ch = int(vise_live.get("clock_h", 0) or 0)
        cm = int(vise_live.get("clock_m", 0) or 0)
        bot_parts.append(format_clock(ch, cm, use_12h_clock))

    if not in_menu_override and show_weather and weather_label:
        bot_parts.append(weather_label)

    if bool(display_cfg.get("show_fps", False)) and online and vise_live:
        try:
            fps_val = int(vise_live.get("fps") or 0)
        except (TypeError, ValueError):
            fps_val = 0
        if 1 <= fps_val <= 500:
            bot_parts.append(f"{fps_val} FPS")

    # Place live cash LAST: keep it at the end of Line 2 when it fits comfortably (<= 34 chars),
    # or tuck it onto the end of Line 1 if Line 2 would truncate it and Line 1 has room.
    if money_str:
        cand_state = " • ".join(bot_parts + [money_str]) if bot_parts else money_str
        cand_details = f"{details} • {money_str}"
        if len(cand_state) > MAX_COMPACT_LINE + 1 and len(cand_details) <= MAX_COMPACT_LINE:
            details = cand_details
        else:
            bot_parts.append(money_str)

    if not bot_parts and detected_runner in ("ps5_leonida", "ps5_etahen"):
        bot_parts.append("Playing on PS5")
    elif not bot_parts and detected_runner == "kyty_ps5":
        bot_parts.append("Playing on KytyPS5")

    state = " • ".join(bot_parts) if bot_parts else None

    # Optional Discord "Listening to <Song>" mode, Song Cover Art, and/or Song Link Button
    # Supports both stock Leonida radio tracks and custom radio/Spotify/music mods via Mod-to-Mod API.
    listening_active = False
    song_info: Optional[tuple[str, str, float]] = None
    using_mod_song = False
    using_custom_radio_song = False
    can_show_music = bool(
        (radio_listening_mode or show_song_cover_art or show_song_button)
        and online and vise_live
        and not in_menu_override and not paused and not loading and not initial_loading
        and not wasted and not busted and not switching_char and activity_label != "In a Cutscene"
    )
    if can_show_music and mod_song:
        try:
            m_dur = float(vise_live.get("mod_song_duration", 0.0) or 0.0)
        except (TypeError, ValueError):
            m_dur = 0.0
        song_info = (mod_song, mod_artist, m_dur)
        using_mod_song = True
        if radio_listening_mode:
            listening_active = True
    elif can_show_music and radio_is_custom and cr_song_title:
        song_info = (cr_song_title, cr_song_artist, cr_dur_s)
        using_custom_radio_song = True
        if radio_listening_mode:
            listening_active = True
    elif can_show_music and radio_station and not radio_is_custom:
        song_info = lookup_radio_track(
            radio_tracks,
            vise_live.get("radio_track_hash", 0),
            vise_live.get("radio_song_text_hash", 0),
        )
        if radio_listening_mode and song_info is not None:
            listening_active = True

    if listening_active and song_info is not None:
        song_title, song_artist, catalog_dur = song_info
        active_station_label = (mod_station or "Custom Radio") if using_mod_song else (radio_station or "Custom Radio")
        activity: dict[str, Any] = {
            "type": 2,
            "status_display_type": 2,
            "details": song_title[:128],
        }
        # In Discord LISTENING cards, `state` is line 2 (Artist) and `assets.large_text` is
        # visibly rendered as line 3 (Station / Album), so keep station out of `state` when
        # an artist is present to avoid showing the station name twice.
        if song_artist:
            activity["state"] = song_artist[:128]
        elif active_station_label:
            activity["state"] = active_station_label[:128]
        if show_elapsed:
            try:
                if using_mod_song:
                    t_pos = float(vise_live.get("mod_song_elapsed", 0.0) or 0.0) if vise_live else 0.0
                    t_dur = float(vise_live.get("mod_song_duration", 0.0) or 0.0) if vise_live else 0.0
                elif using_custom_radio_song:
                    t_pos = cr_pos_s if cr_playing else -1.0
                    t_dur = cr_dur_s if cr_playing else 0.0
                else:
                    t_pos = float(vise_live.get("radio_track_time", 0.0) or 0.0) if vise_live else 0.0
                    t_dur = float(vise_live.get("radio_track_duration", 0.0) or 0.0) if vise_live else 0.0
            except (TypeError, ValueError):
                t_pos, t_dur = 0.0, 0.0
            if t_dur <= 5.0 and catalog_dur > 5.0 and (not using_custom_radio_song or cr_playing):
                t_dur = catalog_dur
            if t_dur > 5.0 and 0.0 <= t_pos <= (t_dur + 5.0):
                now_f = time.time()
                est_start = int(now_f - t_pos)
                est_end = int(est_start + t_dur)
                song_key = (song_title, song_artist, active_station_label, is_demo)
                if track_clock is not None:
                    if track_clock.get("key") != song_key or abs(est_start - int(track_clock.get("start", 0))) > 4:
                        track_clock["key"] = song_key
                        track_clock["start"] = est_start
                        track_clock["end"] = est_end
                    start_ts = int(track_clock["start"])
                    end_ts = int(track_clock["end"])
                else:
                    start_ts, end_ts = est_start, est_end
                activity["timestamps"] = {"start": start_ts, "end": end_ts}
            else:
                activity["timestamps"] = {"start": session_start}
    else:
        if track_clock is not None:
            track_clock["key"] = None
        activity = {
            "type": 0,
            "details": details[:128],
        }
        if state:
            activity["state"] = state[:128]
        if show_elapsed:
            activity["timestamps"] = {"start": session_start}

    if show_multiplayer and online and not in_menu_override and not is_demo and activity.get("type") != 2 and vise_live:
        raw_ps = vise_live.get("mod_party_size")
        if raw_ps is None:
            raw_ps = vise_live.get("party_size")
        raw_pm = vise_live.get("mod_party_max")
        if raw_pm is None:
            raw_pm = vise_live.get("party_max")
        if (
            isinstance(raw_ps, int)
            and not isinstance(raw_ps, bool)
            and isinstance(raw_pm, int)
            and not isinstance(raw_pm, bool)
            and 1 <= raw_ps <= raw_pm <= 1024
        ):
            party_seed = f"{session_start}:{mod_server_name or 'mp'}"
            party_id = hashlib.sha256(party_seed.encode("utf-8")).hexdigest()[:16]
            activity["party"] = {"id": party_id, "size": [raw_ps, raw_pm]}

    show_character_icon = bool(display_cfg.get("show_character_icon", True))
    use_official_app = bool(display_cfg.get("use_official_app_id", False))
    demo_opt = vise_live.get("demo_icon_option") if (vise_live and vise_live.get("demo")) else None
    raw_opt = demo_opt if isinstance(demo_opt, (int, float)) and 1 <= int(demo_opt) <= 6 else display_cfg.get("icon_option", 1)
    icon_option = int(raw_opt) if isinstance(raw_opt, (int, float)) and 1 <= int(raw_opt) <= 6 else 1
    custom_imgs = custom_images if isinstance(custom_images, dict) else {}

    assets: dict[str, str] = {}
    imgs = [
        str(assets_cfg.get("large_image_1") or assets_cfg.get("large_image") or "").strip(),
        str(assets_cfg.get("large_image_2") or "").strip(),
        str(assets_cfg.get("large_image_3") or "").strip(),
        str(assets_cfg.get("large_image_4") or "").strip(),
    ]
    large_hover = str(assets_cfg.get("large_text") or "").strip()
    demo_runner = bool(is_demo and vise_live and vise_live.get("demo_show_runner_logo"))
    eff_runner = detected_runner or ("larp" if demo_runner else None)
    runner_meta = (runners_cfg or {}).get(eff_runner) if eff_runner else None
    if not isinstance(runner_meta, dict):
        runner_meta = None
    show_runner_logo = demo_runner if is_demo else bool(display_cfg.get("show_runner_logo", False))

    chosen_large = ""
    if show_song_cover_art and song_info is not None and not in_menu_override:
        cover_url = get_song_cover_url(song_info[0], song_info[1])
        if cover_url:
            chosen_large = cover_url
            if not listening_active:
                large_hover = f"{song_info[0]} — {song_info[1]}" if song_info[1] else song_info[0]
    if not chosen_large and not use_official_app and listening_active and radio_station_icon and radio_station:
        rad_imgs = assets_cfg.get("radio_images") or {}
        slug = re.sub(r"[^a-z0-9]+", "_", radio_station.lower()).strip("_")
        chosen_large = str(rad_imgs.get(slug) or rad_imgs.get(radio_station) or "").strip()
    if not chosen_large and not use_official_app and is_console_game and not in_menu_override:
        mg_imgs = assets_cfg.get("minigame_images") or {}
        mg_low = minigame.lower()
        mg_key = ""
        mg_title = ""
        if "tenebrae" in mg_low:
            mg_key, mg_title = "tenebrae_lux", "Tenebrae Lux • JoySystem"
        elif "street trash" in mg_low:
            mg_key, mg_title = "street_trash_3", "Street Trash III • JoySystem"
        elif "time jackers" in mg_low:
            mg_key, mg_title = "time_jackers", "Time Jackers: Rewind • JoySystem"
        if mg_key:
            chosen_large = str(mg_imgs.get(mg_key) or "").strip()
            if chosen_large and mg_title:
                large_hover = mg_title
    if not chosen_large and show_runner_logo and runner_meta:
        r_img = str(runner_meta.get("image") or "").strip()
        r_fb = str(runner_meta.get("fallback_image") or "").strip()
        if use_official_app:
            # Only external https:// URLs work on Discord's official GTA VI app entry
            r_img = r_img if r_img.startswith("https://") else (r_fb if r_fb.startswith("https://") else "")
        elif not r_img:
            r_img = r_fb
        if r_img:
            chosen_large = r_img
            r_name = str(runner_meta.get("name") or detected_runner or "").strip()
            if r_name:
                large_hover = f"Running on {r_name} • Grand Theft Auto VI"
    if not chosen_large and icon_option == 6:
        c_large = str(custom_imgs.get("large") or "").strip()
        if _is_valid_custom_image_url(c_large):
            chosen_large = c_large
    if not chosen_large and not use_official_app and icon_option == 5 and online and region and not in_menu_override and not is_console_game:
        r_imgs = assets_cfg.get("region_images") or {}
        r_key = region_postcard
        if not r_key:
            r_low = region.lower()
            if any(k in r_low for k in ("key", "strait")):
                r_key = "leonida_keys"
            elif any(k in r_low for k in ("grassriver", "watson")):
                r_key = "grassrivers"
            elif "gellhorn" in r_low:
                r_key = "port_gellhorn"
            elif "ambrosia" in r_low:
                r_key = "ambrosia"
            elif any(k in r_low for k in ("kalaga", "northern")):
                r_key = "mount_kalaga"
            elif any(k in r_low for k in ("vice", "beach", "waning", "south coast", "hamlet")):
                r_key = "vice_city"
        if r_key:
            chosen_large = str(r_imgs.get(r_key) or "").strip()
            if chosen_large:
                large_hover = f"{region} • Grand Theft Auto VI"
    if not chosen_large and not use_official_app:
        idx_img = icon_option - 1 if 1 <= icon_option <= len(imgs) else 0
        chosen_large = imgs[idx_img] or next((x for x in imgs if x), "")
    if chosen_large:
        assets["large_image"] = _normalize_discord_image_url(chosen_large)
        if listening_active:
            song_has_artist = bool(song_info and song_info[1])
            st_lbl = (mod_station or "Custom Radio") if using_mod_song else radio_station
            if st_lbl and song_has_artist:
                large_hover = st_lbl
            else:
                large_hover = "Grand Theft Auto VI Radio"
        if large_hover:
            assets["large_text"] = large_hover[:128]

    # Small image badge: Jason & Lucia duo when traveling together, else active character
    # Skipped when using Discord's official GTA VI entry unless using an external https:// custom portrait URL.
    # Character portrait presets apply across Jason, Lucia & Together as a unified set.
    char_imgs = assets_cfg.get("character_images") or {}
    try:
        char_style = int(display_cfg.get("character_icon_style", 1) or 1)
    except (TypeError, ValueError):
        char_style = 1
    if char_style not in (1, 2, 3, 4, 5, 6):
        char_style = 1
    # Preset 1 (Default) requests jason/lucia/together; Preset 2 (Alternate) requests *_alt artwork.
    char_style_suffix = {1: "", 2: "_alt", 3: "_cutesie", 4: "_mog", 5: "_aesthetic", 6: ""}[char_style]
    small_img = ""
    small_txt = ""
    if show_character_icon and protagonist.lower() in ("jason", "lucia"):
        p_low = protagonist.lower()
        solo_character_icon = bool(display_cfg.get("solo_character_icon", False))
        if char_style == 6:
            c_tog = str(custom_imgs.get("together") or "").strip()
            c_solo = str(custom_imgs.get(p_low) or "").strip()
            if together and not solo_character_icon:
                if _is_valid_custom_image_url(c_tog):
                    small_img = c_tog
                    small_txt = "Jason & Lucia together"
                elif _is_valid_custom_image_url(c_solo):
                    small_img = c_solo
                    small_txt = "Jason & Lucia together"
            elif _is_valid_custom_image_url(c_solo):
                small_img = c_solo
                small_txt = f"Playing as {protagonist}"
        if not small_img and not use_official_app:
            if together and not solo_character_icon:
                duo_img = str(char_imgs.get("together" + char_style_suffix) or char_imgs.get("together") or "").strip()
                if duo_img:
                    small_img = duo_img
                    small_txt = "Jason & Lucia together"
                else:
                    small_img = str(char_imgs.get(p_low + char_style_suffix) or char_imgs.get(p_low) or "").strip()
                    if small_img:
                        small_txt = "Jason & Lucia together"
            else:
                small_img = str(char_imgs.get(p_low + char_style_suffix) or char_imgs.get(p_low) or "").strip()
                if small_img:
                    small_txt = f"Playing as {protagonist}"
    if not use_official_app and not small_img:
        small_img = str(assets_cfg.get("fallback_small_image") or assets_cfg.get("small_image") or "").strip()
        small_txt = str(assets_cfg.get("fallback_small_text") or assets_cfg.get("small_text") or "").strip()
    if small_img:
        assets["small_image"] = _normalize_discord_image_url(small_img)
        if small_txt:
            if money_str and money_str not in small_txt:
                small_txt = f"{small_txt} • {money_str}"
            assets["small_text"] = small_txt[:128]

    if assets:
        activity["assets"] = assets

    if not (vise_live and vise_live.get("demo_hide_buttons")):
        valid_buttons: list[dict[str, str]] = []
        if buttons_cfg:
            btn_toggles = [
                bool(display_cfg.get("show_button_1", True)),
                bool(display_cfg.get("show_button_2", False)) or (is_demo and bool(vise_live and vise_live.get("demo_show_button_2"))),
            ]
            use_runner_btn2 = bool(display_cfg.get("button_2_use_runner", True))
            effective_buttons: list[Any] = list(buttons_cfg[:2])
            if use_runner_btn2 and runner_meta:
                r_lbl = str(runner_meta.get("button_label") or "").strip()
                r_url = str(runner_meta.get("button_url") or "").strip()
                if r_lbl and r_url.startswith(("http://", "https://")):
                    while len(effective_buttons) < 2:
                        effective_buttons.append({})
                    effective_buttons[1] = {"label": r_lbl, "url": r_url}
            for idx, btn in enumerate(effective_buttons[:2]):
                if not btn_toggles[idx] or not isinstance(btn, dict):
                    continue
                label = str(btn.get("label") or "").strip()[:32]
                url = str(btn.get("url") or "").strip()
                if label and url.startswith(("http://", "https://")) and "YOUR_USERNAME" not in url:
                    valid_buttons.append({"label": label, "url": url})
        # Optional Song Link Button (separate toggle; shows whenever a stock or custom-mod song is actively playing)
        if show_song_button and song_info is not None:
            if using_mod_song and mod_song_url:
                btn_lbl = f"Listen on {mod_station}" if mod_station else "Listen to Song"
                song_btn: Optional[dict[str, str]] = {"label": btn_lbl[:32], "url": mod_song_url}
            else:
                song_btn = build_song_button(song_info[0], song_info[1], song_button_service)
            if song_btn:
                if len(valid_buttons) < 2:
                    valid_buttons.append(song_btn)
                else:
                    valid_buttons[1] = song_btn
        if valid_buttons:
            activity["buttons"] = valid_buttons

    return activity


# ---------------------------------------------------------------------------
# Interactive terminal config menu (`--config`)
# ---------------------------------------------------------------------------


SETTINGS_PRESETS: dict[str, dict[str, Any]] = {
    "default": {
        "show_mission": True, "show_chapter": True, "show_progress": False, "show_location": True, "show_precise_location": True,
        "show_character": False, "show_character_icon": True, "icon_option": 1, "use_official_app_id": False, "show_runner_logo": False,
        "show_activity": True, "show_vehicle": True, "show_menu_state": True, "show_button_1": True,
        "show_button_2": False, "button_2_use_runner": True, "show_wanted": True, "show_radio": True,
        "radio_listening_mode": True, "radio_station_icon": True, "show_song_cover_art": False, "show_song_button": False, "song_button_service": 1,
        "show_clock": False, "use_12h_clock": True, "show_weather": False, "show_money": False, "show_speed": False,
        "show_fps": False, "show_elapsed": True, "use_mph": True,
    },
    "minimal": {
        "show_mission": False, "show_chapter": False, "show_progress": False, "show_location": True, "show_precise_location": False,
        "show_character": False, "show_character_icon": False, "icon_option": 1, "show_runner_logo": False,
        "show_activity": True, "show_vehicle": False, "show_menu_state": True, "show_button_1": False,
        "show_button_2": False, "button_2_use_runner": True, "show_wanted": False, "show_radio": False,
        "radio_listening_mode": False, "radio_station_icon": False, "show_song_cover_art": False, "show_song_button": False, "song_button_service": 1,
        "show_clock": False, "use_12h_clock": True, "show_weather": False, "show_money": False, "show_speed": False,
        "show_fps": False, "show_elapsed": True, "use_mph": True,
    },
    "max": {
        "show_mission": True, "show_chapter": True, "show_progress": True, "show_location": True, "show_precise_location": True,
        "show_character": True, "show_character_icon": True, "icon_option": 5, "show_runner_logo": False,
        "show_activity": True, "show_vehicle": True, "show_menu_state": True, "show_button_1": True,
        "show_button_2": True, "button_2_use_runner": True, "show_wanted": True, "show_radio": True,
        "radio_listening_mode": True, "radio_station_icon": True, "show_song_cover_art": True, "show_song_button": True, "song_button_service": 1,
        "show_clock": True, "use_12h_clock": True, "show_weather": True, "show_money": True, "show_speed": True,
        "show_fps": True, "show_elapsed": True, "use_mph": True,
    },
    "streamer": {
        "show_mission": False, "show_chapter": False, "show_progress": False, "show_location": True, "show_precise_location": False,
        "show_character": False, "show_character_icon": True, "icon_option": 1, "show_runner_logo": False,
        "show_activity": True, "show_vehicle": True, "show_menu_state": True, "show_button_1": True,
        "show_button_2": False, "button_2_use_runner": True, "show_wanted": True, "show_radio": False,
        "radio_listening_mode": False, "radio_station_icon": False, "show_song_cover_art": False, "show_song_button": False, "song_button_service": 1,
        "show_clock": False, "use_12h_clock": True, "show_weather": False, "show_money": False, "show_speed": False,
        "show_fps": False, "show_elapsed": True, "use_mph": True,
    },
}


def run_config_menu(config_path: Path) -> None:
    cfg = load_config(config_path)
    toggles = [
        ("enabled", "Enable Discord RPC"),
        ("use_official_app_id", "Use Official Discord GTA VI Entry (Recent Activity; hides custom icons)"),
        ("show_mission", "Show Mission / Free Roam (Live via VISE + Save Fallback)"),
        ("show_chapter", "Show Story Chapter (Chapter 1-5, Live via VISE)"),
        ("show_progress", "Show Story Progress %"),
        ("show_location", "Show World Location (Leonida Region)"),
        ("show_precise_location", "Show Precise Location (Houses, Shops & Landmarks)"),
        ("show_character", "Show Character Text (Jason / Lucia)"),
        ("show_character_icon", "Show Character Small Icon (Jason / Lucia)"),
        ("solo_character_icon", "Solo Portrait Only (Hide Together Portrait)"),
        ("show_runner_logo", "Use Runner Logo as Big Icon (If Available)"),
        ("show_activity", "Show Activity (Driving / On Foot / Flying / Minigames)"),
        ("show_vehicle", "Show Vehicle Name (e.g. Driving a Banshee)"),
        ("show_menu_state", "Show Paused / Main Menu / Loading State"),
        ("show_button_1", "Show Profile Button 1 (Mod Link)"),
        ("show_button_2", "Show Profile Button 2 (Runner / VISE Link)"),
        ("button_2_use_runner", "Button 2: Link to Detected Runner (off = VISE)"),
        ("show_wanted", "Show Wanted Stars"),
        ("show_radio", "Show Radio Station (When Playing)"),
        ("radio_listening_mode", "Listening To Radio Song (Discord 'Listening' Mode)"),
        ("radio_station_icon", "Use Radio Station Logo as Big Icon (Listening Mode)"),
        ("show_song_cover_art", "Use Song Cover Art as Big Icon (Radio — fetches online)"),
        ("show_song_button", "Show Song Link Button (When Radio Song Playing)"),
        ("show_elapsed", "Show Elapsed Session Timer"),
        ("show_clock", "Show In-Game Clock"),
        ("use_12h_clock", "Clock Format: 12-Hour (off = 24-Hour)"),
        ("show_weather", "Show Live Leonida Weather"),
        ("show_money", "Show Cash / Money Balance (Wallet + Bank)"),
        ("show_speed", "Show Vehicle Speed"),
        ("use_mph", "Speed Units: MPH (off = KM/H)"),
        ("show_fps", "Show Live FPS (Smoothed GTA VI Frame Rate)"),
        ("show_multiplayer", "Show Multiplayer Server & Party Size"),
        ("detect_mods", "Detect Co-op & Trainer Mods (4-Players Co-op / Menyoo / Kerosene)"),
        ("share_active_player_ping", "Count Me in 'Playing Now' on Website (Anonymous, Zero Game Impact)"),
    ]

    while True:
        assets = cfg["assets"]
        char_imgs = assets.setdefault("character_images", {"jason": "", "lucia": "", "together": ""})
        cur_opt = int(cfg["display"].get("icon_option", 1))
        if cur_opt not in (1, 2, 3, 4, 5, 6):
            cur_opt = 1
        print("\n=== GTA VI Discord RPC Config ===")
        app_id = cfg.get("application_id") or "(NOT SET)"
        print(f"  [A] Discord Application ID   : {app_id}")
        print(f"  [I] GTA VI Icon Option 1     : {assets.get('large_image_1') or '(none)'}  [{assets.get('large_label_1', 'Full Logo')}]")
        print(f"  [O] GTA VI Icon Option 2     : {assets.get('large_image_2') or '(none)'}  [{assets.get('large_label_2', 'VI Logo')}]")
        print(f"  [P] GTA VI Icon Option 3     : {assets.get('large_image_3') or '(none)'}  [{assets.get('large_label_3', 'Cover Art')}]")
        print(f"  [K] GTA VI Icon Option 4     : {assets.get('large_image_4') or '(none)'}  [{assets.get('large_label_4', 'Mono VI')}]")
        opt_names = {1: "Full Logo", 2: "VI Logo", 3: "Cover Art", 4: "Mono VI", 5: "Dynamic Region Postcards", 6: "Custom Image"}
        print(f"  [C] Active Large Icon        : Option {cur_opt} ({opt_names.get(cur_opt)})  (cycle 1 -> 6)")
        cur_cstyle = int(cfg["display"].get("character_icon_style", 1) or 1)
        if cur_cstyle not in (1, 2, 3, 4, 5, 6):
            cur_cstyle = 1
        cstyle_names = {1: "Default", 2: "Alternate", 3: "Cutesie", 4: "Mog", 5: "Aesthetic", 6: "Custom"}
        print(f"  [E] Character Portrait Style : {cstyle_names.get(cur_cstyle)}  (cycle: Default / Alternate / Cutesie / Mog / Aesthetic / Custom)")
        c_imgs = cfg.setdefault("custom_images", dict(DEFAULT_CONFIG["custom_images"]))
        c_set_cnt = sum(1 for k in CUSTOM_IMAGE_SLOTS if _is_valid_custom_image_url(str(c_imgs.get(k) or "")))
        print(f"  [D] Web Dashboard            : Open live settings, diagnostics & presets in browser")
        print(f"  [Y] Custom Image Studio      : Open drag-and-drop uploader & cropper in browser ({c_set_cnt}/4 slots set)")
        print(f"  [T] Large Image hover text   : {assets.get('large_text') or '(none)'}")
        print(f"  [J] Jason small icon key/URL : {char_imgs.get('jason') or '(none)'}")
        print(f"  [F] Lucia small icon key/URL : {char_imgs.get('lucia') or '(none)'}")
        print(f"  [B] Both (Together) key/URL  : {char_imgs.get('together') or '(none)'}")
        btns = cfg.setdefault("buttons", [])
        b1 = btns[0] if len(btns) > 0 and isinstance(btns[0], dict) else {"label": "", "url": ""}
        b2 = btns[1] if len(btns) > 1 and isinstance(btns[1], dict) else {"label": "", "url": ""}
        print(f"  [U] Button 1                 : {b1.get('label') or '(none)'} -> {b1.get('url') or '(off)'}")
        print(f"  [V] Button 2                 : {b2.get('label') or '(none)'} -> {b2.get('url') or '(off)'}")
        cur_svc = normalize_song_service(cfg["display"].get("song_button_service", 1))
        print(f"  [G] Song Button Platform     : {SONG_BUTTON_SERVICES[cur_svc][0]}  (cycle 1 -> 5)")
        cur_rc = int(cfg["display"].get("real_car_names", 1) or 1)
        if cur_rc not in (1, 2, 3):
            cur_rc = 1
        print(f"  [N] Real Car Names           : {REAL_CAR_NAMES_LABELS[cur_rc]}  (cycle: Auto / Always On / Off)")
        print(f"  [M] Prefer in-game VISE menu toggles: {'ON' if cfg.get('prefer_ingame_menu_toggles', True) else 'OFF'}")
        print(f"  [W] Auto-check for updates   : {'ON' if cfg.get('check_updates', True) else 'OFF'}  (current: v{APP_VERSION})")
        print(f"  [H] Auto data hotfixes       : {'ON' if cfg.get('auto_hotfixes', True) else 'OFF'}  (links, runners, locations & radio metadata only)")
        ps5_c = cfg.setdefault("ps5", dict(DEFAULT_CONFIG["ps5"]))
        ps5_lbl = f"ON ({ps5_c.get('ip') or 'no IP set'}, FTP:{ps5_c.get('ftp_port', 1337)})" if ps5_c.get("enabled") else "OFF"
        print(f"  [Z] PS5 Beta LAN Bridge      : {ps5_lbl}")
        lr_c = deep_merge(DEFAULT_CONFIG["lan_relay"], cfg.get("lan_relay") if isinstance(cfg.get("lan_relay"), dict) else {})
        lr_mode = str(lr_c.get("mode") or "local").lower()
        if lr_mode == "receive":
            lr_pin = normalize_pairing_pin(lr_c.get("pin")) or "(auto on start)"
            lr_lbl = f"RECEIVE (port:{lr_c.get('port', 47620)}, PIN:{lr_pin})"
        elif lr_mode == "send":
            lr_tgt = lr_c.get("target_ip") or ("auto-discover" if lr_c.get("auto_discover", True) else "no target")
            lr_pin_lbl = "set" if normalize_pairing_pin(lr_c.get("pin")) else "NOT SET"
            lr_lbl = f"SEND (-> {lr_tgt}:{lr_c.get('target_port', 47620)}, PIN:{lr_pin_lbl})"
        else:
            lr_lbl = "Local only (default)"
        print(f"  [L] LAN RPC Relay            : {lr_lbl}")
        cur_preset = str(cfg.get("active_preset", "default"))
        if cur_preset not in ("default", "minimal", "max", "streamer"):
            cur_preset = "default"
        print(f"  [X] Settings Preset          : {cur_preset.title()}  (Default [editable] / Minimal / Max / Streamer)")
        if cur_preset == "default":
            print("  [R] Restore Factory Defaults : Reset Default settings back to factory values")
        cached_upd = read_cached_update()
        if cached_upd and cached_upd.get("update_available"):
            print(f"\n  *** Update available: v{cached_upd['latest']} (you have v{APP_VERSION}) ***")
            print(f"      Download: {cached_upd.get('url', RELEASES_PAGE_URL)}")
        print()
        if cur_preset == "default":
            for idx, (key, label) in enumerate(toggles, 1):
                val = "ON " if cfg["display"].get(key, False) else "OFF"
                print(f"  [{idx:2d}] [{val}] {label}")
        else:
            val_en = "ON " if cfg["display"].get("enabled", True) else "OFF"
            val_off = "ON " if cfg["display"].get("use_official_app_id", False) else "OFF"
            print(f"  [ 1] [{val_en}] Enable Discord RPC")
            print(f"  [ 2] [{val_off}] Use Official Discord GTA VI Entry (Recent Activity; hides custom icons)")
            print(f"       (Preset '{cur_preset.title()}' is locked — press [X] -> default to edit individual toggles)")
        print("\n  [S] Save & Exit   [Q] Quit without saving")
        choice = input("\nSelect option: ").strip().lower()

        if choice == "q":
            print("Exited without saving.")
            return
        if choice == "s":
            save_config(config_path, cfg)
            print(f"Saved config to {config_path}")
            return
        if choice == "a":
            cfg["application_id"] = input("Enter Discord Application ID: ").strip()
        elif choice == "i":
            assets["large_image_1"] = input("Enter Icon Option 1 asset key or https:// URL (blank to clear): ").strip()
        elif choice == "o":
            assets["large_image_2"] = input("Enter Icon Option 2 asset key or https:// URL (blank to clear): ").strip()
        elif choice == "p":
            assets["large_image_3"] = input("Enter Icon Option 3 asset key or https:// URL (blank to clear): ").strip()
        elif choice == "k":
            assets["large_image_4"] = input("Enter Icon Option 4 asset key or https:// URL (blank to clear): ").strip()
        elif choice == "c":
            if cur_preset == "default":
                cfg["display"]["icon_option"] = (cur_opt % 6) + 1
                cfg["user_default_display"] = dict(cfg["display"])
            else:
                print("Switch preset to 'default' ([X]) to change individual icon settings.")
        elif choice == "e":
            cfg["display"]["character_icon_style"] = (cur_cstyle % 6) + 1
            if cur_preset == "default":
                cfg["user_default_display"] = dict(cfg["display"])
        elif choice == "d":
            save_config(config_path, cfg)
            run_custom_image_studio_cli(config_path, default_tab="settings")
            cfg = load_config(config_path)
        elif choice == "y":
            save_config(config_path, cfg)
            run_custom_image_studio_cli(config_path, default_tab="images")
            cfg = load_config(config_path)
        elif choice == "t":
            assets["large_text"] = input("Enter large image hover text: ").strip()
        elif choice == "j":
            char_imgs["jason"] = input("Enter Jason small icon asset key or https:// URL (blank to clear): ").strip()
        elif choice == "f":
            char_imgs["lucia"] = input("Enter Lucia small icon asset key or https:// URL (blank to clear): ").strip()
        elif choice == "b":
            char_imgs["together"] = input("Enter Jason & Lucia (Together) small icon asset key or https:// URL (blank to clear): ").strip()
        elif choice in ("u", "v"):
            idx_b = 0 if choice == "u" else 1
            while len(btns) <= idx_b:
                btns.append({"label": "", "url": ""})
            lbl = input(f"Button {idx_b + 1} label (max 32 chars, blank to clear): ").strip()[:32]
            url = input(f"Button {idx_b + 1} https:// URL (blank to disable): ").strip() if lbl else ""
            if url and not url.startswith(("http://", "https://")):
                print("Button URL must start with https:// or http:// — button not updated.")
            else:
                btns[idx_b] = {"label": lbl, "url": url[:512]}
                if idx_b == 1 and lbl and url:
                    cfg.setdefault("display", {})["button_2_use_runner"] = False
                    cfg["display"]["show_button_2"] = True
                    if cur_preset == "default":
                        cfg["user_default_display"] = dict(cfg["display"])
        elif choice == "g":
            if cur_preset == "default":
                cfg["display"]["song_button_service"] = (cur_svc % len(SONG_BUTTON_SERVICES)) + 1
                cfg["user_default_display"] = dict(cfg["display"])
            else:
                print("Switch preset to 'default' ([X]) to change Song Button platform.")
        elif choice == "n":
            cfg["display"]["real_car_names"] = (cur_rc % 3) + 1
            if cur_preset == "default":
                cfg["user_default_display"] = dict(cfg["display"])
        elif choice == "m":
            cfg["prefer_ingame_menu_toggles"] = not cfg.get("prefer_ingame_menu_toggles", True)
        elif choice == "w":
            cfg["check_updates"] = not cfg.get("check_updates", True)
        elif choice == "h":
            cfg["auto_hotfixes"] = not cfg.get("auto_hotfixes", True)
        elif choice == "z":
            ps5_c = cfg.setdefault("ps5", dict(DEFAULT_CONFIG["ps5"]))
            cur_ip = str(ps5_c.get("ip") or "")
            new_ip = input(f"PS5 local IP address (blank to keep '{cur_ip}', 'off' to disable): ").strip()
            if new_ip.lower() == "off":
                ps5_c["enabled"] = False
                print("PS5 Beta LAN Bridge disabled.")
            else:
                if new_ip:
                    ps5_c["ip"] = new_ip
                if ps5_c.get("ip"):
                    ps5_c["enabled"] = True
                    fp = input(f"etaHEN FTP port [{ps5_c.get('ftp_port', 1337)}] (Enter to keep): ").strip()
                    if fp.isdigit():
                        ps5_c["ftp_port"] = int(fp)
                    print(f"PS5 Beta LAN Bridge enabled for {ps5_c['ip']} (etaHEN:{ps5_c.get('etahen_port', 8000)}, FTP:{ps5_c.get('ftp_port', 1337)}).")
                else:
                    ps5_c["enabled"] = False
                    print("No PS5 IP set; bridge remains OFF.")
        elif choice == "l":
            lr_c = deep_merge(DEFAULT_CONFIG["lan_relay"], cfg.get("lan_relay") if isinstance(cfg.get("lan_relay"), dict) else {})
            new_mode = input(f"LAN Relay mode [local / receive / send] (Enter to keep '{lr_c.get('mode', 'local')}'): ").strip().lower()
            if new_mode in ("local", "receive", "send"):
                lr_c["mode"] = new_mode
            elif new_mode:
                print("Invalid mode (choose local, receive, or send).")
            eff_mode = str(lr_c.get("mode") or "local").lower()
            if eff_mode == "receive":
                p_in = input(f"Receiver TCP port [{lr_c.get('port', 47620)}] (1024-65535, Enter to keep): ").strip()
                if p_in.isdigit() and 1024 <= int(p_in) <= 65535:
                    lr_c["port"] = int(p_in)
                ad_in = input(f"Allow UDP LAN auto-discovery? [y/n] (currently {'y' if lr_c.get('auto_discover', True) else 'n'}): ").strip().lower()
                if ad_in in ("y", "yes", "1", "true"):
                    lr_c["auto_discover"] = True
                elif ad_in in ("n", "no", "0", "false"):
                    lr_c["auto_discover"] = False
                cur_pin = normalize_pairing_pin(lr_c.get("pin"))
                pin_in = input(f"6-char Pairing PIN (current '{cur_pin or 'unset'}', type 'new' to generate, Enter to keep): ").strip()
                if pin_in.lower() == "new" or (not pin_in and not cur_pin):
                    lr_c["pin"] = _generate_pairing_pin()
                    print(f"Generated Pairing PIN: {lr_c['pin']}")
                elif pin_in:
                    norm_p = normalize_pairing_pin(pin_in)
                    if norm_p:
                        lr_c["pin"] = norm_p
                    else:
                        print("Invalid PIN (must be 6 alphanumeric characters) — keeping previous PIN.")
            elif eff_mode == "send":
                if lr_c.get("auto_discover", True):
                    scan_in = input("Scan LAN for Receivers now? [y/N]: ").strip().lower()
                    if scan_in in ("y", "yes"):
                        found_rx = discover_lan_receivers(discovery_port=int(lr_c.get("discovery_port", 47621) or 47621), timeout=1.2)
                        if found_rx:
                            print(f"Discovered: {found_rx[0]['ip']}:{found_rx[0]['port']} ({found_rx[0]['name']})")
                            lr_c["target_ip"] = found_rx[0]["ip"]
                            lr_c["target_port"] = found_rx[0]["port"]
                        else:
                            print("No Receivers found via UDP broadcast.")
                ip_in = input(f"Receiver local IP (blank for auto-discover, 'keep' or Enter to keep '{lr_c.get('target_ip') or ''}'): ").strip()
                if ip_in.lower() == "auto":
                    lr_c["target_ip"] = ""
                elif ip_in and ip_in.lower() != "keep":
                    if _is_valid_stored_lan_ip(ip_in):
                        lr_c["target_ip"] = ip_in
                    else:
                        print("Rejected IP: must be a literal private or loopback IPv4/IPv6 address (no %zone or hostname).")
                tp_in = input(f"Receiver TCP port [{lr_c.get('target_port', 47620)}] (1024-65535, Enter to keep): ").strip()
                if tp_in.isdigit() and 1024 <= int(tp_in) <= 65535:
                    lr_c["target_port"] = int(tp_in)
                pin_in = input("6-char Pairing PIN from Receiver PC (Enter to keep current): ").strip()
                if pin_in:
                    norm_p = normalize_pairing_pin(pin_in)
                    if norm_p:
                        lr_c["pin"] = norm_p
                    else:
                        print("Invalid PIN (must be 6 alphanumeric characters).")
            cfg["lan_relay"] = lr_c
        elif choice == "x":
            p_choice = input("Preset [default / minimal / max / streamer]: ").strip().lower()
            if p_choice in SETTINGS_PRESETS:
                keep_enabled = cfg["display"].get("enabled", True)
                keep_official = cfg["display"].get("use_official_app_id", False)
                keep_multiplayer = cfg["display"].get("show_multiplayer", True)
                keep_detect_mods = cfg["display"].get("detect_mods", True)
                if cur_preset == "default" and p_choice != "default":
                    cfg["user_default_display"] = dict(cfg["display"])
                if p_choice == "default":
                    saved = cfg.get("user_default_display")
                    if isinstance(saved, dict):
                        cfg["display"].update(saved)
                    else:
                        cfg["display"].update(SETTINGS_PRESETS["default"])
                else:
                    cfg["display"].update(SETTINGS_PRESETS[p_choice])
                cfg["display"]["enabled"] = keep_enabled
                cfg["display"]["use_official_app_id"] = keep_official
                cfg["display"]["show_multiplayer"] = keep_multiplayer
                cfg["display"]["detect_mods"] = keep_detect_mods
                cfg["active_preset"] = p_choice
        elif choice == "r" and cur_preset == "default":
            confirm = input("Type 'RESET' to restore factory defaults (anything else cancels): ").strip()
            if confirm == "RESET":
                keep_multiplayer = cfg["display"].get("show_multiplayer", True)
                keep_detect_mods = cfg["display"].get("detect_mods", True)
                cfg["display"].update(SETTINGS_PRESETS["default"])
                cfg["display"]["show_multiplayer"] = keep_multiplayer
                cfg["display"]["detect_mods"] = keep_detect_mods
                cfg["user_default_display"] = dict(cfg["display"])
                print("Restored Default settings to factory values.")
            else:
                print("Cancelled.")
        elif choice.isdigit():
            n = int(choice)
            if n == 1:
                cfg["display"]["enabled"] = not cfg["display"].get("enabled", True)
            elif n == 2:
                cfg["display"]["use_official_app_id"] = not cfg["display"].get("use_official_app_id", False)
            elif cur_preset != "default":
                print("Preset is locked — press [X] and choose 'default' to edit individual toggles.")
            elif 1 <= n <= len(toggles):
                key, _ = toggles[n - 1]
                cfg["display"][key] = not cfg["display"].get(key, False)
                cfg["user_default_display"] = dict(cfg["display"])


# ---------------------------------------------------------------------------
# Automatic update checker (pure stdlib, opt-outable, non-blocking)
# ---------------------------------------------------------------------------


def parse_version(ver: str) -> tuple[int, ...]:
    cleaned = ver.strip().lstrip("vV")
    nums = re.findall(r"\d+", cleaned)
    return tuple(int(n) for n in nums[:4]) if nums else (0,)


_UPDATE_STATE_CACHE: tuple[str, int, int, dict[str, Any]] = ("", -1, -1, {})


def _read_update_state() -> dict[str, Any]:
    global _UPDATE_STATE_CACHE
    try:
        st = UPDATE_STATE_PATH.stat()
    except OSError:
        return {}
    pstr = str(UPDATE_STATE_PATH)
    if _UPDATE_STATE_CACHE[0] == pstr and _UPDATE_STATE_CACHE[1] == st.st_mtime_ns and _UPDATE_STATE_CACHE[2] == st.st_size:
        return dict(_UPDATE_STATE_CACHE[3])
    try:
        data = json.loads(UPDATE_STATE_PATH.read_text(encoding="utf-8-sig"))
        if isinstance(data, dict):
            _UPDATE_STATE_CACHE = (pstr, st.st_mtime_ns, st.st_size, dict(data))
            return data
    except Exception:
        pass
    return {}


def _write_update_state(state: dict[str, Any]) -> None:
    try:
        tmp = UPDATE_STATE_PATH.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
        tmp.replace(UPDATE_STATE_PATH)
    except OSError:
        pass


def read_cached_update() -> Optional[dict[str, Any]]:
    st = _read_update_state()
    latest = str(st.get("latest", "")).strip()
    if not latest:
        return None
    avail = parse_version(latest) > parse_version(APP_VERSION)
    return {
        "current": APP_VERSION,
        "latest": latest,
        "url": str(st.get("url") or RELEASES_PAGE_URL),
        "update_available": avail,
    }


def check_for_updates(timeout: float = 5.0) -> Optional[dict[str, Any]]:
    """Query GitHub's latest release API (returns None silently when offline)."""
    req = urllib.request.Request(
        RELEASES_API_URL,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": f"GTA-VI-Rich-Presence/{APP_VERSION}",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
        data = json.loads(raw)
        if not isinstance(data, dict):
            return None
        tag = str(data.get("tag_name") or "").strip()
        if not tag:
            return None
        latest = tag.lstrip("vV")
        url = str(data.get("html_url") or RELEASES_PAGE_URL).strip()
        avail = parse_version(latest) > parse_version(APP_VERSION)
        st = _read_update_state()
        st["checked_at"] = int(time.time())
        st["latest"] = latest
        st["url"] = url
        _write_update_state(st)
        return {
            "current": APP_VERSION,
            "latest": latest,
            "tag": tag,
            "url": url,
            "update_available": avail,
        }
    except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError, ValueError):
        return None


_SHA256_HEX_RE = re.compile(r"^[0-9a-fA-F]{64}$")
_SELF_UPDATE_LOCK = threading.Lock()
_RESTART_TOKEN_FILENAME = ".update_restart_token"


def _parse_sha256sums(text: str) -> dict[str, str]:
    """Parse standard sha256sum output ('<64-hex>  <filename>') into {basename: lowercase_sha256}."""
    sums: dict[str, str] = {}
    for raw_line in str(text or "").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(None, 1)
        if len(parts) != 2:
            continue
        digest, raw_name = parts[0].strip(), parts[1].strip()
        if not _SHA256_HEX_RE.match(digest):
            continue
        fname = raw_name.lstrip("*").strip()
        if fname.startswith("./"):
            fname = fname[2:]
        fname = fname.replace("\\", "/").split("/")[-1]
        if fname:
            sums[fname] = digest.lower()
    return sums


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        while True:
            chunk = fh.read(65536)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest().lower()


class _AllowlistedRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Ensure every redirect stays strictly HTTPS on official GitHub release asset hosts."""

    def redirect_request(self, req: Any, fp: Any, code: int, msg: str, headers: Any, newurl: str) -> Any:
        parsed = urllib.parse.urlsplit(newurl)
        host = (parsed.hostname or "").lower()
        if parsed.scheme != "https" or host not in ALLOWED_RELEASE_HOSTS:
            raise urllib.error.URLError(f"Blocked untrusted release redirect host: {host or newurl}")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _download_release_file(url: str, dest: Path, *, max_bytes: int, timeout: float = 30.0) -> None:
    """Download an official GitHub release asset with strict HTTPS host allowlist and size cap."""
    if not str(url or "").startswith(RELEASE_DOWNLOAD_PREFIX):
        raise ValueError("Refused release download from untrusted URL.")
    opener = urllib.request.build_opener(_AllowlistedRedirectHandler())
    req = urllib.request.Request(
        url,
        headers={"User-Agent": f"GTA-VI-Rich-Presence/{APP_VERSION}"},
    )
    total = 0
    tmp = dest.with_name(dest.name + ".part")
    try:
        with opener.open(req, timeout=timeout) as resp:
            final_url = resp.geturl()
            fp = urllib.parse.urlsplit(final_url)
            if fp.scheme != "https" or (fp.hostname or "").lower() not in ALLOWED_RELEASE_HOSTS:
                raise ValueError(f"Blocked untrusted final download host: {fp.hostname}")
            with tmp.open("wb") as out:
                while True:
                    chunk = resp.read(65536)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > max_bytes:
                        raise ValueError(f"Release file exceeds maximum allowed size ({max_bytes} bytes).")
                    out.write(chunk)
        tmp.replace(dest)
    except Exception:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def _validate_archive_relpath(raw_name: str, dest_resolved: Path) -> Optional[Path]:
    norm = str(raw_name or "").replace("\\", "/")
    while norm.startswith("./"):
        norm = norm[2:]
    if not norm or norm == ".":
        return None
    if norm.startswith("/") or ":" in norm.split("/")[0]:
        raise ValueError(f"Unsafe absolute path in release archive: {raw_name}")
    parts = [p for p in norm.split("/") if p]
    if not parts or any(p in (".", "..") for p in parts):
        raise ValueError(f"Unsafe path traversal in release archive: {raw_name}")
    target = (dest_resolved / Path(*parts)).resolve()
    try:
        if not target.is_relative_to(dest_resolved):
            raise ValueError(f"Archive entry escapes destination: {raw_name}")
    except AttributeError:
        if dest_resolved not in target.parents and target != dest_resolved:
            raise ValueError(f"Archive entry escapes destination: {raw_name}")
    return target


def _verify_and_extract_release_archive(archive_path: Path, expected_sha256: str, dest_dir: Path) -> Path:
    """Verify archive SHA-256 against SHA256SUMS.txt, then safely extract (blocking Zip/Tar-Slip & symlinks)."""
    exp = str(expected_sha256 or "").strip().lower()
    if not _SHA256_HEX_RE.match(exp):
        raise ValueError("Missing or invalid expected SHA-256 checksum.")
    actual = _sha256_file(archive_path)
    if not hmac.compare_digest(actual, exp):
        raise ValueError(f"SHA-256 verification failed (expected {exp[:12]}..., got {actual[:12]}...).")

    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_resolved = dest_dir.resolve()
    name_low = archive_path.name.lower()
    total_bytes = 0
    file_count = 0

    if name_low.endswith(".zip"):
        with zipfile.ZipFile(archive_path, "r") as zf:
            for info in zf.infolist():
                mode = (info.external_attr >> 16) & 0o170000
                if mode == 0o120000:
                    raise ValueError(f"Refused symlink inside zip archive: {info.filename}")
                target = _validate_archive_relpath(info.filename, dest_resolved)
                if target is None:
                    continue
                if info.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                    continue
                file_count += 1
                if file_count > MAX_RELEASE_FILES:
                    raise ValueError("Release archive exceeds maximum file count.")
                if info.file_size > MAX_RELEASE_EXTRACTED_BYTES:
                    raise ValueError(f"Archive file too large: {info.filename}")
                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info, "r") as src_fh, target.open("wb") as dst_fh:
                    while True:
                        buf = src_fh.read(65536)
                        if not buf:
                            break
                        total_bytes += len(buf)
                        if total_bytes > MAX_RELEASE_EXTRACTED_BYTES:
                            raise ValueError("Release archive exceeds maximum extracted size.")
                        dst_fh.write(buf)
    elif name_low.endswith(".tar.gz") or name_low.endswith(".tgz"):
        with tarfile.open(archive_path, "r:gz") as tf:
            for member in tf.getmembers():
                if member.issym() or member.islnk() or member.isdev() or member.isfifo():
                    raise ValueError(f"Refused unsafe non-regular entry in tar archive: {member.name}")
                if not (member.isdir() or member.isreg()):
                    raise ValueError(f"Refused unsupported tar entry: {member.name}")
                target = _validate_archive_relpath(member.name, dest_resolved)
                if target is None:
                    continue
                if member.isdir():
                    target.mkdir(parents=True, exist_ok=True)
                    continue
                file_count += 1
                if file_count > MAX_RELEASE_FILES:
                    raise ValueError("Release archive exceeds maximum file count.")
                if member.size > MAX_RELEASE_EXTRACTED_BYTES:
                    raise ValueError(f"Archive file too large: {member.name}")
                target.parent.mkdir(parents=True, exist_ok=True)
                src_fh = tf.extractfile(member)
                if src_fh is None:
                    continue
                with src_fh, target.open("wb") as dst_fh:
                    while True:
                        buf = src_fh.read(65536)
                        if not buf:
                            break
                        total_bytes += len(buf)
                        if total_bytes > MAX_RELEASE_EXTRACTED_BYTES:
                            raise ValueError("Release archive exceeds maximum extracted size.")
                        dst_fh.write(buf)
    else:
        raise ValueError(f"Unsupported release archive format: {archive_path.name}")

    if (dest_resolved / "gta6_rpc.py").is_file():
        return dest_resolved
    subdirs = [p for p in dest_resolved.iterdir() if p.is_dir() and (p / "gta6_rpc.py").is_file()]
    if len(subdirs) == 1:
        return subdirs[0]
    raise ValueError("Verified release archive is missing gta6_rpc.py.")


def _write_restart_token_handoff(config_path: Path, token: str) -> None:
    """Persist a short-lived 0600 handoff token so Web Studio auto-reconnects after a self-update restart."""
    if not token or len(token) < 16:
        return
    p = config_path.parent / _RESTART_TOKEN_FILENAME
    try:
        if p.is_symlink():
            return
        payload = json.dumps({"token": token, "exp": int(time.time()) + 45}, separators=(",", ":")).encode("utf-8")
        tmp = p.with_name(p.name + ".tmp")
        if tmp.is_symlink():
            return
        if os.name == "posix":
            fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            try:
                os.write(fd, payload)
            finally:
                os.close(fd)
        else:
            tmp.write_bytes(payload)
        tmp.replace(p)
    except OSError:
        pass


def _consume_restart_token_handoff(config_path: Path) -> Optional[str]:
    p = config_path.parent / _RESTART_TOKEN_FILENAME
    try:
        if not p.is_file() or p.is_symlink():
            return None
        raw = json.loads(p.read_text(encoding="utf-8"))
        p.unlink(missing_ok=True)
        if not isinstance(raw, dict):
            return None
        tok = str(raw.get("token") or "").strip()
        exp = int(raw.get("exp") or 0)
        if len(tok) >= 16 and exp >= int(time.time()):
            return tok
    except Exception:
        try:
            p.unlink(missing_ok=True)
        except OSError:
            pass
    return None


def _linux_systemd_service_installed() -> bool:
    if not sys.platform.startswith("linux"):
        return False
    return (Path.home() / ".config" / "systemd" / "user" / "gta6-discord-rpc.service").is_file() and bool(shutil.which("systemctl"))


def _restart_installed_bridge_sync(install_dir: Path, config_path: Path) -> bool:
    """Restart the background GTA VI RPC bridge after a CLI --update."""
    try:
        if sys.platform == "win32":
            _stop_installed_instance(install_dir)
            return _start_windows_background(install_dir, _use_legacy_exe(install_dir)) == 0
        if _linux_systemd_service_installed():
            res = subprocess.run(
                ["systemctl", "--user", "restart", "gta6-discord-rpc.service"],
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            return res.returncode == 0
    except OSError:
        return False
    return False


def _schedule_bridge_restart(
    install_dir: Path,
    config_path: Path,
    *,
    delay_sec: float = 1.0,
    is_live_daemon: bool = True,
    shutdown_cb: Optional[Any] = None,
) -> None:
    """Gracefully restart the bridge on a short delay so an HTTP self_update response can flush first."""
    def _do_restart() -> None:
        time.sleep(max(0.2, float(delay_sec)))
        try:
            if sys.platform == "win32":
                pyw = _find_pythonw_exe(install_dir)
                script_p = str(install_dir / "gta6_rpc.py")
                cfg_p = str(config_path)
                stop_p = install_dir / ".stop"
                if is_live_daemon:
                    try:
                        stop_p.write_text("restart\n", encoding="utf-8")
                    except OSError:
                        pass
                    helper = (
                        "import os, pathlib, subprocess, sys, time; "
                        "inst = pathlib.Path(sys.argv[1]); cfg = sys.argv[2]; pyw = sys.argv[3]; "
                        "time.sleep(1.5); "
                        "sf = inst / '.stop'; "
                        "deadline = time.monotonic() + 8.0; "
                        "while sf.exists() and time.monotonic() < deadline: time.sleep(0.25); "
                        "sf.unlink(missing_ok=True); "
                        "flags = getattr(subprocess, 'DETACHED_PROCESS', 0) | getattr(subprocess, 'CREATE_NEW_PROCESS_GROUP', 0); "
                        "subprocess.Popen([pyw, str(inst / 'gta6_rpc.py'), '--config-file', cfg], cwd=str(inst), "
                        "stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, close_fds=True, creationflags=flags)"
                    )
                    flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
                    subprocess.Popen(
                        [pyw, "-c", helper, str(install_dir), cfg_p, pyw],
                        cwd=str(install_dir),
                        stdin=subprocess.DEVNULL,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL,
                        close_fds=True,
                        creationflags=flags,
                    )
                    if shutdown_cb is not None:
                        try:
                            shutdown_cb()
                        except Exception:
                            pass
                else:
                    _restart_installed_bridge_sync(install_dir, config_path)
            elif _linux_systemd_service_installed():
                subprocess.Popen(
                    ["systemctl", "--user", "restart", "gta6-discord-rpc.service"],
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
            elif is_live_daemon:
                try:
                    (install_dir / ".stop").write_text("restart\n", encoding="utf-8")
                except OSError:
                    pass
                helper = (
                    "import pathlib, subprocess, sys, time; "
                    "inst = pathlib.Path(sys.argv[1]); cfg = sys.argv[2]; py = sys.argv[3]; "
                    "time.sleep(1.5); "
                    "sf = inst / '.stop'; "
                    "deadline = time.monotonic() + 8.0; "
                    "while sf.exists() and time.monotonic() < deadline: time.sleep(0.25); "
                    "sf.unlink(missing_ok=True); "
                    "subprocess.Popen([py, str(inst / 'gta6_rpc.py'), '--config-file', cfg], cwd=str(inst), "
                    "stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)"
                )
                subprocess.Popen(
                    [sys.executable, "-c", helper, str(install_dir), str(config_path), sys.executable],
                    cwd=str(install_dir),
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
                if shutdown_cb is not None:
                    try:
                        shutdown_cb()
                    except Exception:
                        pass
        except Exception as exc:
            _safe_stderr_log(f"[update] Background restart failed: {exc}")

    threading.Thread(target=_do_restart, name="gta6-rpc-self-restart", daemon=True).start()


def perform_self_update(
    config_path: Path,
    cfg: dict[str, Any],
    *,
    active_vise_path: Optional[Path] = None,
    force: bool = False,
    schedule_restart: bool = True,
    is_live_daemon: bool = False,
    shutdown_cb: Optional[Any] = None,
    current_token: str = "",
    timeout: float = 30.0,
    target_dir: Optional[Path] = None,
    release_data: Optional[dict[str, Any]] = None,
    downloader: Optional[Any] = None,
    allow_dev_dir: bool = False,
) -> tuple[bool, str, dict[str, Any]]:
    """
    Download, SHA-256 verify, and apply the latest official GitHub release in-place.
    Preserves config.json, custom images, custom wallpaper, and user prefs; updates all installed VISE runner folders.
    """
    if not _SELF_UPDATE_LOCK.acquire(blocking=False):
        return False, "An update is already in progress — please wait a few seconds.", {"busy": True}
    try:
        install_dir = (target_dir if target_dir is not None else SCRIPT_DIR).resolve()
        if getattr(sys, "frozen", False) and target_dir is None:
            return (
                False,
                "Legacy standalone .exe install detected — please download the latest Windows zip and run install.cmd once to enable 1-click updates.",
                {"url": RELEASES_PAGE_URL},
            )
        if not allow_dev_dir and (install_dir / ".git").exists():
            return (
                False,
                "Running from a git repository checkout — use git pull instead of self-update.",
                {"dev_checkout": True, "url": RELEASES_PAGE_URL},
            )

        if release_data is None:
            req = urllib.request.Request(
                RELEASES_API_URL,
                headers={
                    "Accept": "application/vnd.github+json",
                    "User-Agent": f"GTA-VI-Rich-Presence/{APP_VERSION}",
                },
            )
            try:
                with urllib.request.urlopen(req, timeout=min(timeout, 12.0)) as resp:
                    release_data = json.loads(resp.read().decode("utf-8", errors="replace"))
            except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError, ValueError):
                return False, "Could not reach GitHub right now (check your internet connection).", {"url": RELEASES_PAGE_URL}

        if not isinstance(release_data, dict):
            return False, "GitHub returned unexpected release data.", {"url": RELEASES_PAGE_URL}

        tag = str(release_data.get("tag_name") or "").strip()
        latest = tag.lstrip("vV")
        rel_url = str(release_data.get("html_url") or RELEASES_PAGE_URL).strip()
        if not latest:
            return False, "Could not read latest release version from GitHub.", {"url": rel_url}
        if not force and parse_version(latest) <= parse_version(APP_VERSION):
            return True, f"You're already on the latest version (v{APP_VERSION}).", {
                "updated": False,
                "current": APP_VERSION,
                "latest": latest,
                "url": rel_url,
            }

        want_asset = "gta6-discord-rpc-windows-x64.zip" if sys.platform == "win32" else "gta6-discord-rpc-linux.tar.gz"
        assets = release_data.get("assets")
        if not isinstance(assets, list):
            return False, "Latest release has no downloadable packages yet.", {"url": rel_url}

        asset_url = ""
        sums_url = ""
        for item in assets:
            if not isinstance(item, dict):
                continue
            aname = str(item.get("name") or "").strip()
            aurl = str(item.get("browser_download_url") or "").strip()
            if aname == want_asset:
                asset_url = aurl
            elif aname == "SHA256SUMS.txt":
                sums_url = aurl
        if not asset_url or not sums_url:
            return (
                False,
                f"Release v{latest} is missing {want_asset} or SHA256SUMS.txt — download manually from GitHub.",
                {"url": rel_url},
            )
        if not asset_url.startswith(RELEASE_DOWNLOAD_PREFIX) or not sums_url.startswith(RELEASE_DOWNLOAD_PREFIX):
            return False, "Blocked untrusted release asset URL.", {"url": rel_url}

        dl_fn = downloader if downloader is not None else _download_release_file
        with tempfile.TemporaryDirectory(prefix="gta6-rpc-upd-") as tmp_root:
            tmp_p = Path(tmp_root)
            sums_file = tmp_p / "SHA256SUMS.txt"
            archive_file = tmp_p / want_asset
            extract_dir = tmp_p / "extracted"
            try:
                dl_fn(sums_url, sums_file, max_bytes=65536, timeout=min(timeout, 15.0))
                sums_map = _parse_sha256sums(sums_file.read_text(encoding="utf-8", errors="replace"))
                expected_sha = sums_map.get(want_asset, "")
                if not expected_sha:
                    return False, f"SHA256SUMS.txt does not list {want_asset} — aborting unverified update.", {"url": rel_url}
                dl_fn(asset_url, archive_file, max_bytes=MAX_RELEASE_ARCHIVE_BYTES, timeout=timeout)
                extracted_root = _verify_and_extract_release_archive(archive_file, expected_sha, extract_dir)
            except Exception as exc:
                return False, f"Update verification/download failed: {exc}", {"url": rel_url}

            # Apply core bridge & data files atomically (strictly preserving config.json & custom media)
            core_files = [
                "gta6_rpc.py",
                "custom_studio.html",
                "places.json",
                "radio_tracks.json",
                "vehicles.json",
                "map_regions.json",
                "vise.mod.json",
                "README.md",
                "LICENSE",
            ]
            if sys.platform == "win32":
                core_files.extend(["gta6_rpc.cmd", "install.cmd", "uninstall.cmd"])
            else:
                core_files.extend(["install.sh", "uninstall.sh"])

            install_dir.mkdir(parents=True, exist_ok=True)
            for fname in core_files:
                src_f = extracted_root / fname
                if src_f.is_file() and not src_f.is_symlink():
                    dst_f = install_dir / fname
                    if not _atomic_write_bytes_safe(dst_f, src_f.read_bytes()):
                        return False, f"Failed to update {fname} (check folder permissions).", {"url": rel_url}
                    if os.name == "posix" and fname in ("gta6_rpc.py", "install.sh", "uninstall.sh"):
                        try:
                            dst_f.chmod(0o755)
                        except OSError:
                            pass

            # Refresh top-level icon copies used by desktop shortcuts
            src_scripts = extracted_root / "scripts"
            if src_scripts.is_dir():
                for icon_name in ("discord_rpc_logo.png", "discord_rpc_logo_clean.png", "discord_rpc_preview.png", "discord_rpc_bg_rain.png"):
                    src_ico = src_scripts / icon_name
                    if src_ico.is_file() and not src_ico.is_symlink():
                        _atomic_write_bytes_safe(install_dir / icon_name, src_ico.read_bytes())
                # Mirror full scripts/ bundle into install_dir/scripts for future 1-click runner installs
                _copy_mod_bundle_to_scripts_dir(src_scripts, install_dir / "scripts")

            # Sync updated Luau scripts & assets to every detected VISE runner folder
            runners_updated = 0
            if src_scripts.is_dir():
                _, _, runners_updated, _ = _sync_mod_to_all_runners(
                    config_path,
                    cfg,
                    active_vise_path=active_vise_path,
                    src_scripts=src_scripts,
                )

        # Record updated version state
        st = _read_update_state()
        st["checked_at"] = int(time.time())
        st["latest"] = latest
        st["url"] = rel_url
        st["notified_version"] = latest
        st["updated_to"] = latest
        st["updated_at"] = int(time.time())
        _write_update_state(st)

        restarting = False
        if schedule_restart:
            if current_token:
                _write_restart_token_handoff(config_path, current_token)
            _schedule_bridge_restart(
                install_dir,
                config_path,
                delay_sec=1.0,
                is_live_daemon=is_live_daemon,
                shutdown_cb=shutdown_cb,
            )
            restarting = True

        runner_note = f" and updated {runners_updated} runner folder(s)" if runners_updated > 0 else ""
        msg = f"Updated to v{latest} (SHA-256 verified){runner_note}!"
        if restarting:
            msg += " Restarting bridge now..."
        return True, msg, {
            "updated": True,
            "restarting": restarting,
            "version": latest,
            "sha256": expected_sha,
            "runners_updated": runners_updated,
            "url": rel_url,
        }
    finally:
        _SELF_UPDATE_LOCK.release()


def read_vise_bundle_version(vise_path: Optional[Path]) -> str:
    """Read the real VISE release version (e.g. '0.9.9') from vise-bundle.json next to vise_core.dll."""
    if not vise_path:
        return ""
    for parent in _runner_roots_from_vise(vise_path):
        manifest = parent / "vise-bundle.json"
        if manifest.is_file():
            try:
                data = json.loads(manifest.read_text(encoding="utf-8-sig"))
                if isinstance(data, dict) and isinstance(data.get("version"), str):
                    return data["version"].strip().lstrip("vV")
            except (OSError, ValueError):
                pass
    return ""


def _inspect_vise_install_health(vise_path: Optional[Path]) -> list[str]:
    """Check the VISE directory beside vise_path for common Phone App / Luau setup pitfalls."""
    tips: list[str] = []
    if not vise_path:
        return tips
    vise_root: Optional[Path] = None
    for parent in _runner_roots_from_vise(vise_path):
        if any((parent / m).exists() for m in ("vise_core.dll", "vise_kelvaroq_hook.dll", ".vodka-quit-game", "vise.ini")):
            vise_root = parent
            break
    if vise_root is None:
        return tips
    try:
        if not (vise_root / "xinput1_4.dll").is_file() and (
            (vise_root / "xinput1_4.dll.off").is_file() or (vise_root / "xinput1_4.dll.disabled").is_file()
        ):
            tips.append("VISE proxy is disabled (xinput1_4.dll.off / .disabled); re-enable VISE in your launcher's Mods panel.")
        plugins_dir = vise_root / "plugins"
        scripts_dir = vise_root / "scripts"
        ini_path = vise_root / "vise.ini"
        if ini_path.is_file():
            for raw_line in ini_path.read_text(encoding="utf-8-sig", errors="ignore").splitlines():
                line = raw_line.split(";", 1)[0].split("#", 1)[0].strip()
                if "=" not in line:
                    continue
                k, v = [part.strip() for part in line.split("=", 1)]
                kl = k.lower()
                if kl == "plugins_dir" and v and not v.startswith(("/", "\\")) and ".." not in v:
                    plugins_dir = vise_root / v
                elif kl == "scripts_dir" and v and not v.startswith(("/", "\\")) and ".." not in v:
                    scripts_dir = vise_root / v
                elif kl == "game_ui_phone" and v.lower() in ("false", "0"):
                    tips.append("vise.ini sets game_ui_phone = false; set it to true (or remove the line) so the 3D Phone App can appear.")
        has_luau = (plugins_dir / "vise-luau.asi").is_file()
        if not has_luau:
            if (vise_root / ".vodka-quit-game").is_file():
                tips.append("Vodka Continued's 'Quit Game' installs a stripped VISE 0.9.10 without vise-luau.asi or the 3D Phone App. Install full VISE v1.2.0+ into this folder.")
            elif (plugins_dir / "vise-luau.asi.off").is_file() or (plugins_dir / "vise-luau.asi.disabled").is_file():
                tips.append("plugins/vise-luau.asi is disabled (.off / .disabled); enable it in Mods -> VISE so discord_rpc.luau & the Phone App load.")
            elif (vise_root / "vise_core.dll").is_file():
                tips.append("plugins/vise-luau.asi is missing; install full VISE v1.2.0+ so Luau scripts and the 3D Phone App can load.")
        if (vise_root / "vise_core.dll").is_file() and not (scripts_dir / "lib" / "ui_kit_draw.luau").is_file():
            tips.append("scripts/lib/ui_kit_draw.luau is missing (full VISE v1.0.0+ is required for the in-game 3D Phone App).")
        bundle_ver = read_vise_bundle_version(vise_path)
        if bundle_ver and parse_version(bundle_ver) < (1, 0, 0):
            tips.append(f"VISE v{bundle_ver} detected; update to VISE v1.0.0+ for the in-game 3D Phone App and package support: https://github.com/letilav0/VISE/releases/latest")
    except OSError:
        pass
    return tips


def _sync_update_hint_to_vise_json(vise_path: Optional[Path], latest: str, current: str) -> None:
    """Safely persist update hint into VISE storage JSON while the game is NOT running (race-free)."""
    if not vise_path or not vise_path.is_file():
        return
    try:
        raw = json.loads(vise_path.read_text(encoding="utf-8-sig"))
        if not isinstance(raw, dict):
            return
        store = raw
        for wrapper in ("values", "entries", "data"):
            if isinstance(raw.get(wrapper), dict) and "live" in raw[wrapper]:
                store = raw[wrapper]
                break
        want_latest = latest if (latest and parse_version(latest) > parse_version(current)) else ""
        if store.get("bridge_update_latest", "") == want_latest and store.get("bridge_update_current", "") == current:
            return
        store["bridge_update_latest"] = want_latest
        store["bridge_update_current"] = current
        tmp = vise_path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(raw, indent=2) + "\n", encoding="utf-8")
        tmp.replace(vise_path)
    except (OSError, ValueError):
        pass


def _linux_desktop_env() -> dict[str, str]:
    """Ensure GUI/Wayland/D-Bus env vars are populated when launched from systemd --user."""
    env = os.environ.copy()
    if not sys.platform.startswith("linux"):
        return env
    runtime_dir = env.get("XDG_RUNTIME_DIR", "").strip()
    if not runtime_dir:
        try:
            cand = f"/run/user/{os.getuid()}"
            if os.path.isdir(cand):
                runtime_dir = cand
                env["XDG_RUNTIME_DIR"] = runtime_dir
        except Exception:
            pass
    if runtime_dir and not env.get("DBUS_SESSION_BUS_ADDRESS"):
        bus = os.path.join(runtime_dir, "bus")
        if os.path.exists(bus):
            env["DBUS_SESSION_BUS_ADDRESS"] = f"unix:path={bus}"
    if runtime_dir and not env.get("WAYLAND_DISPLAY"):
        for wl in ("wayland-0", "wayland-1"):
            if os.path.exists(os.path.join(runtime_dir, wl)):
                env["WAYLAND_DISPLAY"] = wl
                break
    if not env.get("DISPLAY"):
        for xnum in ("0", "1"):
            if os.path.exists(f"/tmp/.X11-unix/X{xnum}"):
                env["DISPLAY"] = f":{xnum}"
                break
    return env


def _open_url_in_browser(url: str) -> bool:
    """Open a local dashboard/studio URL reliably across Linux (Wayland/KDE/X11), Windows, and macOS."""
    if sys.platform.startswith("linux"):
        env = _linux_desktop_env()
        openers: list[list[str]] = []
        for bin_name in ("xdg-open", "kde-open", "kde-open5"):
            exe = shutil.which(bin_name)
            if exe:
                openers.append([exe, url])
        gio = shutil.which("gio")
        if gio:
            openers.append([gio, "open", url])
        for cmd in openers:
            try:
                subprocess.Popen(
                    cmd,
                    env=env,
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    start_new_session=True,
                )
                return True
            except OSError:
                continue
        try:
            return bool(webbrowser.open(url))
        except Exception:
            return False
    if sys.platform == "win32":
        # Initialize STA COM on this thread before ShellExecuteW so Modern/AppX/DDE
        # default-browser handlers reliably receive the full URL even when called
        # from a detached background pythonw.exe process while a DX12 game is focused.
        try:
            import ctypes

            ole32 = ctypes.windll.ole32
            shell32 = ctypes.windll.shell32
            COINIT_APARTMENTTHREADED = 0x2
            COINIT_DISABLE_OLE1DDE = 0x4
            hr = int(ole32.CoInitializeEx(None, COINIT_APARTMENTTHREADED | COINIT_DISABLE_OLE1DDE))
            com_init = hr in (0, 1)  # S_OK or S_FALSE
            try:
                shell32.ShellExecuteW.argtypes = [
                    ctypes.c_void_p,
                    ctypes.c_wchar_p,
                    ctypes.c_wchar_p,
                    ctypes.c_wchar_p,
                    ctypes.c_wchar_p,
                    ctypes.c_int,
                ]
                shell32.ShellExecuteW.restype = ctypes.c_void_p
                ret = int(shell32.ShellExecuteW(None, "open", url, None, None, 1) or 0)
                if ret > 32:
                    return True
            finally:
                if com_init:
                    ole32.CoUninitialize()
        except Exception:
            pass
        try:
            os.startfile(url)  # type: ignore[attr-defined]
            return True
        except Exception:
            pass
    try:
        return bool(webbrowser.open_new_tab(url))
    except Exception:
        return False


def _send_desktop_notice(title: str, body: str) -> None:
    """Send a quiet native desktop notification on Linux/SteamOS.

    On Windows this is intentionally a no-op: spawning PowerShell/WinForms
    tray balloons while a fullscreen DX12 game is active can disrupt DWM/MPO
    (requiring Win+Ctrl+Shift+B) and is suppressed by Focus Assist anyway.
    In-game feedback is delivered natively inside GTA VI via VISE notice cards.
    """
    if sys.platform.startswith("linux") and shutil.which("notify-send"):
        try:
            subprocess.Popen(
                [
                    "notify-send",
                    "--app-name=GTA VI Rich Presence",
                    title,
                    body,
                ],
                env=_linux_desktop_env(),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
        except OSError:
            pass


def _send_desktop_update_notice(latest: str, url: str) -> None:
    """Send a single quiet native desktop update notification when available."""
    _send_desktop_notice(
        "GTA VI Rich Presence Update Available",
        f"v{latest} is out (you have v{APP_VERSION}).\nDownload: {url}",
    )


def _format_manual_update_notice(
    info: Optional[dict[str, Any]],
    hotfix_updated: bool = False,
) -> tuple[str, str]:
    """Build the desktop notification (title, body) for a user-triggered update check."""
    if info is None:
        return (
            "GTA VI Rich Presence",
            "Could not reach GitHub (offline or rate-limited).",
        )
    if info.get("update_available"):
        latest = str(info.get("latest") or "")
        return (
            "GTA VI Rich Presence Update Available",
            f"v{latest} is out (you have v{APP_VERSION}). Get it on GitHub, PortWatch, or VISE.",
        )
    suffix = " Data hotfixes refreshed." if hotfix_updated else ""
    return (
        "GTA VI Rich Presence",
        f"You're up to date! (v{APP_VERSION}){suffix}",
    )


FEEDBACK_CATEGORIES: tuple[str, ...] = (
    "wrong_location",
    "missing_vehicle",
    "missing_song",
    "wrong_activity",
)


def _copy_text_to_clipboard(text: str) -> bool:
    """Best-effort clipboard copy on Windows/Linux without external Python dependencies."""
    if sys.platform == "win32":
        clip = shutil.which("clip.exe") or shutil.which("clip")
        if clip:
            try:
                creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
                subprocess.run(
                    [clip],
                    input=text.encode("utf-16le"),
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=3,
                    check=True,
                    creationflags=creationflags,
                )
                return True
            except Exception:
                return False
        return False
    for cmd in (
        ["wl-copy"],
        ["xclip", "-selection", "clipboard"],
        ["xsel", "--clipboard", "--input"],
    ):
        if shutil.which(cmd[0]):
            try:
                subprocess.run(
                    cmd,
                    input=text.encode("utf-8"),
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=3,
                    check=True,
                )
                return True
            except Exception:
                continue
    return False


CUSTOM_IMAGE_SLOTS: tuple[str, ...] = ("large", "jason", "lucia", "together")
MAX_CUSTOM_IMAGE_BYTES = 8 * 1024 * 1024
CATBOX_UPLOAD_URL = "https://catbox.moe/user/api.php"
_SAFE_SNAP_NAME_RE = re.compile(r"^[A-Za-z0-9_.-]{1,120}\.png$")
_EXPIRING_DISCORD_CDN_RE = re.compile(r"^https://(?:cdn|media)\.discordapp\.(?:com|net)/attachments/", re.IGNORECASE)


def _is_valid_custom_image_url(url: str) -> bool:
    u = str(url or "").strip()
    if not u or len(u) > 512 or not u.startswith("https://"):
        return False
    if any(ch.isspace() or ord(ch) < 32 for ch in u):
        return False
    parsed = urllib.parse.urlsplit(u)
    host = (parsed.hostname or "").strip().lower()
    if not host or "." not in host or host in ("localhost", "127.0.0.1", "0.0.0.0", "::1"):
        return False
    return True


def _is_expiring_discord_cdn_url(url: str) -> bool:
    return bool(_EXPIRING_DISCORD_CDN_RE.match(str(url or "").strip()))


def _detect_image_extension(data: bytes) -> Optional[str]:
    if len(data) < 12:
        return None
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if data.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if data[:6] in (b"GIF87a", b"GIF89a"):
        return ".gif"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    return None


def _read_text_from_clipboard() -> str:
    """Best-effort clipboard read on Windows/Linux without external Python dependencies."""
    if sys.platform == "win32":
        try:
            import ctypes
            from ctypes import wintypes

            user32 = ctypes.windll.user32
            kernel32 = ctypes.windll.kernel32
            user32.OpenClipboard.argtypes = [wintypes.HWND]
            user32.OpenClipboard.restype = wintypes.BOOL
            user32.GetClipboardData.argtypes = [wintypes.UINT]
            user32.GetClipboardData.restype = wintypes.HANDLE
            user32.CloseClipboard.argtypes = []
            user32.CloseClipboard.restype = wintypes.BOOL
            kernel32.GlobalLock.argtypes = [wintypes.HGLOBAL]
            kernel32.GlobalLock.restype = ctypes.c_void_p
            kernel32.GlobalUnlock.argtypes = [wintypes.HGLOBAL]
            kernel32.GlobalUnlock.restype = wintypes.BOOL
            if not user32.OpenClipboard(None):
                return ""
            try:
                handle = user32.GetClipboardData(13)  # CF_UNICODETEXT
                if not handle:
                    return ""
                ptr = kernel32.GlobalLock(handle)
                if not ptr:
                    return ""
                try:
                    return ctypes.wstring_at(ptr).strip()
                finally:
                    kernel32.GlobalUnlock(handle)
            finally:
                user32.CloseClipboard()
        except Exception:
            return ""
    for cmd in (
        ["wl-paste", "--no-newline"],
        ["xclip", "-o", "-selection", "clipboard"],
        ["xsel", "--clipboard", "--output"],
    ):
        if shutil.which(cmd[0]):
            try:
                res = subprocess.run(cmd, capture_output=True, text=True, timeout=2, check=True)
                return res.stdout.strip()
            except Exception:
                continue
    return ""


def upload_image_to_catbox(
    image_bytes: bytes,
    filename: str = "image.png",
    timeout: float = 25.0,
) -> tuple[Optional[str], str]:
    """Upload a validated PNG/JPG/WebP/GIF image to catbox.moe and return (https_url, error_msg)."""
    if not image_bytes:
        return None, "Image file is empty."
    if len(image_bytes) > MAX_CUSTOM_IMAGE_BYTES:
        return None, "Image is over 8 MB."
    ext = _detect_image_extension(image_bytes)
    if ext is None:
        return None, "Unsupported image format (use PNG, JPG, WebP, or GIF)."
    stem = re.sub(r"[^A-Za-z0-9_-]+", "_", Path(filename or "image").stem).strip("_")[:48] or "gta6_rpc"
    safe_name = f"{stem}{ext}"
    mime = {".png": "image/png", ".jpg": "image/jpeg", ".gif": "image/gif", ".webp": "image/webp"}[ext]
    boundary = f"----GTA6RpcUpload{uuid.uuid4().hex}"
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="reqtype"\r\n\r\n'
        f"fileupload\r\n"
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="fileToUpload"; filename="{safe_name}"\r\n'
        f"Content-Type: {mime}\r\n\r\n"
    ).encode("utf-8") + image_bytes + f"\r\n--{boundary}--\r\n".encode("utf-8")
    req = urllib.request.Request(
        CATBOX_UPLOAD_URL,
        data=body,
        method="POST",
        headers={
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "User-Agent": f"GTA-VI-Rich-Presence/{APP_VERSION}",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw_url = resp.read(512).decode("utf-8", errors="ignore").strip()
        if raw_url.startswith("https://files.catbox.moe/") and _is_valid_custom_image_url(raw_url):
            return raw_url, ""
        return None, f"Unexpected upload response: {raw_url[:80] or 'empty'}"
    except Exception as exc:
        return None, f"Upload failed ({exc}). You can still paste any https:// image URL."


def _normalize_discord_image_url(url: str) -> str:
    """Wrap files.catbox.moe URLs via Automattic Photon CDN so Discord's media proxy resolves them with HTTP 200."""
    u = str(url or "").strip()
    if u.startswith("https://files.catbox.moe/"):
        return "https://i0.wp.com/" + u[len("https://"):]
    return u


def _save_custom_image_slot(
    config_path: Path,
    cfg: dict[str, Any],
    slot: str,
    url: str,
    vise_overrides: Optional[dict[str, Any]] = None,
) -> dict[str, str]:
    """Persist one custom image slot into cfg and config.json, activating Custom mode when set."""
    c_imgs = cfg.setdefault("custom_images", dict(DEFAULT_CONFIG["custom_images"]))
    for s in CUSTOM_IMAGE_SLOTS:
        c_imgs.setdefault(s, "")
    cleaned = url.strip()
    c_imgs[slot] = cleaned
    if cleaned:
        disp = cfg.setdefault("display", dict(DEFAULT_CONFIG["display"]))
        web_ov = cfg.setdefault("web_overrides", {})
        if not isinstance(web_ov, dict):
            web_ov = {}
            cfg["web_overrides"] = web_ov
        vo = vise_overrides if isinstance(vise_overrides, dict) else {}
        if slot == "large":
            disp["icon_option"] = 6
            web_ov["icon_option"] = {"val": 6, "vise_base": vo["icon_option"] if "icon_option" in vo else _WEB_OVERRIDE_UNSET}
        else:
            disp["character_icon_style"] = 6
            disp["show_character_icon"] = True
            web_ov["character_icon_style"] = {"val": 6, "vise_base": vo["character_icon_style"] if "character_icon_style" in vo else _WEB_OVERRIDE_UNSET}
            web_ov["show_character_icon"] = {"val": True, "vise_base": vo["show_character_icon"] if "show_character_icon" in vo else _WEB_OVERRIDE_UNSET}
        if cfg.get("active_preset", "default") == "default":
            cfg["user_default_display"] = dict(disp)
    save_config(config_path, cfg)
    return {s: str(c_imgs.get(s) or "") for s in CUSTOM_IMAGE_SLOTS}


CUSTOM_WALLPAPER_FILENAME = "discord_rpc_bg_custom.png"
CUSTOM_WALLPAPER_BLUR_FILENAME = "discord_rpc_bg_custom_blur.png"
_PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
DEFAULT_BUTTON_2: dict[str, str] = {
    "label": "VISE Script Extender",
    "url": "https://github.com/letilav0/VISE",
}


def _canonical_wallpaper_paths(config_path: Path) -> tuple[Path, Path]:
    base = config_path.parent
    return base / "custom_wallpaper.png", base / "custom_wallpaper_blur.png"


def _collect_wallpaper_target_dirs(
    config_path: Path,
    cfg: dict[str, Any],
    vise_path: Optional[Path] = None,
) -> list[Path]:
    """Locate runner scripts/ (and VISE package assets/) directories where discord_rpc.luau loads wallpapers."""
    dirs: list[Path] = []
    seen: set[str] = set()

    def _add(p: Optional[Path]) -> None:
        if p is None:
            return
        try:
            rp = p.resolve()
        except OSError:
            rp = p
        key = str(rp)
        if key not in seen and rp.is_dir() and not rp.is_symlink():
            seen.add(key)
            dirs.append(rp)

    def _add_from_vise_json(vp: Optional[Path]) -> None:
        if vp is None:
            return
        # vp is <runner>/bin/scripts/.data/discord_rpc.json (or vise_storage/discord_rpc.json)
        s_dir = vp.parent.parent
        _add(s_dir)
        pkg_assets = s_dir.parent / "mods" / "gta-vi-rich-presence" / "assets"
        _add(pkg_assets)

    _add_from_vise_json(vise_path)
    auto_vp = detect_vise_json(cfg.get("paths", {}).get("vise_json", "auto"))
    _add_from_vise_json(auto_vp)
    local_scripts = config_path.parent / "scripts"
    if (local_scripts / "discord_rpc.luau").is_file() or (local_scripts / "discord_rpc_bg_rain.png").is_file():
        _add(local_scripts)
    return dirs


def _atomic_write_bytes_safe(dest: Path, raw: bytes) -> bool:
    try:
        if dest.is_symlink():
            return False
        tmp = dest.with_name(dest.name + ".tmp")
        if tmp.is_symlink():
            return False
        tmp.write_bytes(raw)
        tmp.replace(dest)
        return True
    except OSError:
        return False


def _png_dimensions(png_bytes: bytes) -> Optional[tuple[int, int]]:
    """Read (width, height) from a PNG IHDR chunk without external dependencies."""
    if len(png_bytes) < 24 or not png_bytes.startswith(_PNG_MAGIC) or png_bytes[12:16] != b"IHDR":
        return None
    w, h = struct.unpack(">II", png_bytes[16:24])
    if w <= 0 or h <= 0:
        return None
    return int(w), int(h)


def _png_chunk(ctype: bytes, payload: bytes) -> bytes:
    crc = zlib.crc32(ctype + payload) & 0xFFFFFFFF
    return struct.pack(">I", len(payload)) + ctype + payload + struct.pack(">I", crc)


def _center_crop_png_square(png_bytes: bytes) -> bytes:
    """Pure-stdlib center 1:1 square crop for standard 8-bit RGB/RGBA PNGs (returns input unchanged if already square)."""
    if len(png_bytes) < 33 or not png_bytes.startswith(_PNG_MAGIC):
        return png_bytes
    pos = 8
    ihdr: Optional[bytes] = None
    idat_parts: list[bytes] = []
    while pos + 12 <= len(png_bytes):
        clen = struct.unpack(">I", png_bytes[pos : pos + 4])[0]
        ctype = png_bytes[pos + 4 : pos + 8]
        data_end = pos + 8 + clen
        if data_end + 4 > len(png_bytes):
            return png_bytes
        cdata = png_bytes[pos + 8 : data_end]
        pos = data_end + 4
        if ctype == b"IHDR":
            ihdr = cdata
        elif ctype == b"IDAT":
            idat_parts.append(cdata)
        elif ctype == b"IEND":
            break
    if ihdr is None or len(ihdr) != 13 or not idat_parts:
        return png_bytes
    w, h, bit_depth, color_type, comp, filt, interlace = struct.unpack(">IIBBBBB", ihdr)
    if w == h or w <= 0 or h <= 0 or w > 4096 or h > 4096:
        return png_bytes
    if bit_depth != 8 or color_type not in (2, 6) or comp != 0 or filt != 0 or interlace != 0:
        return png_bytes
    bpp = 3 if color_type == 2 else 4
    stride = w * bpp
    try:
        raw = zlib.decompress(b"".join(idat_parts))
    except zlib.error:
        return png_bytes
    if len(raw) < h * (stride + 1):
        return png_bytes

    rows: list[bytearray] = []
    prev = bytearray(stride)
    offset = 0
    for _ in range(h):
        ftype = raw[offset]
        offset += 1
        src_row = raw[offset : offset + stride]
        offset += stride
        cur = bytearray(stride)
        if ftype == 0:
            cur[:] = src_row
        elif ftype == 1:
            for i in range(stride):
                left = cur[i - bpp] if i >= bpp else 0
                cur[i] = (src_row[i] + left) & 0xFF
        elif ftype == 2:
            for i in range(stride):
                cur[i] = (src_row[i] + prev[i]) & 0xFF
        elif ftype == 3:
            for i in range(stride):
                left = cur[i - bpp] if i >= bpp else 0
                cur[i] = (src_row[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:
            for i in range(stride):
                a = cur[i - bpp] if i >= bpp else 0
                b = prev[i]
                c = prev[i - bpp] if i >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if (pa <= pb and pa <= pc) else (b if pb <= pc else c)
                cur[i] = (src_row[i] + pr) & 0xFF
        else:
            return png_bytes
        rows.append(cur)
        prev = cur

    side = min(w, h)
    x0 = ((w - side) // 2) * bpp
    x1 = x0 + side * bpp
    y0 = (h - side) // 2
    out_raw = bytearray()
    for y in range(y0, y0 + side):
        out_raw.append(0)
        out_raw.extend(rows[y][x0:x1])

    new_ihdr = struct.pack(">IIBBBBB", side, side, 8, color_type, 0, 0, 0)
    compressed = zlib.compress(bytes(out_raw), level=6)
    return _PNG_MAGIC + _png_chunk(b"IHDR", new_ihdr) + _png_chunk(b"IDAT", compressed) + _png_chunk(b"IEND", b"")


_GALLERY_UID_RE = re.compile(r"^[A-Za-z0-9_-]{3,48}$")
_GALLERY_FILE_RE = re.compile(r"^(GA411|GA811)_([A-Za-z0-9_-]{3,48})$")
_MAX_GALLERY_FILE_BYTES = 4 * 1024 * 1024


def _extract_gallery_jpeg(path: Path) -> Optional[tuple[bytes, dict[str, Any]]]:
    """Extract the embedded JPEG image and metadata from a GTA VI Phone Gallery (ASAV PHOTO) file."""
    try:
        if not path.is_file() or path.is_symlink():
            return None
        st = path.stat()
        if st.st_size < 128 or st.st_size > _MAX_GALLERY_FILE_BYTES:
            return None
        raw = path.read_bytes()
    except OSError:
        return None
    soi = raw.find(b"\xff\xd8\xff")
    if soi < 0 or soi > 4096:
        return None

    meta: dict[str, Any] = {}
    jidx = raw.rfind(b"JSON{")
    if jidx > soi:
        jend = raw.find(b"\x00", jidx)
        jblob = raw[jidx + 4 : jend if jend > jidx else len(raw)]
        try:
            parsed = json.loads(jblob.decode("utf-8", errors="ignore"))
            if isinstance(parsed, dict):
                meta = parsed
        except ValueError:
            pass

    jpeg: Optional[bytes] = None
    sz = meta.get("size")
    if isinstance(sz, int) and 64 <= sz <= len(raw) - soi:
        cand = raw[soi : soi + sz]
        if cand.endswith(b"\xff\xd9"):
            jpeg = cand
    if jpeg is None:
        search_end = jidx if jidx > soi else len(raw)
        eoi = raw.rfind(b"\xff\xd9", soi, search_end)
        if eoi > soi:
            jpeg = raw[soi : eoi + 2]
    if jpeg is None or len(jpeg) < 128:
        return None
    return jpeg, meta


def _collect_gallery_entries(
    cfg: dict[str, Any],
    active_vise_path: Optional[Path] = None,
) -> dict[str, dict[str, Any]]:
    """Scan all detected GTA VI runner data directories for in-game Phone Gallery photos (7952987A/storage/GA*)."""
    data_dirs = detect_larp_data_dirs(
        str((cfg.get("paths") or {}).get("larp_data_dir") or "auto"),
        active_vise_path,
    )
    entries: dict[str, dict[str, Any]] = {}
    for ddir in data_dirs:
        storage_dir = ddir / "7952987A" / "storage"
        try:
            if not storage_dir.is_dir() or storage_dir.is_symlink():
                continue
            children = list(storage_dir.iterdir())
        except OSError:
            continue
        for fp in children:
            m = _GALLERY_FILE_RE.match(fp.name)
            if not m:
                continue
            prefix, uid = m.group(1), m.group(2)
            kind = "square" if prefix == "GA811" else "wide"
            try:
                if not fp.is_file() or fp.is_symlink():
                    continue
                st = fp.stat()
                if st.st_size < 128 or st.st_size > _MAX_GALLERY_FILE_BYTES:
                    continue
            except OSError:
                continue
            rec = entries.get(uid)
            if rec is None:
                rec = {
                    "uid": uid,
                    "created_at": int(st.st_mtime),
                    "square_path": None,
                    "wide_path": None,
                    "width": 960 if kind == "wide" else 536,
                    "height": 536,
                    "title": "",
                }
                entries[uid] = rec
            if kind == "square" and rec["square_path"] is None:
                rec["square_path"] = fp
            elif kind == "wide" and rec["wide_path"] is None:
                rec["wide_path"] = fp
            if int(st.st_mtime) > int(rec["created_at"]):
                rec["created_at"] = int(st.st_mtime)
    return entries


def _scan_ingame_phone_gallery(
    cfg: dict[str, Any],
    active_vise_path: Optional[Path] = None,
    max_items: int = 48,
) -> list[dict[str, Any]]:
    """Return sorted newest-first metadata for in-game Phone Gallery photos (strictly zero local paths exposed)."""
    entries = _collect_gallery_entries(cfg, active_vise_path=active_vise_path)
    out: list[dict[str, Any]] = []
    for uid, rec in entries.items():
        probe_p = rec.get("wide_path") or rec.get("square_path")
        created_at = int(rec.get("created_at") or 0)
        width = int(rec.get("width") or 960)
        height = int(rec.get("height") or 536)
        title = ""
        if isinstance(probe_p, Path):
            extracted = _extract_gallery_jpeg(probe_p)
            if extracted is None:
                continue
            _, meta = extracted
            if isinstance(meta.get("creat"), (int, float)) and int(meta["creat"]) > 1_500_000_000:
                created_at = int(meta["creat"])
            if isinstance(meta.get("width"), int) and meta["width"] > 0:
                width = meta["width"]
            if isinstance(meta.get("height"), int) and meta["height"] > 0:
                height = meta["height"]
            raw_title = str(meta.get("title") or "").strip()
            if raw_title and raw_title.lower() not in ("", "photo", "snapmatic"):
                title = raw_title[:48]
        out.append({
            "uid": uid,
            "created_at": created_at,
            "has_square": rec.get("square_path") is not None,
            "has_wide": rec.get("wide_path") is not None,
            "width": width,
            "height": height,
            "title": title,
        })
    out.sort(key=lambda item: int(item.get("created_at") or 0), reverse=True)
    return out[: max(1, int(max_items))]


def _find_gallery_photo_bytes(
    cfg: dict[str, Any],
    uid: str,
    kind: str = "square",
    active_vise_path: Optional[Path] = None,
) -> Optional[bytes]:
    """Return extracted raw JPEG bytes for a specific in-game Phone Gallery UID ('square' or 'wide')."""
    clean_uid = str(uid or "").strip()
    if not _GALLERY_UID_RE.match(clean_uid):
        return None
    entries = _collect_gallery_entries(cfg, active_vise_path=active_vise_path)
    rec = entries.get(clean_uid)
    if rec is None:
        return None
    order = ("wide_path", "square_path") if kind == "wide" else ("square_path", "wide_path")
    for key in order:
        fp = rec.get(key)
        if isinstance(fp, Path):
            extracted = _extract_gallery_jpeg(fp)
            if extracted is not None:
                return extracted[0]
    return None


class _ActivePlayerHeartbeat:
    """
    Transparent, zero-PII, non-blocking background heartbeat for the website's 'Playing Now' counter.
    - Generates a fresh random ephemeral token per GTA VI launch (never saved to disk, zero personal info).
    - Runs strictly on a short daemon thread in gta6_rpc.py (0.00 ms impact on GTA VI).
    - Default ON with upfront transparency & 1-click OFF toggle in Web Studio Live Settings.
    """

    def __init__(self, url: str = PLAYING_HEARTBEAT_URL) -> None:
        self.url = url
        self._session_id: str = ""
        self._last_sent_at: float = 0.0
        self._active: bool = False
        self._lock = threading.Lock()

    def _send_async(self, pid: str, playing: bool) -> None:
        if not pid or not self.url.startswith("https://"):
            return

        def _worker() -> None:
            try:
                body = json.dumps({"pid": pid, "playing": bool(playing)}, separators=(",", ":")).encode("utf-8")
                req = urllib.request.Request(
                    self.url,
                    data=body,
                    method="POST",
                    headers={
                        "Content-Type": "application/json",
                        "User-Agent": f"GTA-VI-Rich-Presence/{APP_VERSION}",
                    },
                )
                with urllib.request.urlopen(req, timeout=4.0) as resp:
                    resp.read(256)
            except Exception:
                pass

        threading.Thread(target=_worker, name="gta6-rpc-playing-ping", daemon=True).start()

    def update(self, *, game_running: bool, enabled: bool) -> None:
        now = time.monotonic()
        send_args: Optional[tuple[str, bool]] = None
        with self._lock:
            want_active = bool(game_running and enabled)
            if want_active:
                if not self._active or not self._session_id:
                    self._session_id = secrets.token_hex(16)
                    self._active = True
                    self._last_sent_at = now
                    send_args = (self._session_id, True)
                elif (now - self._last_sent_at) >= PLAYING_HEARTBEAT_INTERVAL_SEC:
                    self._last_sent_at = now
                    send_args = (self._session_id, True)
            elif self._active and self._session_id:
                old_pid = self._session_id
                self._active = False
                self._session_id = ""
                self._last_sent_at = 0.0
                send_args = (old_pid, False)
        if send_args is not None:
            self._send_async(send_args[0], send_args[1])

    def stop(self) -> None:
        self.update(game_running=False, enabled=False)


def _save_custom_slot_local_png(
    config_path: Path,
    cfg: dict[str, Any],
    slot: str,
    png_bytes: Optional[bytes],
    vise_path: Optional[Path] = None,
) -> bool:
    """Mirror a custom Large/Jason/Lucia/Together PNG locally & into runner scripts/ for live 3D Phone App display."""
    if slot not in CUSTOM_IMAGE_SLOTS:
        return False
    canon = config_path.parent / f"custom_slot_{slot}.png"
    fname = f"discord_rpc_custom_{slot}.png"
    targets = _collect_wallpaper_target_dirs(config_path, cfg, vise_path=vise_path)
    if not png_bytes:
        for fp in [canon] + [t / fname for t in targets]:
            try:
                if fp.is_file() and not fp.is_symlink():
                    fp.unlink()
            except OSError:
                pass
        return True
    if len(png_bytes) > MAX_CUSTOM_IMAGE_BYTES or not png_bytes.startswith(_PNG_MAGIC):
        return False
    dims = _png_dimensions(png_bytes)
    if dims is None or dims[0] > 2048 or dims[1] > 2048:
        return False
    _atomic_write_bytes_safe(canon, png_bytes)
    for tdir in targets:
        _atomic_write_bytes_safe(tdir / fname, png_bytes)
    return True


def _save_custom_wallpaper(
    config_path: Path,
    cfg: dict[str, Any],
    png_bytes: bytes,
    blur_bytes: Optional[bytes] = None,
    vise_path: Optional[Path] = None,
    accent_idx: Optional[int] = None,
) -> tuple[bool, str, int]:
    """Validate and save a custom 3D Phone App wallpaper PNG (+ optional frosted blur PNG) locally."""
    if not png_bytes or len(png_bytes) > MAX_CUSTOM_IMAGE_BYTES or not png_bytes.startswith(_PNG_MAGIC):
        return False, "Wallpaper must be a valid PNG image under 8 MB.", int(cfg.get("custom_wallpaper_version", 0) or 0)
    dims = _png_dimensions(png_bytes)
    if dims is None or dims[0] > 2048 or dims[1] > 2048:
        return False, "Wallpaper PNG dimensions must be at most 2048x2048 pixels.", int(cfg.get("custom_wallpaper_version", 0) or 0)
    if blur_bytes is not None:
        bdims = _png_dimensions(blur_bytes)
        if not blur_bytes or len(blur_bytes) > MAX_CUSTOM_IMAGE_BYTES or bdims is None or bdims[0] > 2048 or bdims[1] > 2048:
            blur_bytes = None

    canon_wp, canon_blur = _canonical_wallpaper_paths(config_path)
    if not _atomic_write_bytes_safe(canon_wp, png_bytes):
        return False, "Could not save custom wallpaper to disk.", int(cfg.get("custom_wallpaper_version", 0) or 0)
    if blur_bytes:
        _atomic_write_bytes_safe(canon_blur, blur_bytes)
    else:
        try:
            if canon_blur.is_file() and not canon_blur.is_symlink():
                canon_blur.unlink()
        except OSError:
            pass

    synced = 0
    for target_dir in _collect_wallpaper_target_dirs(config_path, cfg, vise_path=vise_path):
        if _atomic_write_bytes_safe(target_dir / CUSTOM_WALLPAPER_FILENAME, png_bytes):
            synced += 1
        blur_dest = target_dir / CUSTOM_WALLPAPER_BLUR_FILENAME
        if blur_bytes:
            _atomic_write_bytes_safe(blur_dest, blur_bytes)
        else:
            try:
                if blur_dest.is_file() and not blur_dest.is_symlink():
                    blur_dest.unlink()
            except OSError:
                pass

    ver = int(cfg.get("custom_wallpaper_version", 0) or 0) + 1
    cfg["custom_wallpaper_version"] = ver
    if isinstance(accent_idx, int) and 1 <= accent_idx <= 13:
        cfg["custom_wallpaper_accent"] = accent_idx
    save_config(config_path, cfg)
    return True, ("" if synced > 0 else "Saved locally — will sync automatically next time GTA VI runs."), ver


def _clear_custom_wallpaper(
    config_path: Path,
    cfg: dict[str, Any],
    vise_path: Optional[Path] = None,
) -> int:
    """Remove the user's custom 3D Phone App wallpaper locally and from all detected runner folders."""
    for p in _canonical_wallpaper_paths(config_path):
        try:
            if p.is_file() and not p.is_symlink():
                p.unlink()
        except OSError:
            pass
    for target_dir in _collect_wallpaper_target_dirs(config_path, cfg, vise_path=vise_path):
        for fname in (CUSTOM_WALLPAPER_FILENAME, CUSTOM_WALLPAPER_BLUR_FILENAME):
            fp = target_dir / fname
            try:
                if fp.is_file() and not fp.is_symlink():
                    fp.unlink()
            except OSError:
                pass
    ver = int(cfg.get("custom_wallpaper_version", 0) or 0) + 1
    cfg["custom_wallpaper_version"] = ver
    save_config(config_path, cfg)
    return ver


def _make_1x1_ack_png() -> bytes:
    def _chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 6, 0, 0, 0)
    idat = zlib.compress(b"\x00\x00\x00\x00\x00", 9)
    return _PNG_MAGIC + _chunk(b"IHDR", ihdr) + _chunk(b"IDAT", idat) + _chunk(b"IEND", b"")


_TINY_ACK_PNG_BYTES = _make_1x1_ack_png()


def _sync_custom_wallpaper_to_vise(
    config_path: Path,
    cfg: dict[str, Any],
    vise_path: Optional[Path],
) -> None:
    """Mirror saved custom_wallpaper.png (+ blur) into an active runner's scripts/ folder on game launch."""
    if vise_path is None:
        return
    canon_wp, canon_blur = _canonical_wallpaper_paths(config_path)
    if not canon_wp.is_file() or canon_wp.is_symlink():
        return
    try:
        wp_stat = canon_wp.stat()
    except OSError:
        return
    target_dirs: list[Path] = []
    s_dir = vise_path.parent.parent
    if s_dir.is_dir() and not s_dir.is_symlink():
        target_dirs.append(s_dir)
    pkg_assets = s_dir.parent / "mods" / "gta-vi-rich-presence" / "assets"
    if pkg_assets.is_dir() and not pkg_assets.is_symlink():
        target_dirs.append(pkg_assets)
    for tdir in target_dirs:
        try:
            for stale in tdir.glob("discord_rpc_wp_ack_*.png"):
                if stale.is_file() and not stale.is_symlink():
                    stale.unlink()
        except OSError:
            pass
        # Also mirror any saved custom portrait / large icon PNGs for the 3D Phone App preview card
        for slot in CUSTOM_IMAGE_SLOTS:
            c_slot = config_path.parent / f"custom_slot_{slot}.png"
            if c_slot.is_file() and not c_slot.is_symlink():
                d_slot = tdir / f"discord_rpc_custom_{slot}.png"
                try:
                    cs = c_slot.stat()
                    if not d_slot.is_file() or d_slot.stat().st_size != cs.st_size or d_slot.stat().st_mtime < cs.st_mtime:
                        _atomic_write_bytes_safe(d_slot, c_slot.read_bytes())
                except OSError:
                    pass
        dst = tdir / CUSTOM_WALLPAPER_FILENAME
        need_copy = True
        try:
            if dst.is_file() and not dst.is_symlink():
                ds = dst.stat()
                if ds.st_size == wp_stat.st_size and ds.st_mtime >= wp_stat.st_mtime:
                    need_copy = False
        except OSError:
            pass
        if need_copy:
            try:
                _atomic_write_bytes_safe(dst, canon_wp.read_bytes())
            except OSError:
                pass
        if canon_blur.is_file() and not canon_blur.is_symlink():
            bdst = tdir / CUSTOM_WALLPAPER_BLUR_FILENAME
            try:
                bstat = canon_blur.stat()
                need_b = not (bdst.is_file() and not bdst.is_symlink() and bdst.stat().st_size == bstat.st_size and bdst.stat().st_mtime >= bstat.st_mtime)
                if need_b:
                    _atomic_write_bytes_safe(bdst, canon_blur.read_bytes())
            except OSError:
                pass


def _normalize_config_buttons(cfg: dict[str, Any]) -> list[dict[str, str]]:
    """Return a clean 2-element list of Discord profile button dicts from cfg."""
    defaults = DEFAULT_CONFIG["buttons"]
    raw_btns = cfg.get("buttons") if isinstance(cfg.get("buttons"), list) else []
    out: list[dict[str, str]] = []
    for idx in range(2):
        src = raw_btns[idx] if idx < len(raw_btns) and isinstance(raw_btns[idx], dict) else defaults[idx]
        out.append({
            "label": str(src.get("label") or defaults[idx]["label"]).strip()[:32],
            "url": str(src.get("url") or defaults[idx]["url"]).strip()[:512],
        })
    return out


def _sanitize_custom_button_2(label: Any, url: Any) -> tuple[Optional[dict[str, str]], str]:
    """Validate custom Button 2 text (1-32 chars) and link (http/https, <= 512 chars, no spaces)."""
    clean_lbl = str(label or "").strip()
    clean_url = str(url or "").strip()
    if not clean_lbl:
        return None, "Button text cannot be empty."
    if len(clean_lbl) > 32:
        return None, "Discord button text must be 32 characters or fewer."
    if not clean_url:
        return None, "Button link cannot be empty."
    if len(clean_url) > 512 or any(ch.isspace() or ord(ch) < 32 for ch in clean_url):
        return None, "Button link must not contain spaces and must be 512 characters or fewer."
    if not clean_url.startswith(("https://", "http://")):
        return None, "Button link must start with https:// or http://."
    parsed = urllib.parse.urlsplit(clean_url)
    if not parsed.netloc or "." not in parsed.netloc:
        return None, "Enter a valid website link (for example, https://discord.gg/...)."
    return {"label": clean_lbl, "url": clean_url}, ""


_DASHBOARD_BOOL_KEYS: frozenset[str] = frozenset({
    "enabled",
    "show_mission",
    "show_chapter",
    "show_progress",
    "show_location",
    "show_precise_location",
    "show_character",
    "show_character_icon",
    "solo_character_icon",
    "use_official_app_id",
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
    "show_clock",
    "use_12h_clock",
    "show_weather",
    "show_money",
    "show_speed",
    "show_fps",
    "show_elapsed",
    "use_mph",
    "show_phone_app",
    "phone_icon_match",
    "share_active_player_ping",
    "show_multiplayer",
    "detect_mods",
})

_DASHBOARD_INT_RANGES: dict[str, tuple[int, int]] = {
    "icon_option": (1, 6),
    "character_icon_style": (1, 6),
    "real_car_names": (1, 3),
    "song_button_service": (1, 5),
}

_DASHBOARD_FEEDBACK_CATEGORIES: frozenset[str] = frozenset({
    "rpc_not_showing",
    "wrong_location",
    "wrong_mission",
    "missing_vehicle",
    "missing_song",
    "wrong_activity",
    "bug_report",
    "suggestion",
})


def _safe_os_label() -> str:
    if sys.platform == "win32":
        return "Windows"
    if sys.platform == "darwin":
        return "macOS"
    try:
        osr = Path("/etc/os-release")
        if osr.is_file() and "steamos" in osr.read_text(encoding="utf-8", errors="ignore").lower():
            return "SteamOS"
    except OSError:
        pass
    return "Linux"


def _classify_save_source_tag(save_path: Optional[Path]) -> str:
    """Map a save file path to a generic runner tag only (never includes usernames or local paths)."""
    if save_path is None:
        return "none"
    low = str(save_path).replace("\\", "/").lower()
    for needle, tag in (
        ("vodka-continued", "vodka_continued"),
        ("vodkacontinued", "vodka_continued"),
        ("suspect", "suspect"),
        ("tequila", "tequila"),
        ("coroq", "coroq"),
        ("kelvaroq", "kelvaroq"),
        ("darner", "darner"),
        ("clancy", "clancy"),
        ("polka", "polka"),
        ("pengvin", "pengvin"),
        ("warp-hustler", "warp"),
        ("hustleramd", "hustler_amd"),
        ("hustler", "hustler"),
        ("kytyps5", "kyty_ps5"),
        ("larp-epoch3", "larp"),
        ("larp", "larp"),
        ("vodka", "vodka"),
    ):
        if needle in low:
            return tag
    return "runner"


def _format_safe_save_tag(save_info: Optional[dict[str, Any]], now_ts: Optional[float] = None) -> str:
    if not isinstance(save_info, dict) or not save_info:
        return "none"
    tag = str(save_info.get("source_tag") or "runner").strip().lower()[:20]
    pct = save_info.get("completion_pct")
    pct_s = f"{float(pct):.1f}%" if isinstance(pct, (int, float)) else ""
    age_s = ""
    mt = save_info.get("mtime")
    if isinstance(mt, (int, float)) and mt > 0:
        diff = max(0, int((now_ts if now_ts is not None else time.time()) - float(mt)))
        if diff < 3600:
            age_s = f"{max(1, diff // 60)}m"
        elif diff < 86400:
            age_s = f"{diff // 3600}h"
        else:
            age_s = f"{diff // 86400}d"
    core = f"{tag}:{pct_s}" if pct_s else tag
    return f"{core}({age_s})" if age_s else core


def _build_safe_diagnostics_line(
    *,
    discord_connected: bool,
    game_running: bool,
    vise_online: bool,
    rpc_enabled: bool = True,
    save_info: Optional[dict[str, Any]] = None,
    vise_live: Optional[dict[str, Any]] = None,
    real_car_logos: bool = False,
    custom_radio: bool = False,
    tequila_conflict: bool = False,
    coroq_conflict: bool = False,
    americas_conflict: bool = False,
    hosting_sixm: bool = False,
    relay_mode: str = "local",
) -> str:
    """Build a compact, strictly zero-PII diagnostics string (<=220 chars) for bug reports."""
    parts = [
        f"OS:{_safe_os_label()}",
        f"DC:{'OK' if discord_connected else 'Off'}",
        f"Game:{'Live' if game_running else 'Idle'}",
        f"VISE:{'Online' if vise_online else 'Off'}",
    ]
    if not rpc_enabled:
        parts.append("RPC:Paused")
    if relay_mode in ("receive", "send"):
        parts.append(f"Relay:{'rx' if relay_mode == 'receive' else 'tx'}")
    sv = _format_safe_save_tag(save_info)
    if sv != "none":
        parts.append(f"Save:{sv}")
    vl = vise_live if isinstance(vise_live, dict) else {}
    if vl:
        flags = [
            f"veh={1 if vl.get('in_vehicle') else 0}",
            f"ph={1 if vl.get('phone_open') else 0}",
            f"cut={1 if vl.get('in_cutscene') else 0}",
        ]
        ch = vl.get("story_chapter")
        if isinstance(ch, (int, float)) and 1 <= int(ch) <= 5:
            flags.append(f"ch={int(ch)}")
        wh = vl.get("weather_hash")
        if isinstance(wh, (int, float)) and int(wh) != 0:
            flags.append(f"w=0x{int(wh) & 0xFFFFFFFF:X}")
        rl = vl.get("rain_level")
        if isinstance(rl, (int, float)) and float(rl) > 0.0:
            flags.append(f"r={float(rl):.1f}")
        if real_car_logos:
            flags.append("rcl=1")
        if custom_radio:
            flags.append("cr=1")
        if hosting_sixm:
            flags.append("sixm=1")
        if tequila_conflict:
            flags.append("teq_rpc=1")
        if coroq_conflict:
            flags.append("cor_rpc=1")
        if americas_conflict:
            flags.append("al_rpc=1")
        parts.append("Flags:" + " ".join(flags))
    elif hosting_sixm:
        parts.append("SixM:Host")
    return " | ".join(parts)[:220]


def parse_playground_preset_code(raw: str) -> dict[str, Any]:
    """Decode a website Playground share URL (?preset=...) or GTA6RPC-v1:... preset code into display updates."""
    text = str(raw or "").strip()
    if not text:
        return {}
    if "preset=" in text:
        try:
            parsed = urllib.parse.urlsplit(text)
            qs = urllib.parse.parse_qs(parsed.query)
            if qs.get("preset"):
                text = qs["preset"][0]
            elif "preset=" in parsed.fragment:
                frag_qs = urllib.parse.parse_qs(parsed.fragment.split("?", 1)[-1])
                if frag_qs.get("preset"):
                    text = frag_qs["preset"][0]
        except Exception:
            pass
    if text.lower().startswith("gta6rpc-v1:"):
        text = text.split(":", 1)[1]
    pairs: dict[str, str] = {}
    for part in re.split(r"[,&;]+", text):
        if "=" not in part:
            continue
        k, v = part.split("=", 1)
        pairs[k.strip().lower()] = v.strip().lower()

    out: dict[str, Any] = {}
    ic = pairs.get("ic")
    if ic in ("0", "1", "2", "3"):
        out["icon_option"] = int(ic) + 1
        out["show_runner_logo"] = False
    elif ic == "postcard":
        out["icon_option"] = 5
        out["show_runner_logo"] = False
    elif ic == "14":
        out["show_runner_logo"] = True

    ps = pairs.get("ps")
    if ps in ("0", "1", "2", "3", "4"):
        out["character_icon_style"] = int(ps) + 1
        out["show_character_icon"] = True

    rc = pairs.get("rc")
    if rc == "1":
        out["real_car_names"] = 2
    elif rc == "0":
        out["real_car_names"] = 1
    elif rc == "2":
        out["real_car_names"] = 3

    for short_k, disp_k in (
        ("cp", "show_chapter"),
        ("wt", "show_wanted"),
        ("mn", "show_money"),
        ("sp", "show_speed"),
        ("fps", "show_fps"),
        ("bt", "show_button_1"),
        ("solo", "solo_character_icon"),
        ("rl", "radio_listening_mode"),
    ):
        if pairs.get(short_k) in ("0", "1"):
            out[disp_k] = pairs[short_k] == "1"

    if pairs.get("sc") in ("radio", "custom_radio"):
        out["show_radio"] = True
        out["radio_listening_mode"] = True

    return out


_WEB_OVERRIDE_UNSET = "__UNSET__"
_WEB_PREFS_KEYS: frozenset[str] = frozenset({"show_phone_app", "phone_icon_match"})


def _resolve_effective_display(
    cfg: dict[str, Any],
    vise_overrides: Optional[dict[str, Any]] = None,
    *,
    mutate_cfg: bool = False,
) -> tuple[dict[str, Any], bool]:
    """Compute effective display settings, honoring both in-game toggles and newer Web Dashboard overrides."""
    eff = dict(DEFAULT_CONFIG["display"])
    cfg_disp = cfg.get("display")
    if isinstance(cfg_disp, dict):
        eff.update(cfg_disp)
    vo = vise_overrides if isinstance(vise_overrides, dict) else {}
    mutated = False

    if cfg.get("prefer_ingame_menu_toggles", True) and vo:
        vise_wpr = int(vo.get("web_prefs_rev", 0) or 0)
        local_wpr = int(cfg.get("web_prefs_rev", 0) or 0)
        for k, v in vo.items():
            if k in _WEB_PREFS_KEYS:
                if vise_wpr >= local_wpr and isinstance(v, bool):
                    eff[k] = v
            elif k in _DASHBOARD_BOOL_KEYS or k in _DASHBOARD_INT_RANGES:
                eff[k] = v

    raw_web_ov = cfg.get("web_overrides")
    if isinstance(raw_web_ov, dict) and raw_web_ov:
        target_web_ov = raw_web_ov if mutate_cfg else {k: (dict(v) if isinstance(v, dict) else v) for k, v in raw_web_ov.items()}
        for k in list(target_web_ov.keys()):
            if k in _WEB_PREFS_KEYS or (k not in _DASHBOARD_BOOL_KEYS and k not in _DASHBOARD_INT_RANGES):
                if mutate_cfg:
                    target_web_ov.pop(k, None)
                    mutated = True
                continue
            entry = target_web_ov.get(k)
            if not isinstance(entry, dict) or "val" not in entry:
                if mutate_cfg:
                    target_web_ov.pop(k, None)
                    mutated = True
                continue
            ov_val = entry["val"]
            ov_base = entry.get("vise_base", _WEB_OVERRIDE_UNSET)
            if k in vo:
                cur_vi = vo[k]
                if ov_base == _WEB_OVERRIDE_UNSET:
                    # First sighting of VISE's baseline after a pre-launch Web edit: latch it so Web choice survives launch
                    if mutate_cfg:
                        entry["vise_base"] = cur_vi
                        mutated = True
                    eff[k] = ov_val
                elif cur_vi != ov_base:
                    # Player explicitly changed this toggle in-game (3D Phone App / F4 menu) — let in-game win
                    if mutate_cfg:
                        target_web_ov.pop(k, None)
                        mutated = True
                else:
                    eff[k] = ov_val
            else:
                eff[k] = ov_val
    return eff, mutated


def _record_web_overrides(
    cfg: dict[str, Any],
    applied: dict[str, Any],
    vise_overrides: Optional[dict[str, Any]] = None,
) -> None:
    """Persist per-key Web Dashboard overrides with their VISE baseline so standalone --dashboard edits stick."""
    if not applied:
        return
    web_ov = cfg.get("web_overrides")
    if not isinstance(web_ov, dict):
        web_ov = {}
        cfg["web_overrides"] = web_ov
    vo = vise_overrides if isinstance(vise_overrides, dict) else {}
    for k, v in applied.items():
        if k in _WEB_PREFS_KEYS:
            continue
        if k in _DASHBOARD_BOOL_KEYS or k in _DASHBOARD_INT_RANGES:
            web_ov[k] = {
                "val": v,
                "vise_base": vo[k] if k in vo else _WEB_OVERRIDE_UNSET,
            }


def _apply_dashboard_display_updates(
    config_path: Path,
    cfg: dict[str, Any],
    updates: Optional[dict[str, Any]] = None,
    *,
    preset_mode: Optional[str] = None,
    reset: bool = False,
    button_2: Optional[dict[str, str]] = None,
    reset_button_2: bool = False,
    vise_overrides: Optional[dict[str, Any]] = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Validate and apply Web Dashboard display & Button 2 updates to config.json."""
    disp = cfg.setdefault("display", dict(DEFAULT_CONFIG["display"]))
    applied: dict[str, Any] = {}

    if reset_button_2:
        btns = _normalize_config_buttons(cfg)
        btns[1] = dict(DEFAULT_BUTTON_2)
        cfg["buttons"] = btns
        applied["button_2"] = dict(btns[1])
    elif isinstance(button_2, dict):
        btns = _normalize_config_buttons(cfg)
        btns[1] = {"label": str(button_2["label"]), "url": str(button_2["url"])}
        cfg["buttons"] = btns
        disp["button_2_use_runner"] = False
        applied["button_2_use_runner"] = False
        applied["button_2"] = dict(btns[1])

    if reset:
        keep_multiplayer = bool(disp.get("show_multiplayer", True))
        keep_detect_mods = bool(disp.get("detect_mods", True))
        fresh = dict(DEFAULT_CONFIG["display"])
        fresh["show_multiplayer"] = keep_multiplayer
        fresh["detect_mods"] = keep_detect_mods
        disp.clear()
        disp.update(fresh)
        cfg["active_preset"] = "default"
        cfg["user_default_display"] = dict(disp)
        _record_web_overrides(cfg, fresh, vise_overrides=vise_overrides)
        save_config(config_path, cfg)
        eff_disp, _ = _resolve_effective_display(cfg, vise_overrides, mutate_cfg=False)
        return eff_disp, dict(fresh)

    if preset_mode is not None:
        pm = str(preset_mode).strip().lower()
        if pm in ("default", "minimal", "max", "streamer"):
            keep_multiplayer = bool(disp.get("show_multiplayer", True))
            keep_detect_mods = bool(disp.get("detect_mods", True))
            cur_pm = str(cfg.get("active_preset", "default")).lower()
            if cur_pm == "default" and pm != "default":
                cfg["user_default_display"] = dict(disp)
            cfg["active_preset"] = pm
            if pm == "default":
                restored = dict(DEFAULT_CONFIG["display"])
                saved_def = cfg.get("user_default_display")
                if isinstance(saved_def, dict):
                    restored.update(saved_def)
                restored["show_multiplayer"] = keep_multiplayer
                restored["detect_mods"] = keep_detect_mods
                disp.update(restored)
                applied.update(restored)
            else:
                p_vals = dict(SETTINGS_PRESETS.get(pm) or {})
                disp.update(p_vals)
                disp["show_multiplayer"] = keep_multiplayer
                disp["detect_mods"] = keep_detect_mods
                applied.update(p_vals)

    if isinstance(updates, dict):
        if updates and cfg.get("active_preset", "default") != "default":
            # Unlock editable default preset when user explicitly edits individual toggles
            only_global = all(
                k in (
                    "enabled", "use_official_app_id", "character_icon_style", "real_car_names",
                    "show_phone_app", "phone_icon_match", "share_active_player_ping",
                    "show_multiplayer", "detect_mods",
                )
                for k in updates
            )
            if not only_global:
                cfg["active_preset"] = "default"
        for k, v in updates.items():
            if k in _DASHBOARD_BOOL_KEYS:
                bval = bool(v)
                disp[k] = bval
                applied[k] = bval
            elif k in _DASHBOARD_INT_RANGES:
                lo, hi = _DASHBOARD_INT_RANGES[k]
                try:
                    ival = int(v)
                except (TypeError, ValueError):
                    continue
                if lo <= ival <= hi:
                    disp[k] = ival
                    applied[k] = ival

    if cfg.get("active_preset", "default") == "default":
        cfg["user_default_display"] = dict(disp)
    _record_web_overrides(cfg, applied, vise_overrides=vise_overrides)
    save_config(config_path, cfg)
    eff_disp, _ = _resolve_effective_display(cfg, vise_overrides, mutate_cfg=False)
    return eff_disp, applied


def _sync_web_prefs_to_vise(
    config_path: Path,
    cfg: dict[str, Any],
    vise_path: Optional[Path] = None,
) -> int:
    """Write scripts/lib/discord_rpc_web_prefs.luau so VISE hot-reloads Show/Hide Phone App & Icon live."""
    disp = cfg.get("display") or {}
    show_app = bool(disp.get("show_phone_app", True))
    icon_match = bool(disp.get("phone_icon_match", False))
    prev_rev = int(cfg.get("web_prefs_rev", 0) or 0)
    rev = max(prev_rev + 1, int(time.time() * 1000))
    cfg["web_prefs_rev"] = rev
    save_config(config_path, cfg)

    luau_src = (
        "--!strict\n"
        "-- Auto-updated by GTA VI RPC Web Dashboard (safe to delete)\n"
        "return {\n"
        f"    rev = {rev},\n"
        f"    show_phone_app = {'true' if show_app else 'false'},\n"
        f"    phone_icon_match = {'true' if icon_match else 'false'},\n"
        "}\n"
    ).encode("utf-8")

    for target_dir in _collect_wallpaper_target_dirs(config_path, cfg, vise_path=vise_path):
        lib_dir = target_dir / "lib"
        try:
            lib_dir.mkdir(parents=True, exist_ok=True)
        except OSError:
            continue
        _atomic_write_bytes_safe(lib_dir / "discord_rpc_web_prefs.luau", luau_src)
    return rev


def _build_dashboard_hints(
    *,
    discord_connected: bool,
    vise_installed: bool,
    tequila_conflict: bool,
    coroq_conflict: bool,
    americas_conflict: bool = False,
    vise_path: Optional[Path] = None,
    check_discord: bool = True,
) -> list[dict[str, str]]:
    """Generate concise, actionable troubleshooting hints for Status & Diagnostics (empty when healthy)."""
    hints: list[dict[str, str]] = []
    if check_discord and not discord_connected:
        if sys.platform.startswith("linux"):
            body = (
                "Open Discord, Equibop, or Vesktop. In Equibop/Vesktop, enable Rich Presence (arRPC) in Settings. "
                "If using Flatpak Discord, make sure Discord IPC socket access is enabled."
            )
        else:
            body = (
                "Open Discord, Equibop, or Vesktop and make sure 'Share my detected activity' is turned on "
                "under Discord Settings -> Activity Privacy. If Discord runs as Administrator, restart Discord normally "
                "so the RPC bridge can connect."
            )
        hints.append({"severity": "warn", "title": "Discord isn't connected yet", "body": body})
    if tequila_conflict:
        hints.append({
            "severity": "warn",
            "title": "Tequila built-in RPC conflict",
            "body": "Disable Tequila -> Settings -> Game & Paths -> Discord Rich Presence so it doesn't overwrite this mod.",
        })
    if coroq_conflict:
        hints.append({
            "severity": "warn",
            "title": "Coroq built-in Discord status conflict",
            "body": "Turn off Coroq's built-in Discord status in Coroq Settings and load VISE via VISE-Hook (vise_kelvaroq_hook.dll).",
        })
    if americas_conflict:
        hints.append({
            "severity": "warn",
            "title": "Americas Launcher built-in RPC conflict",
            "body": "Turn off Discord Rich Presence in Americas Launcher Settings so it doesn't overwrite this mod.",
        })
    if vise_path is not None:
        for tip in _inspect_vise_install_health(vise_path):
            hints.append({"severity": "warn", "title": "VISE setup check", "body": tip})
    elif not vise_installed:
        hints.append({
            "severity": "info",
            "title": "VISE not detected in your runner folder",
            "body": "Install VISE v1.2.0+ in your runner folder (or switch to your active runner below) to unlock live locations, radio, and the 3D Phone App.",
        })
    return hints


_TEST_RPC_LOCK = threading.Lock()
_TEST_RPC_UNTIL: float = 0.0


def _send_test_rpc_once(cfg: dict[str, Any], duration_sec: float = 15.0) -> tuple[bool, str]:
    """Send a live 15-second GTA VI test status to Discord/Equibop/Vesktop using current user settings."""
    global _TEST_RPC_UNTIL
    now_m = time.monotonic()
    with _TEST_RPC_LOCK:
        if now_m < _TEST_RPC_UNTIL:
            rem = max(1, int(round(_TEST_RPC_UNTIL - now_m)))
            return True, f"A test status is already active on Discord ({rem}s remaining) — check your profile!"

    disp = dict(cfg.get("display") or DEFAULT_CONFIG["display"])
    if not disp.get("enabled", True):
        return False, "Discord RPC is currently paused — turn on 'Discord RPC On' in Live Settings first."
    use_official = bool(disp.get("use_official_app_id", False))
    app_id = OFFICIAL_GTA6_APP_ID if use_official else str(cfg.get("application_id", "")).strip()
    if not app_id:
        return False, "No Discord Application ID configured in config.json."

    ipc = DiscordIPC(app_id, cfg.get("paths", {}).get("ipc_socket", "auto"))
    if not ipc.connect():
        if sys.platform.startswith("linux"):
            return False, "Could not connect to Discord, Equibop, or Vesktop — make sure it's open (and arRPC is enabled in Equibop/Vesktop)."
        return False, "Could not connect to Discord, Equibop, or Vesktop — make sure Discord is running."

    sample_live = {
        "online": True,
        "protagonist": "Jason",
        "together": False,
        "in_mission": False,
        "story_chapter": 1,
        "in_vehicle": True,
        "vehicle_model": "",
        "vehicle_game_name": "Banshee",
        "activity": "Driving",
        "region": "Vice City",
        "landmark": "Vice Beach",
        "wanted_level": 2,
        "money": 42850,
        "clock_h": 18,
        "clock_m": 45,
        "speed_mph": 118,
        "speed_kph": 190,
        "weather_hash": 0,
    }
    act = build_activity(
        disp,
        cfg.get("assets") or DEFAULT_CONFIG["assets"],
        sample_live,
        {},
        None,
        int(time.time()),
        buttons_cfg=cfg.get("buttons"),
        custom_images=cfg.get("custom_images"),
    )
    if not isinstance(act, dict):
        ipc.close()
        return False, "Discord RPC is currently paused — turn on 'Discord RPC On' in Live Settings first."
    if not ipc.set_activity(act):
        ipc.close()
        return False, "Connected to Discord, but sending the test status failed — try again in a moment."

    hold_s = max(3.0, min(30.0, float(duration_sec)))
    with _TEST_RPC_LOCK:
        _TEST_RPC_UNTIL = time.monotonic() + hold_s

    def _cleanup() -> None:
        try:
            time.sleep(hold_s)
            try:
                ipc.set_activity(None)
            except Exception:
                pass
        finally:
            try:
                ipc.close()
            except Exception:
                pass

    threading.Thread(target=_cleanup, name="gta6-rpc-test-hold", daemon=True).start()
    return True, f"Sent a {int(hold_s)}-second test status to Discord! Check your profile."


def _looks_like_vise_root(root_dir: Path) -> bool:
    for marker in ("vise_core.dll", "vise_kelvaroq_hook.dll", "libvise_core.so", "libvise.so"):
        try:
            if (root_dir / marker).is_file():
                return True
        except OSError:
            pass
    return False


def _runner_label_for_scripts_dir(scripts_dir: Path) -> str:
    """Produce a friendly runner label from a detected scripts/ directory path."""
    parts = scripts_dir.parts
    # Strip trailing 'scripts', optional 'bin'/'native'/'VISE-Hook'/'program'/'amd'/'runtime'
    generic = {"scripts", "bin", "native", "vise-hook", "program", "amd", "runtime", "versions"}
    meaningful = [p for p in parts[:-1] if p and p.lower() not in generic]
    if not meaningful:
        return str(scripts_dir.parent)
    tail = meaningful[-1]
    parent_tail = meaningful[-2] if len(meaningful) >= 2 else ""
    inferred = infer_runner_id(set(), [scripts_dir.parent, scripts_dir.parent.parent], scripts_dir / ".data" / "discord_rpc.json")
    if inferred and inferred.lower() not in tail.lower():
        r_meta = DEFAULT_CONFIG["runners"].get(inferred) or {}
        r_name = str(r_meta.get("name") or inferred)
        return f"{r_name} ({tail})"
    if parent_tail and tail.lower() in ("mods", "launcher"):
        return parent_tail
    return tail


def _resolve_runner_scripts_target(raw_path: str) -> tuple[Optional[Path], str]:
    """Validate and resolve a user-provided runner folder or scripts/ path safely."""
    txt = str(raw_path or "").strip().strip('"').strip("'")
    if not txt or len(txt) > 512 or "\x00" in txt or "\n" in txt or "\r" in txt:
        return None, "Enter a valid folder path."
    p = Path(txt).expanduser()
    if not p.is_absolute() or ".." in p.parts:
        return None, "Please enter a full absolute folder path (no '..')."
    try:
        if p.is_symlink():
            return None, "Symlink paths are not allowed."
        resolved = p.resolve(strict=True)
    except OSError:
        return None, "Folder does not exist on disk."
    if not resolved.is_dir():
        return None, "Path must point to a folder."

    low_str = str(resolved).lower().rstrip("/\\")
    blocked_prefixes = (
        "/etc", "/usr", "/bin", "/sbin", "/boot", "/proc", "/sys", "/dev", "/root",
        "c:\\windows", "c:/windows",
    )
    if low_str in ("/", "c:", "c:\\", "c:/") or any(
        low_str == bp or low_str.startswith(bp + "/") or low_str.startswith(bp + "\\")
        for bp in blocked_prefixes
    ):
        return None, "Refusing to write inside a system directory."

    # Smart-resolve runner root folders -> scripts/ subfolder (matches install.sh / install.cmd)
    if resolved.name.lower() == "scripts":
        scripts_dir = resolved
    else:
        scripts_dir = None
        for sub in (
            Path("VISE-Hook") / "scripts",
            Path("bin") / "scripts",
            Path("bin") / "native" / "scripts",
            Path("native") / "scripts",
            Path("runtime") / "bin" / "scripts",
            Path("amd") / "scripts",
            Path("program") / "scripts",
            Path("scripts"),
        ):
            cand = resolved / sub
            if cand.is_dir():
                scripts_dir = cand
                break
        if scripts_dir is None:
            # If user picked a folder directly containing vise_core.dll or a runner exe, use <folder>/scripts
            if _looks_like_vise_root(resolved) or any(
                (resolved / exe).is_file()
                for exe in ("larp.exe", "darner.exe", "vodka-continued.exe", "tequila.exe", "clancy.exe", "polka.exe", "beer.exe")
            ):
                scripts_dir = resolved / "scripts"
            elif (resolved / "bin").is_dir() and _looks_like_vise_root(resolved / "bin"):
                scripts_dir = resolved / "bin" / "scripts"
            elif (resolved / "native").is_dir() and _looks_like_vise_root(resolved / "native"):
                scripts_dir = resolved / "native" / "scripts"
            else:
                return None, "That folder doesn't look like a GTA VI runner or VISE scripts/ folder (point to your runner folder or its scripts/ folder)."

    try:
        if scripts_dir.is_symlink():
            return None, "Target scripts folder cannot be a symlink."
    except OSError:
        return None, "Could not inspect target scripts folder."
    return scripts_dir, ""


def _discover_runner_scripts_dirs(
    config_path: Path,
    cfg: dict[str, Any],
    active_vise_path: Optional[Path] = None,
) -> list[dict[str, Any]]:
    """Auto-discover installed GTA VI runner scripts/ folders for 1-click switching in Web Studio."""
    candidates: list[Path] = []
    active_scripts: Optional[Path] = None
    cfg_vj = str((cfg.get("paths") or {}).get("vise_json") or "").strip()
    if cfg_vj and cfg_vj != "auto":
        try:
            cand_act = Path(cfg_vj).expanduser().parent.parent
            if cand_act.is_dir():
                active_scripts = cand_act.resolve()
                candidates.append(active_scripts)
        except OSError:
            pass
    if active_vise_path is not None:
        try:
            cand_live = active_vise_path.parent.parent
            if cand_live.is_dir():
                if active_scripts is None:
                    active_scripts = cand_live.resolve()
                candidates.append(cand_live)
        except OSError:
            pass

    if (SCRIPT_DIR.parent / "bin" / "scripts").is_dir():
        candidates.append(SCRIPT_DIR.parent / "bin" / "scripts")

    hook_dirs, _, _ = _read_script_hook_host_settings()
    for hd in hook_dirs:
        if (hd / "scripts").is_dir():
            candidates.append(hd / "scripts")
    vf_exe_dirs, _, _ = _read_vodka_family_launcher_configs()
    for ed in vf_exe_dirs:
        for sub in (ed / "scripts", ed / "bin" / "scripts", ed / "native" / "scripts"):
            if sub.is_dir():
                candidates.append(sub)
    al_runner_dirs, _, _ = _read_americas_launcher_config()
    for ad in al_runner_dirs:
        for sub in (ad / "scripts", ad / "bin" / "scripts", ad / "native" / "scripts", ad / "VISE-Hook" / "scripts"):
            if sub.is_dir():
                candidates.append(sub)

    if sys.platform == "win32":
        local_app = os.environ.get("LOCALAPPDATA")
        app_data = os.environ.get("APPDATA")
        prog_files = os.environ.get("ProgramFiles")
        for base_str in (local_app, app_data, prog_files):
            if not base_str:
                continue
            bp = Path(base_str)
            for host in ("Coroq", "Kelvaroq"):
                for sub in (bp / host / "VISE-Hook" / "scripts", bp / "Programs" / host / "VISE-Hook" / "scripts"):
                    if sub.is_dir():
                        candidates.append(sub)
            for pat in (
                "VIctoryBogdy/launcher/versions/*/bin/scripts",
                "MiniXS/*/bin/scripts",
                "MiniXS/bin/scripts",
                "warp-hustler/program/scripts",
                "Suspect/native/scripts",
                "Suspect/native/native/scripts",
                "AmericasLauncher/runners/*/bin/scripts",
                "AmericasLauncher/runners/*/scripts",
            ):
                for hit in bp.glob(pat):
                    if hit.is_dir():
                        candidates.append(hit)
    else:
        xdg_data = Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share"))
        for sub in (
            xdg_data / "PengVIn" / "scripts",
            xdg_data / "warp-hustler" / "program" / "scripts",
            xdg_data / "vesper" / "scripts",
            xdg_data / "xmem" / "scripts",
            Path("/opt/xmem/scripts"),
        ):
            if sub.is_dir():
                candidates.append(sub)
        for sibling in _LINUX_XDG_RUNNER_DIRS:
            for sub in (xdg_data / sibling / "scripts", xdg_data / sibling / "bin" / "scripts", xdg_data / sibling / "native" / "scripts"):
                if sub.is_dir():
                    candidates.append(sub)
        games_dir = Path.home() / "Games"
        if games_dir.is_dir():
            for pat in (
                "*/*/bin/scripts",
                "*/*/native/scripts",
                "*/*/VISE-Hook/scripts",
                "*/*/scripts",
                "*/bin/scripts",
                "*/native/scripts",
                "*/VISE-Hook/scripts",
            ):
                for hit in games_dir.glob(pat):
                    if hit.is_dir():
                        candidates.append(hit)

    seen: set[str] = set()
    out: list[dict[str, Any]] = []
    for c in candidates:
        try:
            if c.is_symlink() or not c.is_dir():
                continue
            rc = c.resolve()
        except OSError:
            continue
        key = str(rc).lower()
        if key in seen:
            continue
        has_vise = _looks_like_vise_root(rc.parent) or (rc / "lib" / "ui_kit_draw.luau").is_file()
        mod_inst = (rc / "discord_rpc.luau").is_file()
        is_act = bool(active_scripts is not None and str(active_scripts).lower() == key)
        if not (has_vise or mod_inst or is_act):
            continue
        seen.add(key)
        out.append({
            "path": str(rc),
            "label": _runner_label_for_scripts_dir(rc),
            "has_vise": has_vise,
            "mod_installed": mod_inst,
            "active": is_act,
        })

    out.sort(key=lambda item: (not item["active"], not item["has_vise"], not item["mod_installed"], item["label"].lower()))
    return out


def _find_bundled_scripts_src(config_path: Path) -> Optional[Path]:
    for cand in (SCRIPT_DIR / "scripts", config_path.parent / "scripts"):
        if (cand / "discord_rpc.luau").is_file():
            return cand
    return None


def _copy_mod_bundle_to_scripts_dir(
    src_scripts: Path,
    scripts_dir: Path,
    *,
    config_path: Optional[Path] = None,
    cfg: Optional[dict[str, Any]] = None,
) -> tuple[bool, str]:
    """Copy mod Luau scripts, lib modules, icons, and SFX into a runner scripts/ folder without clobbering user prefs."""
    try:
        if scripts_dir.is_symlink():
            return False, "Target scripts folder cannot be a symlink."
        scripts_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        return False, f"Could not create scripts/ folder: {exc}"

    root_files = (
        "discord_rpc.luau",
        "discord_rpc_logo.png",
        "discord_rpc_logo_clean.png",
        "discord_rpc_bg_rain.png",
        "discord_rpc_bg_rain_blur.png",
        "discord_rpc_preview.png",
    )
    copied = 0
    for fname in root_files:
        src_f = src_scripts / fname
        if src_f.is_file() and not src_f.is_symlink():
            try:
                if _atomic_write_bytes_safe(scripts_dir / fname, src_f.read_bytes()):
                    copied += 1
            except OSError:
                pass
    if copied == 0 or not (scripts_dir / "discord_rpc.luau").is_file():
        return False, "Failed to copy discord_rpc.luau into the target scripts/ folder."

    src_lib = src_scripts / "lib"
    if src_lib.is_dir():
        lib_dst = scripts_dir / "lib"
        try:
            lib_dst.mkdir(parents=True, exist_ok=True)
            for mod_file in sorted(src_lib.glob("*.luau")):
                if not mod_file.is_file() or mod_file.is_symlink():
                    continue
                # Preserve user's persisted Web Studio Show/Hide Phone App prefs if already present
                if mod_file.name == "discord_rpc_web_prefs.luau" and (lib_dst / mod_file.name).exists():
                    continue
                _atomic_write_bytes_safe(lib_dst / mod_file.name, mod_file.read_bytes())
        except OSError:
            pass

    src_sfx = src_scripts / "discord_rpc_sfx"
    if src_sfx.is_dir():
        sfx_dst = scripts_dir / "discord_rpc_sfx"
        try:
            sfx_dst.mkdir(parents=True, exist_ok=True)
            for wav in src_sfx.glob("*.wav"):
                if wav.is_file() and not wav.is_symlink():
                    _atomic_write_bytes_safe(sfx_dst / wav.name, wav.read_bytes())
        except OSError:
            pass

    if config_path is not None and isinstance(cfg, dict):
        try:
            _sync_custom_wallpaper_to_vise(config_path, cfg, scripts_dir / ".data" / "discord_rpc.json")
        except Exception:
            pass
    return True, ""


def _install_mod_to_runner_scripts_dir(
    config_path: Path,
    cfg: dict[str, Any],
    raw_path: str,
) -> tuple[bool, str, Optional[Path]]:
    """Copy mod Luau scripts & assets into a runner's scripts/ folder and switch active vise_json."""
    scripts_dir, err = _resolve_runner_scripts_target(raw_path)
    if scripts_dir is None:
        return False, err, None

    src_scripts = _find_bundled_scripts_src(config_path)
    if src_scripts is None:
        return False, "Bundled scripts/ folder not found next to gta6_rpc.py — re-run install.cmd / install.sh once to restore it.", None

    ok_cp, err_cp = _copy_mod_bundle_to_scripts_dir(src_scripts, scripts_dir)
    if not ok_cp:
        return False, err_cp, None

    new_vise_json = scripts_dir / ".data" / "discord_rpc.json"
    cfg.setdefault("paths", {})["vise_json"] = str(new_vise_json)
    save_config(config_path, cfg)
    _sync_custom_wallpaper_to_vise(config_path, cfg, new_vise_json)

    lbl = _runner_label_for_scripts_dir(scripts_dir)
    if _looks_like_vise_root(scripts_dir.parent):
        return True, f"Installed mod into {lbl} and set it as your active runner!", new_vise_json
    return True, f"Copied mod files to {lbl} (make sure VISE v1.2.0+ is extracted into {scripts_dir.parent}).", new_vise_json


def _sync_mod_to_all_runners(
    config_path: Path,
    cfg: dict[str, Any],
    active_vise_path: Optional[Path] = None,
    *,
    src_scripts: Optional[Path] = None,
) -> tuple[bool, str, int, list[dict[str, Any]]]:
    """Copy/update the mod scripts & assets across every detected VISE runner folder without changing user settings."""
    bundle_src = src_scripts if (src_scripts is not None and (src_scripts / "discord_rpc.luau").is_file()) else _find_bundled_scripts_src(config_path)
    if bundle_src is None:
        return False, "Bundled scripts/ folder not found next to gta6_rpc.py.", 0, []

    discovered = _discover_runner_scripts_dirs(config_path, cfg, active_vise_path=active_vise_path)
    targets = [r for r in discovered if r.get("has_vise") or r.get("mod_installed") or r.get("active")]
    if not targets:
        return False, "No VISE runner folders were detected yet — paste a runner folder path below first.", 0, discovered

    updated = 0
    failed: list[str] = []
    for item in targets:
        sdir = Path(str(item["path"]))
        ok_cp, _ = _copy_mod_bundle_to_scripts_dir(bundle_src, sdir, config_path=config_path, cfg=cfg)
        if ok_cp:
            updated += 1
        else:
            failed.append(str(item.get("label") or sdir.name))

    refreshed = _discover_runner_scripts_dirs(config_path, cfg, active_vise_path=active_vise_path)
    if updated == 0:
        return False, "Could not write mod files to any detected runner folder (check folder permissions).", 0, refreshed
    if failed:
        return True, f"Synced mod to {updated} runner(s) (skipped {', '.join(failed[:3])}).", updated, refreshed
    noun = "runner" if updated == 1 else "runners"
    return True, f"Synced mod & 3D Phone App to all {updated} detected {noun}!", updated, refreshed


_STANDALONE_STATIC_DATA: Optional[tuple[Any, Any, Any, Any]] = None
_STANDALONE_STATIC_LOCK = threading.Lock()


def _get_standalone_static_data() -> tuple[Any, Any, Any, Any]:
    global _STANDALONE_STATIC_DATA
    if _STANDALONE_STATIC_DATA is not None:
        return _STANDALONE_STATIC_DATA
    with _STANDALONE_STATIC_LOCK:
        if _STANDALONE_STATIC_DATA is None:
            _STANDALONE_STATIC_DATA = (
                load_places(SCRIPT_DIR / "places.json"),
                load_radio_tracks(SCRIPT_DIR / "radio_tracks.json"),
                load_vehicles(SCRIPT_DIR / "vehicles.json"),
                load_map_regions(SCRIPT_DIR / "map_regions.json"),
            )
        return _STANDALONE_STATIC_DATA


def _probe_discord_ipc_once(cfg: dict[str, Any], display_cfg: Optional[dict[str, Any]] = None) -> tuple[bool, str, Optional[dict[str, str]]]:
    disp = display_cfg if isinstance(display_cfg, dict) else (cfg.get("display") or {})
    app_id = OFFICIAL_GTA6_APP_ID if disp.get("use_official_app_id") else str(cfg.get("application_id", "")).strip()
    if not app_id:
        return False, "", None
    try:
        probe_ipc = DiscordIPC(app_id, cfg.get("paths", {}).get("ipc_socket", "auto"))
        if probe_ipc.connect():
            ipc_path = str(probe_ipc.connected_path or "")
            ipc_user = probe_ipc.user
            probe_ipc.close()
            return True, ipc_path, ipc_user
    except Exception:
        pass
    return False, "", None


def _safe_stderr_log(msg: str) -> None:
    try:
        if sys.stderr is not None:
            print(msg, file=sys.stderr)
    except Exception:
        pass


def _lan_relay_status_from_cfg(cfg: dict[str, Any]) -> dict[str, Any]:
    lr = deep_merge(DEFAULT_CONFIG["lan_relay"], cfg.get("lan_relay") if isinstance(cfg.get("lan_relay"), dict) else {})
    return {
        "mode": str(lr.get("mode") or "local"),
        "active": False,
        "port": int(lr.get("port", LAN_RELAY_DEFAULT_PORT) or LAN_RELAY_DEFAULT_PORT),
        "target_port": int(lr.get("target_port", LAN_RELAY_DEFAULT_PORT) or LAN_RELAY_DEFAULT_PORT),
        "has_pin": bool(normalize_pairing_pin(lr.get("pin"))),
        "has_target": bool(str(lr.get("target_ip") or "").strip()),
        "connected": False,
        "last_error": "",
    }


def collect_dashboard_status(
    config_path: Path,
    cfg: dict[str, Any],
    live_ctx: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Build a structured live health + telemetry snapshot for the browser Web Dashboard."""
    cached_upd = read_cached_update()
    cached_hf = read_cached_hotfix() if cfg.get("auto_hotfixes", True) else None
    runners_cfg = cfg.get("runners") or {}

    if isinstance(live_ctx, dict):
        det_runner = str(live_ctx.get("detected_runner") or "")
        r_meta = runners_cfg.get(det_runner) if isinstance(runners_cfg.get(det_runner), dict) else {}
        live_vp = live_ctx.get("vise_path")
        vp_obj = Path(live_vp) if isinstance(live_vp, (str, Path)) and str(live_vp) else None
        disc_ok = bool(live_ctx.get("discord_connected"))
        vise_inst = bool(live_ctx.get("vise_installed"))
        teq_c = bool(live_ctx.get("tequila_conflict"))
        cor_c = bool(live_ctx.get("coroq_conflict"))
        al_c = bool(live_ctx.get("americas_conflict"))
        if not al_c:
            _, al_rpc_live, _ = _read_americas_launcher_config()
            if al_rpc_live is True:
                al_c = True
        live_lr = live_ctx.get("lan_relay")
        lr_status = dict(live_lr) if isinstance(live_lr, dict) else _lan_relay_status_from_cfg(cfg)
        return {
            "app_version": APP_VERSION,
            "live_daemon": True,
            "discord_connected": disc_ok,
            "discord_path": str(live_ctx.get("discord_path") or ""),
            "discord_user": live_ctx.get("discord_user") if isinstance(live_ctx.get("discord_user"), dict) else None,
            "game_running": bool(live_ctx.get("game_running")),
            "detected_runner": det_runner,
            "runner_name": str(r_meta.get("name") or det_runner or ""),
            "vise_installed": vise_inst,
            "vise_version": str(live_ctx.get("vise_version") or ""),
            "vise_online": bool(live_ctx.get("vise_online")),
            "sprite_budget": str(live_ctx.get("sprite_budget") or ""),
            "real_car_logos": bool(live_ctx.get("real_car_logos")),
            "custom_radio": bool(live_ctx.get("custom_radio")),
            "detected_mods": list(live_ctx.get("detected_mods") or []),
            "lan_relay": lr_status,
            "tequila_conflict": teq_c,
            "coroq_conflict": cor_c,
            "americas_conflict": al_c,
            "rpc_mode": str(live_ctx.get("rpc_mode") or "Playing"),
            "rpc_title": str(live_ctx.get("rpc_title") or "Grand Theft Auto VI"),
            "rpc_line1": str(live_ctx.get("rpc_line1") or ""),
            "rpc_line2": str(live_ctx.get("rpc_line2") or ""),
            "protagonist": str(live_ctx.get("protagonist") or "Jason"),
            "together": bool(live_ctx.get("together")),
            "region": str(live_ctx.get("region") or ""),
            "place": str(live_ctx.get("place") or ""),
            "coords": live_ctx.get("coords") if isinstance(live_ctx.get("coords"), list) else None,
            "vehicle": str(live_ctx.get("vehicle") or ""),
            "vehicle_model": str(live_ctx.get("vehicle_model") or ""),
            "radio_station": str(live_ctx.get("radio_station") or ""),
            "radio_song": str(live_ctx.get("radio_song") or ""),
            "radio_song_hash": str(live_ctx.get("radio_song_hash") or ""),
            "activity": str(live_ctx.get("activity") or ""),
            "diag_summary": str(live_ctx.get("diag_summary") or ""),
            "elapsed_s": int(live_ctx.get("elapsed_s") or 0),
            "hotfix_rev": int(cached_hf.get("revision", 0)) if cached_hf else 0,
            "update_available": bool(cached_upd and cached_upd.get("update_available")),
            "update_latest": str((cached_upd or {}).get("latest") or APP_VERSION),
            "hints": _build_dashboard_hints(
                discord_connected=disc_ok,
                vise_installed=vise_inst,
                tequila_conflict=teq_c,
                coroq_conflict=cor_c,
                americas_conflict=al_c,
                vise_path=vp_obj,
                check_discord=bool(live_ctx.get("game_running")) or bool(live_ctx.get("discord_probed")),
            ),
        }

    # Standalone probe (when invoked via --dashboard CLI / Start Menu shortcut)
    _set_last_aux_processes(set())
    game_up, proc_start, runner_dirs, det_runner = find_running_game(
        cfg.get("process_names", DEFAULT_CONFIG["process_names"]),
        ps5_title_ids=(cfg.get("ps5") or {}).get("title_ids"),
    )
    aux_procs = get_last_aux_processes()
    hosting_sixm = any(p.startswith("sixm-server") for p in aux_procs)
    vise_path = detect_vise_json(cfg.get("paths", {}).get("vise_json", "auto"), runner_dirs)
    if not game_up and _check_vise_active_fallback(vise_path):
        game_up = True
    if not det_runner:
        det_runner = infer_runner_id(set(), runner_dirs, vise_path) or ""
    r_meta = runners_cfg.get(det_runner) if isinstance(runners_cfg.get(det_runner), dict) else {}
    vise_live, vise_overrides = read_vise_state(vise_path) if (vise_path and vise_path.is_file()) else (None, {})
    eff_disp, _ = _resolve_effective_display(cfg, vise_overrides, mutate_cfg=False)
    vise_ver = read_vise_bundle_version(vise_path) or (str(vise_live.get("vise_luau_version") or "") if isinstance(vise_live, dict) else "")
    _, _, coroq_on = _read_script_hook_host_settings(runner_dirs=runner_dirs)
    _, _, teq_on = _read_vodka_family_launcher_configs()
    _, al_on, _ = _read_americas_launcher_config()
    rcl_on = bool(detect_real_car_logos_mod(runner_dirs, vise_path))
    cr_dir = detect_custom_radio_dir(runner_dirs, vise_path)
    cr_on = bool(cr_dir)
    detected_mods = (
        detect_detected_mods(runner_dirs, vise_path, matched_procs=aux_procs, use_cache=False, display_cfg=eff_disp)
        if bool(eff_disp.get("detect_mods", True))
        else []
    )

    ipc_ok, ipc_path, ipc_user = _probe_discord_ipc_once(cfg, eff_disp)

    vl = vise_live if isinstance(vise_live, dict) else {}
    sp_str = ""
    if isinstance(vl.get("script_sprites_peak"), (int, float)) and vl["script_sprites_peak"] >= 0:
        cap_i = int(vl.get("script_sprites_cap") or 400)
        cur_i = int(vl.get("script_sprites") or 0)
        sp_str = f"{cur_i}/{cap_i} (peak {int(vl['script_sprites_peak'])})"

    rpc_mode = "Playing"
    rpc_title = "Grand Theft Auto VI"
    rpc_l1 = ""
    rpc_l2 = ""
    save_info_s: dict[str, Any] = {}
    if game_up:
        try:
            places_s, radio_s, vehicles_s, regions_s = _get_standalone_static_data()
            save_dirs_s = detect_larp_data_dirs(cfg.get("paths", {}).get("larp_data_dir", "auto"), vise_path, runner_dirs)
            save_info_s = read_latest_save_info(save_dirs_s)
            cr_comp = CustomRadioCompanion(enable_os_media=False)
            cr_comp.set_radio_dir(cr_dir)
            act_s = build_activity(
                eff_disp,
                cfg.get("assets") or DEFAULT_CONFIG["assets"],
                vise_live,
                save_info_s,
                None,
                int(proc_start or time.time()),
                places_s,
                cfg.get("buttons"),
                vise_installed=bool(vise_live) or is_vise_installed(vise_path),
                session_age_s=max(0.0, time.time() - float(proc_start)) if proc_start else 999.0,
                radio_tracks=radio_s,
                vehicles=vehicles_s,
                map_regions=regions_s,
                detected_runner=det_runner or None,
                runners_cfg=runners_cfg,
                custom_images=cfg.get("custom_images"),
                real_car_logos_installed=rcl_on,
                custom_radio=cr_comp,
                detected_mods=detected_mods,
                hosting_sixm_server=hosting_sixm,
            )
            if isinstance(act_s, dict):
                rpc_mode = "Listening" if act_s.get("type") == 2 else "Playing"
                rpc_title = str(act_s.get("name") or "Grand Theft Auto VI")
                rpc_l1 = str(act_s.get("details") or "")
                rpc_l2 = str(act_s.get("state") or "")
        except Exception:
            pass

    elapsed_s = max(0, int(time.time() - proc_start)) if proc_start else (
        int(vl.get("uptime_s") or 0) if (game_up and isinstance(vl.get("uptime_s"), (int, float)) and vl["uptime_s"] > 0) else 0
    )

    st_coords: Optional[list[float]] = None
    if all(isinstance(vl.get(ax), (int, float)) for ax in ("x", "y", "z")):
        fx_s, fy_s, fz_s = float(vl["x"]), float(vl["y"]), float(vl["z"])
        if abs(fx_s) > 0.1 or abs(fy_s) > 0.1 or abs(fz_s) > 0.1:
            st_coords = [round(fx_s, 1), round(fy_s, 1), round(fz_s, 1)]
    st_song_hash = ""
    try:
        sh_i = int(vl.get("radio_track_hash") or vl.get("radio_song_text_hash") or 0) & 0xFFFFFFFF
        if sh_i:
            st_song_hash = str(sh_i)
    except (TypeError, ValueError):
        pass
    st_diag = _build_safe_diagnostics_line(
        discord_connected=ipc_ok,
        game_running=bool(game_up),
        vise_online=bool(vl.get("online")),
        rpc_enabled=bool(eff_disp.get("enabled", True)),
        save_info=save_info_s,
        vise_live=vl,
        real_car_logos=rcl_on,
        custom_radio=cr_on,
        tequila_conflict=(teq_on is True),
        coroq_conflict=(coroq_on is True),
        americas_conflict=(al_on is True),
        hosting_sixm=bool(hosting_sixm and eff_disp.get("show_multiplayer", True)),
        relay_mode=str((cfg.get("lan_relay") or {}).get("mode") or "local"),
    )

    return {
        "app_version": APP_VERSION,
        "live_daemon": False,
        "discord_connected": ipc_ok,
        "discord_path": ipc_path,
        "discord_user": ipc_user,
        "game_running": bool(game_up),
        "detected_runner": det_runner,
        "runner_name": str(r_meta.get("name") or det_runner or ""),
        "vise_installed": bool(vise_live) or is_vise_installed(vise_path),
        "vise_version": vise_ver,
        "vise_online": bool(vl.get("online")),
        "sprite_budget": sp_str,
        "real_car_logos": rcl_on,
        "custom_radio": cr_on,
        "detected_mods": detected_mods,
        "lan_relay": _lan_relay_status_from_cfg(cfg),
        "tequila_conflict": teq_on is True,
        "coroq_conflict": coroq_on is True,
        "americas_conflict": al_on is True,
        "rpc_mode": rpc_mode,
        "rpc_title": rpc_title,
        "rpc_line1": rpc_l1,
        "rpc_line2": rpc_l2,
        "protagonist": str(vl.get("protagonist") or "Jason"),
        "together": bool(vl.get("together")),
        "region": str(vl.get("region") or ""),
        "place": str(vl.get("landmark") or vl.get("place") or ""),
        "coords": st_coords,
        "vehicle": str(vl.get("vehicle_game_name") or vl.get("vehicle_addon_name") or ""),
        "vehicle_model": str(vl.get("vehicle_model") or "")[:20],
        "radio_station": str(vl.get("radio_station") or ""),
        "radio_song": str(vl.get("radio_song_title") or ""),
        "radio_song_hash": st_song_hash,
        "activity": str(vl.get("activity") or "")[:64],
        "diag_summary": st_diag,
        "elapsed_s": elapsed_s,
        "hotfix_rev": int(cached_hf.get("revision", 0)) if cached_hf else 0,
        "update_available": bool(cached_upd and cached_upd.get("update_available")),
        "update_latest": str((cached_upd or {}).get("latest") or APP_VERSION),
        "hints": _build_dashboard_hints(
            discord_connected=ipc_ok,
            vise_installed=bool(vise_live) or is_vise_installed(vise_path),
            tequila_conflict=teq_on is True,
            coroq_conflict=coroq_on is True,
            americas_conflict=al_on is True,
            vise_path=vise_path,
        ),
    }


_SUBMITTED_REPORT_ID_RE = re.compile(r"^RPC-[23456789ABCDEFGHJKLMNPQRSTUVWXYZ]{4,8}$")
SUBMITTED_REPORTS_FILENAME = ".submitted_reports.json"


def _load_submitted_reports(config_path: Path) -> list[dict[str, Any]]:
    """Read local anonymous RPC-XXXXX tracking IDs submitted from this device (Phone App or Dashboard)."""
    p = config_path.parent / SUBMITTED_REPORTS_FILENAME
    try:
        if not p.is_file() or p.is_symlink():
            return []
        raw = json.loads(p.read_text(encoding="utf-8"))
        if not isinstance(raw, list):
            return []
        out: list[dict[str, Any]] = []
        seen: set[str] = set()
        for it in raw:
            if not isinstance(it, dict):
                continue
            rid = str(it.get("id") or "").strip().upper()
            if not _SUBMITTED_REPORT_ID_RE.match(rid) or rid in seen:
                continue
            seen.add(rid)
            out.append({
                "id": rid,
                "category": str(it.get("category") or "").strip()[:32],
                "created_at": int(it.get("created_at") or 0),
            })
            if len(out) >= 20:
                break
        return out
    except Exception:
        return []


def _record_submitted_report(config_path: Path, report_id: str, category: str = "") -> bool:
    """Persist an anonymous RPC-XXXXX report tracking ID locally so the Web Dashboard shows live fix status."""
    rid = str(report_id or "").strip().upper()
    if not _SUBMITTED_REPORT_ID_RE.match(rid):
        return False
    p = config_path.parent / SUBMITTED_REPORTS_FILENAME
    try:
        if p.is_symlink():
            return False
        cur = [it for it in _load_submitted_reports(config_path) if it["id"] != rid]
        cur.insert(0, {"id": rid, "category": str(category or "").strip()[:32], "created_at": int(time.time() * 1000)})
        raw = json.dumps(cur[:20], separators=(",", ":")).encode("utf-8")
        return _atomic_write_bytes_safe(p, raw)
    except Exception:
        return False


def _send_dashboard_feedback(
    cfg: dict[str, Any],
    payload: dict[str, Any],
    *,
    config_path: Optional[Path] = None,
    out_meta: Optional[dict[str, str]] = None,
) -> tuple[bool, str]:
    """Post a structured feedback report from the local Web Dashboard to the Cloudflare Worker."""
    cat = str(payload.get("category") or "").strip().lower()
    if cat not in _DASHBOARD_FEEDBACK_CATEGORIES:
        return False, "Invalid report category."
    url = str(cfg.get("feedback_url") or "").strip()
    if not url.startswith("https://"):
        return False, "Feedback relay URL is not configured."
    clean_payload = {
        "source": "dashboard",
        "category": cat,
        "mod_version": APP_VERSION,
        "vise_version": str(payload.get("vise_version") or "")[:32],
        "runner": str(payload.get("runner") or "")[:32],
        "region": str(payload.get("region") or "")[:64],
        "place": str(payload.get("place") or "")[:64],
        "vehicle_model": str(payload.get("vehicle_model") or "")[:20],
        "vehicle_name": str(payload.get("vehicle_name") or "")[:64],
        "radio_station": str(payload.get("radio_station") or "")[:64],
        "radio_song_hash": str(payload.get("radio_song_hash") or "")[:20],
        "radio_song": str(payload.get("radio_song") or "")[:96],
        "activity": str(payload.get("activity") or "")[:64],
        "note": str(payload.get("note") or "")[:280],
        "rpc_line1": str(payload.get("rpc_line1") or "")[:128],
        "rpc_line2": str(payload.get("rpc_line2") or "")[:128],
        "diag": str(payload.get("diag") or "")[:220],
    }
    if isinstance(payload.get("coords"), list) and len(payload["coords"]) == 3:
        clean_payload["coords"] = payload["coords"]
    raw_shot = payload.get("screenshot_b64")
    if isinstance(raw_shot, str):
        s_clean = raw_shot.strip()
        if 16 <= len(s_clean) <= 480_000:
            clean_payload["screenshot_b64"] = s_clean
    req = urllib.request.Request(
        url,
        data=json.dumps(clean_payload).encode("utf-8"),
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": f"GTA-VI-Rich-Presence/{APP_VERSION}",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=10.0) as resp:
            if 200 <= resp.status < 300:
                rid = ""
                try:
                    rdata = json.loads(resp.read(4096).decode("utf-8", errors="replace"))
                    if isinstance(rdata, dict) and isinstance(rdata.get("id"), str):
                        cand = rdata["id"].strip().upper()
                        if _SUBMITTED_REPORT_ID_RE.match(cand):
                            rid = cand
                except Exception:
                    rid = ""
                if rid:
                    if out_meta is not None:
                        out_meta["id"] = rid
                    if config_path is not None:
                        _record_submitted_report(config_path, rid, cat)
                    return True, f"Report sent (ID: {rid}) — check back below for live fix status!"
                return True, "Report sent — thank you!"
            return False, f"Feedback server returned HTTP {resp.status}."
    except urllib.error.HTTPError as exc:
        if exc.code == 429:
            return False, "Rate limit reached — please wait a bit before sending another report."
        return False, f"Feedback server returned HTTP {exc.code}."
    except Exception:
        return False, "Could not reach feedback server (check internet connection)."


def _build_dashboard_url(
    port: int,
    token: str,
    tab: Optional[str] = None,
    anchor: Optional[str] = None,
) -> str:
    """Build a local Web Dashboard URL without '&' query separators.

    Using #settings / #images / #status / #phone-wallpaper fragments instead of
    &tab=... prevents Windows shell/browser protocol handlers from splitting or
    dropping query arguments when opening the browser from a background process.
    """
    base = f"http://127.0.0.1:{int(port)}/?token={token}"
    frag = str(anchor or "").strip().lstrip("#")
    if not frag and tab in ("images", "settings", "status"):
        frag = str(tab)
    if frag:
        return f"{base}#{frag}"
    return base


def _dashboard_session_path(config_path: Path) -> Path:
    return config_path.parent / DASHBOARD_SESSION_FILENAME


def _write_dashboard_session(session_file: Path, port: int, token: str) -> None:
    try:
        if session_file.is_symlink():
            return
        session_file.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(
            {
                "pid": os.getpid(),
                "port": int(port),
                "token": str(token),
                "started_at": int(time.time()),
            },
            separators=(",", ":"),
        ).encode("utf-8")
        tmp = session_file.with_name(session_file.name + ".tmp")
        if tmp.is_symlink():
            return
        if os.name == "posix":
            fd = os.open(str(tmp), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            try:
                os.write(fd, payload)
            finally:
                os.close(fd)
        else:
            tmp.write_bytes(payload)
        tmp.replace(session_file)
    except OSError:
        pass


def _clear_dashboard_session(session_file: Optional[Path], expected_token: str = "") -> None:
    if session_file is None:
        return
    try:
        if not session_file.is_file() or session_file.is_symlink():
            return
        if expected_token:
            try:
                cur = json.loads(session_file.read_text(encoding="utf-8"))
                if isinstance(cur, dict) and str(cur.get("token") or "") != expected_token:
                    return
            except Exception:
                pass
        session_file.unlink(missing_ok=True)
    except OSError:
        pass


def _probe_live_dashboard_session(
    config_path: Path,
    timeout: float = 1.2,
) -> Optional[tuple[int, str]]:
    """Return (port, token) if the live background RPC daemon's dashboard server is reachable."""
    session_file = _dashboard_session_path(config_path)
    try:
        if not session_file.is_file() or session_file.is_symlink():
            return None
        data = json.loads(session_file.read_text(encoding="utf-8"))
    except Exception:
        return None
    if not isinstance(data, dict):
        return None
    raw_port = data.get("port")
    token = str(data.get("token") or "").strip()
    if not isinstance(raw_port, int) or not (1024 <= raw_port <= 65535) or len(token) < 12:
        return None
    conn: Optional[http.client.HTTPConnection] = None
    try:
        # Use direct HTTPConnection so OS/env HTTP_PROXY settings never hijack loopback checks.
        conn = http.client.HTTPConnection("127.0.0.1", raw_port, timeout=timeout)
        conn.request(
            "GET",
            "/api/state",
            headers={
                "Host": f"127.0.0.1:{raw_port}",
                "X-Studio-Token": token,
            },
        )
        resp = conn.getresponse()
        body_bytes = resp.read(65536)
        if resp.status != 200:
            return None
        parsed = json.loads(body_bytes.decode("utf-8", errors="replace"))
        if isinstance(parsed, dict) and parsed.get("ok") is True:
            return raw_port, token
    except Exception:
        return None
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass
    return None


def _emit_feedback_ack(
    config_path: Path,
    cfg: dict[str, Any],
    nonce: str,
    tag: str,
    vise_path: Optional[Path] = None,
    cleanup_delay_sec: float = 15.0,
) -> list[Path]:
    """Write a tiny 1x1 PNG ack file so discord_rpc.luau confirms report delivery natively in-game."""
    cleaned = str(nonce or "").strip()
    if not (cleaned.isdigit() and 4 <= len(cleaned) <= 12):
        return []
    if tag not in ("ok", "rl", "err"):
        return []
    target_dirs = _collect_wallpaper_target_dirs(config_path, cfg, vise_path=vise_path)
    fname = f"discord_rpc_fb_ack_{cleaned}_{tag}.png"
    written: list[Path] = []
    for tdir in target_dirs:
        dst = tdir / fname
        if _atomic_write_bytes_safe(dst, _TINY_ACK_PNG_BYTES):
            written.append(dst)
    if written and cleanup_delay_sec >= 0.0:
        def _cleanup() -> None:
            if cleanup_delay_sec > 0.0:
                time.sleep(cleanup_delay_sec)
            for p in written:
                try:
                    if p.is_file() and not p.is_symlink():
                        p.unlink()
                except OSError:
                    pass
        threading.Thread(target=_cleanup, name="gta6-rpc-fb-ack-clean", daemon=True).start()
    return written


def _emit_update_check_ack(
    config_path: Path,
    cfg: dict[str, Any],
    nonce: str,
    tag: str,
    vise_path: Optional[Path] = None,
    cleanup_delay_sec: float = 15.0,
) -> list[Path]:
    """Write a tiny 1x1 PNG ack file so discord_rpc.luau shows the update check result in-game."""
    cleaned = str(nonce or "").strip()
    if not (cleaned.isdigit() and 4 <= len(cleaned) <= 12):
        return []
    if tag not in ("new", "ok", "ok_hf", "err"):
        return []
    target_dirs = _collect_wallpaper_target_dirs(config_path, cfg, vise_path=vise_path)
    fname = f"discord_rpc_upd_ack_{cleaned}_{tag}.png"
    written: list[Path] = []
    for tdir in target_dirs:
        dst = tdir / fname
        if _atomic_write_bytes_safe(dst, _TINY_ACK_PNG_BYTES):
            written.append(dst)
    if written and cleanup_delay_sec >= 0.0:
        def _cleanup() -> None:
            if cleanup_delay_sec > 0.0:
                time.sleep(cleanup_delay_sec)
            for p in written:
                try:
                    if p.is_file() and not p.is_symlink():
                        p.unlink()
                except OSError:
                    pass
        threading.Thread(target=_cleanup, name="gta6-rpc-upd-ack-clean", daemon=True).start()
    return written


class CustomImageStudioServer:
    """Loopback 127.0.0.1 HTTP server serving the browser Custom Image Studio & Web Dashboard."""

    IDLE_TIMEOUT_SEC = 3600.0

    def __init__(
        self,
        config_path: Path,
        cfg_getter: Any,
        preview_getter: Optional[Any] = None,
        on_applied: Optional[Any] = None,
        status_getter: Optional[Any] = None,
        on_display_changed: Optional[Any] = None,
        action_handler: Optional[Any] = None,
        vise_path_getter: Optional[Any] = None,
        preferred_port: int = 0,
        session_file: Optional[Path] = None,
        idle_timeout_sec: Optional[float] = None,
    ) -> None:
        self.config_path = config_path
        self.cfg_getter = cfg_getter
        self.preview_getter = preview_getter
        self.on_applied = on_applied
        self.status_getter = status_getter
        self.on_display_changed = on_display_changed
        self.action_handler = action_handler
        self.vise_path_getter = vise_path_getter
        self._preferred_port = int(preferred_port or 0)
        self._session_file = session_file
        self._idle_timeout_sec = self.IDLE_TIMEOUT_SEC if idle_timeout_sec is None else float(idle_timeout_sec)
        handoff_tok = _consume_restart_token_handoff(config_path) if self._preferred_port > 0 else None
        self.token = handoff_tok or secrets.token_urlsafe(24)
        self._lock = threading.Lock()
        self._server: Optional[http.server.ThreadingHTTPServer] = None
        self._thread: Optional[threading.Thread] = None
        self._last_activity = 0.0
        self.port: int = 0
        self._wp_ack_nonce: str = ""
        self._wp_ack_step: int = 0

    def set_wallpaper_ack_nonce(self, nonce: str) -> None:
        cleaned = str(nonce or "").strip()
        if cleaned.isdigit() and 4 <= len(cleaned) <= 12:
            with self._lock:
                self._wp_ack_nonce = cleaned
                self._wp_ack_step = 0

    def _emit_wallpaper_ack(
        self,
        target_dirs: list[Path],
        accent_idx: Optional[int] = None,
        slot: Optional[str] = None,
    ) -> None:
        with self._lock:
            nonce = self._wp_ack_nonce
            if not nonce:
                return
            self._wp_ack_step += 1
            step = self._wp_ack_step
        base = f"discord_rpc_wp_ack_{nonce}_{step}"
        fnames: list[str] = []
        # Write metadata tag file BEFORE the trigger file so Luau always sees both atomically
        if slot and slot in CUSTOM_IMAGE_SLOTS:
            fnames.append(f"{base}_s{slot}.png")
        elif isinstance(accent_idx, int) and 1 <= accent_idx <= 13:
            fnames.append(f"{base}_a{accent_idx}.png")
        fnames.append(f"{base}.png")
        written: list[Path] = []
        for tdir in target_dirs:
            for fn in fnames:
                dst = tdir / fn
                if _atomic_write_bytes_safe(dst, _TINY_ACK_PNG_BYTES):
                    written.append(dst)
        if written:
            def _cleanup() -> None:
                time.sleep(8.0)
                for p in written:
                    try:
                        if p.is_file() and not p.is_symlink():
                            p.unlink()
                    except OSError:
                        pass
            threading.Thread(target=_cleanup, name="gta6-rpc-wp-ack-clean", daemon=True).start()

    def _find_studio_html(self) -> bytes:
        for cand in (
            SCRIPT_DIR / "custom_studio.html",
            SCRIPT_DIR / "docs" / "custom.html",
            self.config_path.parent / "custom_studio.html",
        ):
            if cand.is_file():
                try:
                    return cand.read_bytes()
                except OSError:
                    pass
        return (
            b"<!doctype html><html><body style='font-family:sans-serif;background:#0c0916;color:#fff;padding:32px'>"
            b"<h2>GTA VI RPC Web Dashboard &amp; Custom Image Studio</h2>"
            b"<p>custom_studio.html not found next to gta6_rpc.py. Re-run install.cmd / install.sh to restore it.</p>"
            b"</body></html>"
        )

    def _find_preview_atlas(self) -> Optional[bytes]:
        for cand in (
            SCRIPT_DIR / "scripts" / "discord_rpc_preview.png",
            SCRIPT_DIR / "assets" / "discord_rpc_preview.png",
            SCRIPT_DIR / "discord_rpc_preview.png",
            self.config_path.parent / "scripts" / "discord_rpc_preview.png",
        ):
            if cand.is_file():
                try:
                    return cand.read_bytes()
                except OSError:
                    pass
        return None

    def _find_rain_wallpaper(self) -> Optional[bytes]:
        for cand in (
            SCRIPT_DIR / "scripts" / "discord_rpc_bg_rain.png",
            SCRIPT_DIR / "assets" / "discord_rpc_bg_rain.png",
            SCRIPT_DIR / "discord_rpc_bg_rain.png",
            self.config_path.parent / "scripts" / "discord_rpc_bg_rain.png",
        ):
            if cand.is_file():
                try:
                    return cand.read_bytes()
                except OSError:
                    pass
        return None

    def _build_url(self, tab: Optional[str] = None, anchor: Optional[str] = None) -> str:
        return _build_dashboard_url(self.port, self.token, tab=tab, anchor=anchor)

    def ensure_started(self, tab: Optional[str] = None, anchor: Optional[str] = None) -> str:
        with self._lock:
            self._last_activity = time.monotonic()
            if self._server is not None:
                return self._build_url(tab, anchor)

            parent = self

            class _Handler(http.server.BaseHTTPRequestHandler):
                def log_message(self, fmt: str, *args: Any) -> None:
                    return

                def _send_security_headers(self) -> None:
                    self.send_header("X-Content-Type-Options", "nosniff")
                    self.send_header("X-Frame-Options", "DENY")
                    self.send_header("Referrer-Policy", "no-referrer")
                    self.send_header("Cross-Origin-Resource-Policy", "same-origin")

                def _check_host(self) -> bool:
                    host = str(self.headers.get("Host") or "").strip().lower()
                    allowed_hosts = {f"127.0.0.1:{parent.port}", f"localhost:{parent.port}", f"[::1]:{parent.port}"}
                    if host not in allowed_hosts:
                        self._send_json(403, {"ok": False, "error": "Invalid Host header."})
                        return False
                    return True

                def _check_origin(self) -> bool:
                    origin = str(self.headers.get("Origin") or "").strip().lower()
                    if origin:
                        allowed_origins = {
                            f"http://127.0.0.1:{parent.port}",
                            f"http://localhost:{parent.port}",
                            f"http://[::1]:{parent.port}",
                        }
                        if origin not in allowed_origins:
                            self._send_json(403, {"ok": False, "error": "Cross-origin requests are not allowed."})
                            return False
                    return True

                def _safe_get_status(self, *, force: bool = False) -> dict[str, Any]:
                    if parent.status_getter is None:
                        return {}
                    try:
                        if force:
                            try:
                                res = parent.status_getter(force=True)
                            except TypeError:
                                res = parent.status_getter()
                        else:
                            res = parent.status_getter()
                        return res if isinstance(res, dict) else {}
                    except Exception as exc:
                        _safe_stderr_log(f"[dashboard] status_getter failed: {type(exc).__name__}: {exc}")
                        return {}

                def _build_advanced_state(self, cur_cfg: dict[str, Any], disp_out: dict[str, Any]) -> dict[str, Any]:
                    ps5_c = deep_merge(DEFAULT_CONFIG["ps5"], cur_cfg.get("ps5") if isinstance(cur_cfg.get("ps5"), dict) else {})
                    lr_c = deep_merge(DEFAULT_CONFIG["lan_relay"], cur_cfg.get("lan_relay") if isinstance(cur_cfg.get("lan_relay"), dict) else {})
                    try:
                        poll_v = float(cur_cfg.get("poll_interval_sec", 2.5) or 2.5)
                    except (TypeError, ValueError):
                        poll_v = 2.5
                    return {
                        "poll_interval_sec": poll_v,
                        "application_id": str(cur_cfg.get("application_id") or DEFAULT_CONFIG["application_id"]).strip(),
                        "default_application_id": str(DEFAULT_CONFIG["application_id"]),
                        "ps5": {
                            "enabled": bool(ps5_c.get("enabled", False)),
                            "ip": str(ps5_c.get("ip") or ""),
                            "etahen_port": int(ps5_c.get("etahen_port", 8000) or 8000),
                            "ftp_enabled": bool(ps5_c.get("ftp_enabled", True)),
                            "ftp_port": int(ps5_c.get("ftp_port", 1337) or 1337),
                            "ftp_path": str(ps5_c.get("ftp_path") or "auto"),
                        },
                        "lan_relay": {
                            "mode": str(lr_c.get("mode") or "local"),
                            "port": int(lr_c.get("port", LAN_RELAY_DEFAULT_PORT) or LAN_RELAY_DEFAULT_PORT),
                            "discovery_port": int(
                                lr_c.get("discovery_port", LAN_RELAY_DISCOVERY_PORT)
                                if lr_c.get("discovery_port") is not None
                                else LAN_RELAY_DISCOVERY_PORT
                            ),
                            "pin": str(lr_c.get("pin") or ""),
                            "target_ip": str(lr_c.get("target_ip") or ""),
                            "target_port": int(lr_c.get("target_port", LAN_RELAY_DEFAULT_PORT) or LAN_RELAY_DEFAULT_PORT),
                            "auto_discover": bool(lr_c.get("auto_discover", True)),
                        },
                        "show_multiplayer": bool(disp_out.get("show_multiplayer", True)),
                        "detect_mods": bool(disp_out.get("detect_mods", True)),
                    }

                def _get_vise_overrides(self, cur_cfg: dict[str, Any]) -> tuple[Optional[Path], dict[str, Any]]:
                    active_vp = parent.vise_path_getter() if parent.vise_path_getter is not None else None
                    if active_vp is None:
                        active_vp = detect_vise_json(cur_cfg.get("paths", {}).get("vise_json", "auto"))
                    if active_vp is not None and active_vp.is_file():
                        _, v_ov = read_vise_state(active_vp)
                        return active_vp, v_ov if isinstance(v_ov, dict) else {}
                    return active_vp, {}

                def _send_json(self, code: int, obj: dict[str, Any]) -> None:
                    raw = json.dumps(obj).encode("utf-8")
                    self.send_response(code)
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.send_header("Cache-Control", "no-store")
                    self._send_security_headers()
                    self.send_header("Content-Length", str(len(raw)))
                    self.end_headers()
                    self.wfile.write(raw)

                def _check_token(self) -> bool:
                    got = str(self.headers.get("X-Studio-Token") or "")
                    if not got or not secrets.compare_digest(got, parent.token):
                        self._send_json(403, {"ok": False, "error": "Invalid session token."})
                        return False
                    parent._last_activity = time.monotonic()
                    return True

                def do_GET(self) -> None:
                    if not self._check_host():
                        return
                    parsed = urllib.parse.urlsplit(self.path)
                    parent._last_activity = time.monotonic()
                    if parsed.path in ("/", "/index.html", "/custom.html"):
                        html = parent._find_studio_html()
                        self.send_response(200)
                        self.send_header("Content-Type", "text/html; charset=utf-8")
                        self.send_header("Cache-Control", "no-store")
                        self._send_security_headers()
                        self.send_header("Content-Length", str(len(html)))
                        self.end_headers()
                        self.wfile.write(html)
                        return
                    if parsed.path == "/preview-atlas.png":
                        atlas = parent._find_preview_atlas()
                        if atlas is None:
                            self.send_error(404)
                            return
                        self.send_response(200)
                        self.send_header("Content-Type", "image/png")
                        self.send_header("Cache-Control", "max-age=300")
                        self._send_security_headers()
                        self.send_header("Content-Length", str(len(atlas)))
                        self.end_headers()
                        self.wfile.write(atlas)
                        return
                    if parsed.path == "/custom-wallpaper.png":
                        canon_wp, _ = _canonical_wallpaper_paths(parent.config_path)
                        if not canon_wp.is_file() or canon_wp.is_symlink():
                            self.send_error(404)
                            return
                        try:
                            raw_wp = canon_wp.read_bytes()
                        except OSError:
                            self.send_error(404)
                            return
                        self.send_response(200)
                        self.send_header("Content-Type", "image/png")
                        self.send_header("Cache-Control", "no-store")
                        self._send_security_headers()
                        self.send_header("Content-Length", str(len(raw_wp)))
                        self.end_headers()
                        self.wfile.write(raw_wp)
                        return
                    if parsed.path == "/rain-wallpaper.png":
                        rain_wp = parent._find_rain_wallpaper()
                        if rain_wp is None:
                            self.send_error(404)
                            return
                        self.send_response(200)
                        self.send_header("Content-Type", "image/png")
                        self.send_header("Cache-Control", "max-age=300")
                        self._send_security_headers()
                        self.send_header("Content-Length", str(len(rain_wp)))
                        self.end_headers()
                        self.wfile.write(rain_wp)
                        return
                    if parsed.path == "/api/gallery":
                        if not self._check_token():
                            return
                        cur_cfg = parent.cfg_getter()
                        active_vp = parent.vise_path_getter() if parent.vise_path_getter is not None else None
                        photos = _scan_ingame_phone_gallery(cur_cfg, active_vise_path=active_vp)
                        self._send_json(200, {"ok": True, "photos": photos})
                        return
                    if parsed.path == "/api/gallery-img":
                        if not self._check_token():
                            return
                        qs_g = urllib.parse.parse_qs(parsed.query)
                        uid = str((qs_g.get("uid") or [""])[0]).strip()
                        kind = str((qs_g.get("kind") or ["square"])[0]).strip().lower()
                        if kind not in ("square", "wide"):
                            kind = "square"
                        cur_cfg = parent.cfg_getter()
                        active_vp = parent.vise_path_getter() if parent.vise_path_getter is not None else None
                        jpg_bytes = _find_gallery_photo_bytes(cur_cfg, uid, kind=kind, active_vise_path=active_vp)
                        if jpg_bytes is None:
                            self.send_error(404)
                            return
                        self.send_response(200)
                        self.send_header("Content-Type", "image/jpeg")
                        self.send_header("Cache-Control", "private, max-age=300")
                        self._send_security_headers()
                        self.send_header("Content-Length", str(len(jpg_bytes)))
                        self.end_headers()
                        self.wfile.write(jpg_bytes)
                        return
                    if parsed.path == "/api/state":
                        if not self._check_token():
                            return
                        qs_st = urllib.parse.parse_qs(parsed.query)
                        force_ref = str((qs_st.get("refresh") or [""])[0]).strip().lower() in ("1", "true", "yes")
                        with parent._lock:
                            cur_cfg = parent.cfg_getter()
                            c_imgs = dict(cur_cfg.get("custom_images") or {})
                            active_vp, v_ov = self._get_vise_overrides(cur_cfg)
                            disp_out, _ = _resolve_effective_display(cur_cfg, v_ov, mutate_cfg=False)
                            act_preset = str(cur_cfg.get("active_preset", "default"))
                            cur_btns = _normalize_config_buttons(cur_cfg)
                            wp_ver = int(cur_cfg.get("custom_wallpaper_version", 0) or 0)
                            adv_out = self._build_advanced_state(cur_cfg, disp_out)
                            cfg_snap_for_status = json.loads(json.dumps(cur_cfg))
                        canon_wp, _ = _canonical_wallpaper_paths(parent.config_path)
                        st_obj = self._safe_get_status(force=force_ref)
                        if not st_obj and parent.status_getter is None:
                            try:
                                st_obj = collect_dashboard_status(parent.config_path, cfg_snap_for_status)
                            except Exception:
                                st_obj = {}
                        if isinstance(st_obj, dict):
                            st_obj.setdefault("detected_mods", [])
                            st_obj.setdefault("lan_relay", _lan_relay_status_from_cfg(cfg_snap_for_status))
                        l1, l2 = ("", "")
                        if parent.preview_getter is not None:
                            try:
                                pl1, pl2 = parent.preview_getter()
                                if pl1:
                                    l1 = pl1
                                if pl2:
                                    l2 = pl2
                            except Exception:
                                pass
                        if not l1 and st_obj.get("rpc_line1"):
                            l1 = str(st_obj.get("rpc_line1") or "")
                        if not l2 and st_obj.get("rpc_line2"):
                            l2 = str(st_obj.get("rpc_line2") or "")
                        self._send_json(200, {
                            "ok": True,
                            "app_version": APP_VERSION,
                            "website_url": WEBSITE_URL,
                            "active_preset": act_preset,
                            "display": disp_out,
                            "buttons": cur_btns,
                            "custom_images": {s: str(c_imgs.get(s) or "") for s in CUSTOM_IMAGE_SLOTS},
                            "has_custom_wallpaper": bool(canon_wp.is_file() and not canon_wp.is_symlink()),
                            "wallpaper_version": wp_ver,
                            "rpc_line1": l1,
                            "rpc_line2": l2,
                            "status": st_obj,
                            "advanced": adv_out,
                            "submitted_reports": _load_submitted_reports(parent.config_path),
                        })
                        return
                    self.send_error(404)

                def do_POST(self) -> None:
                    if not self._check_host() or not self._check_origin():
                        return
                    parsed = urllib.parse.urlsplit(self.path)
                    if not self._check_token():
                        return
                    try:
                        clen = int(self.headers.get("Content-Length") or "0")
                    except ValueError:
                        self._send_json(400, {"ok": False, "error": "Invalid Content-Length."})
                        return
                    if parsed.path == "/api/save":
                        if clen <= 0 or clen > 4096:
                            self._send_json(400, {"ok": False, "error": "Invalid payload size."})
                            return
                        try:
                            body = json.loads(self.rfile.read(clen).decode("utf-8"))
                        except Exception:
                            self._send_json(400, {"ok": False, "error": "Malformed JSON."})
                            return
                        slot = str(body.get("slot") or "").strip().lower()
                        url = str(body.get("url") or "").strip()
                        if slot not in CUSTOM_IMAGE_SLOTS:
                            self._send_json(400, {"ok": False, "error": "Invalid image slot."})
                            return
                        if url and not _is_valid_custom_image_url(url):
                            self._send_json(400, {"ok": False, "error": "URL must start with https:// and contain no spaces."})
                            return
                        with parent._lock:
                            cur_cfg = parent.cfg_getter()
                            active_vp, v_ov = self._get_vise_overrides(cur_cfg)
                            updated = _save_custom_image_slot(parent.config_path, cur_cfg, slot, url, vise_overrides=v_ov)
                            ack_dirs = _collect_wallpaper_target_dirs(parent.config_path, cur_cfg, vise_path=active_vp)
                            if not url:
                                _save_custom_slot_local_png(parent.config_path, cur_cfg, slot, None, vise_path=active_vp)
                        if not url:
                            parent._emit_wallpaper_ack(ack_dirs, slot=slot)
                        else:
                            # Best-effort mirror of pasted PNG URL for 3D Phone App live preview
                            def _mirror_pasted(u_fetch: str = url, sl: str = slot, adirs: list[Path] = ack_dirs) -> None:
                                try:
                                    req_p = urllib.request.Request(
                                        _normalize_discord_image_url(u_fetch),
                                        headers={"User-Agent": f"GTA-VI-Rich-Presence/{APP_VERSION}"},
                                    )
                                    with urllib.request.urlopen(req_p, timeout=6.0) as r_p:
                                        data_p = r_p.read(MAX_CUSTOM_IMAGE_BYTES + 1)
                                    if len(data_p) <= MAX_CUSTOM_IMAGE_BYTES and data_p.startswith(_PNG_MAGIC):
                                        with parent._lock:
                                            _save_custom_slot_local_png(parent.config_path, parent.cfg_getter(), sl, data_p, vise_path=active_vp)
                                        parent._emit_wallpaper_ack(adirs, slot=sl)
                                except Exception:
                                    pass
                            threading.Thread(target=_mirror_pasted, name="gta6-rpc-slot-mirror", daemon=True).start()
                        if parent.on_applied is not None:
                            parent.on_applied(slot, url)
                        self._send_json(200, {"ok": True, "url": url, "custom_images": updated})
                        return
                    if parsed.path == "/api/display":
                        if clen <= 0 or clen > 8192:
                            self._send_json(400, {"ok": False, "error": "Invalid payload size."})
                            return
                        try:
                            body = json.loads(self.rfile.read(clen).decode("utf-8"))
                        except Exception:
                            self._send_json(400, {"ok": False, "error": "Malformed JSON."})
                            return
                        if not isinstance(body, dict):
                            self._send_json(400, {"ok": False, "error": "Invalid JSON object."})
                            return
                        updates = body.get("updates") if isinstance(body.get("updates"), dict) else {}
                        preset_code = str(body.get("preset_code") or "").strip()
                        if preset_code:
                            decoded = parse_playground_preset_code(preset_code)
                            if not decoded:
                                self._send_json(400, {"ok": False, "error": "Could not parse preset link or code."})
                                return
                            updates = dict(decoded, **updates)
                        preset_mode = body.get("preset_mode")
                        reset_flag = bool(body.get("reset", False))
                        reset_btn2 = bool(body.get("reset_button_2", False))
                        sanitized_btn2: Optional[dict[str, str]] = None
                        if isinstance(body.get("button_2"), dict):
                            sanitized_btn2, btn2_err = _sanitize_custom_button_2(
                                body["button_2"].get("label"),
                                body["button_2"].get("url"),
                            )
                            if btn2_err:
                                self._send_json(400, {"ok": False, "error": btn2_err})
                                return
                        try:
                            with parent._lock:
                                cur_cfg = parent.cfg_getter()
                                active_vp, v_ov = self._get_vise_overrides(cur_cfg)
                                new_disp, applied = _apply_dashboard_display_updates(
                                    parent.config_path,
                                    cur_cfg,
                                    updates,
                                    preset_mode=str(preset_mode) if preset_mode is not None else None,
                                    reset=reset_flag,
                                    button_2=sanitized_btn2,
                                    reset_button_2=reset_btn2,
                                    vise_overrides=v_ov,
                                )
                                act_preset = str(cur_cfg.get("active_preset", "default"))
                                cur_btns = _normalize_config_buttons(cur_cfg)
                                if reset_flag or "show_phone_app" in applied or "phone_icon_match" in applied:
                                    _sync_web_prefs_to_vise(parent.config_path, cur_cfg, vise_path=active_vp)
                                    new_disp, _ = _resolve_effective_display(cur_cfg, v_ov, mutate_cfg=False)
                        except OSError as exc:
                            _safe_stderr_log(f"[dashboard] Failed to save config.json: {exc}")
                            self._send_json(500, {"ok": False, "error": "Could not save config.json (check file permissions)."})
                            return
                        if parent.on_display_changed is not None and applied:
                            parent.on_display_changed(applied)
                        self._send_json(200, {
                            "ok": True,
                            "display": new_disp,
                            "buttons": cur_btns,
                            "active_preset": act_preset,
                            "applied": applied,
                        })
                        return
                    if parsed.path == "/api/advanced":
                        if clen <= 0 or clen > 8192:
                            self._send_json(400, {"ok": False, "error": "Invalid payload size."})
                            return
                        try:
                            body = json.loads(self.rfile.read(clen).decode("utf-8"))
                        except Exception:
                            self._send_json(400, {"ok": False, "error": "Malformed JSON."})
                            return
                        if not isinstance(body, dict):
                            self._send_json(400, {"ok": False, "error": "Invalid JSON object."})
                            return

                        applied_disp: dict[str, Any] = {}
                        try:
                            with parent._lock:
                                cur_cfg = parent.cfg_getter()
                                _, v_ov = self._get_vise_overrides(cur_cfg)

                                if "poll_interval_sec" in body:
                                    raw_poll = body["poll_interval_sec"]
                                    if isinstance(raw_poll, bool):
                                        self._send_json(400, {"ok": False, "error": "Poll interval must be a number between 1.0 and 10.0 seconds."})
                                        return
                                    try:
                                        poll_val = float(raw_poll)
                                    except (TypeError, ValueError):
                                        self._send_json(400, {"ok": False, "error": "Poll interval must be a number between 1.0 and 10.0 seconds."})
                                        return
                                    if not (1.0 <= poll_val <= 10.0):
                                        self._send_json(400, {"ok": False, "error": "Poll interval must be between 1.0 and 10.0 seconds."})
                                        return

                                if "application_id" in body:
                                    raw_aid = body["application_id"]
                                    if isinstance(raw_aid, bool) or not isinstance(raw_aid, str):
                                        self._send_json(400, {"ok": False, "error": "Discord Application ID must be 17 to 22 digits."})
                                        return
                                    aid = raw_aid.strip()
                                    if not re.fullmatch(r"\d{17,22}", aid):
                                        self._send_json(400, {"ok": False, "error": "Discord Application ID must be 17 to 22 digits."})
                                        return

                                clean_ps5_patch: Optional[dict[str, Any]] = None
                                if "ps5" in body:
                                    ps5_in = body["ps5"]
                                    if not isinstance(ps5_in, dict):
                                        self._send_json(400, {"ok": False, "error": "Invalid ps5 settings object."})
                                        return
                                    cur_ps5 = deep_merge(DEFAULT_CONFIG["ps5"], cur_cfg.get("ps5") if isinstance(cur_cfg.get("ps5"), dict) else {})
                                    clean_ps5_patch = {}
                                    if "enabled" in ps5_in:
                                        if not isinstance(ps5_in["enabled"], bool):
                                            self._send_json(400, {"ok": False, "error": "ps5.enabled must be boolean."})
                                            return
                                        clean_ps5_patch["enabled"] = ps5_in["enabled"]
                                    if "ftp_enabled" in ps5_in:
                                        if not isinstance(ps5_in["ftp_enabled"], bool):
                                            self._send_json(400, {"ok": False, "error": "ps5.ftp_enabled must be boolean."})
                                            return
                                        clean_ps5_patch["ftp_enabled"] = ps5_in["ftp_enabled"]
                                    for pk in ("etahen_port", "ftp_port"):
                                        if pk in ps5_in:
                                            pv = ps5_in[pk]
                                            if isinstance(pv, bool) or not isinstance(pv, int) or not (1 <= pv <= 65535):
                                                self._send_json(400, {"ok": False, "error": f"ps5.{pk} must be between 1 and 65535."})
                                                return
                                            clean_ps5_patch[pk] = pv
                                    if "ftp_path" in ps5_in:
                                        fp = str(ps5_in["ftp_path"] or "auto").strip()
                                        if len(fp) > 256 or any(ch in fp for ch in ("\x00", "\r", "\n")):
                                            self._send_json(400, {"ok": False, "error": "Invalid ps5.ftp_path."})
                                            return
                                        clean_ps5_patch["ftp_path"] = fp or "auto"
                                    if "ip" in ps5_in:
                                        pip = str(ps5_in["ip"] or "").strip()
                                        if pip and not _is_valid_stored_lan_ip(pip):
                                            self._send_json(400, {"ok": False, "error": "PS5 IP must be a literal private or loopback IPv4/IPv6 address (no %zone or hostname)."})
                                            return
                                        clean_ps5_patch["ip"] = pip
                                    eff_ps5_en = clean_ps5_patch.get("enabled", bool(cur_ps5.get("enabled", False)))
                                    eff_ps5_ip = clean_ps5_patch.get("ip", str(cur_ps5.get("ip") or "").strip())
                                    if eff_ps5_en and not _is_valid_stored_lan_ip(eff_ps5_ip):
                                        self._send_json(400, {"ok": False, "error": "Enter a valid private or loopback PS5 IP address when PS5 Bridge is enabled."})
                                        return

                                new_lr: Optional[dict[str, Any]] = None
                                if "lan_relay" in body:
                                    lr_in = body["lan_relay"]
                                    if not isinstance(lr_in, dict):
                                        self._send_json(400, {"ok": False, "error": "Invalid lan_relay settings object."})
                                        return
                                    new_lr = deep_merge(DEFAULT_CONFIG["lan_relay"], cur_cfg.get("lan_relay") if isinstance(cur_cfg.get("lan_relay"), dict) else {})
                                    if "mode" in lr_in:
                                        m_val = str(lr_in["mode"] or "").strip().lower()
                                        if m_val not in ("local", "receive", "send"):
                                            self._send_json(400, {"ok": False, "error": "lan_relay.mode must be 'local', 'receive', or 'send'."})
                                            return
                                        new_lr["mode"] = m_val
                                    for pk in ("port", "target_port"):
                                        if pk in lr_in:
                                            pv = lr_in[pk]
                                            if isinstance(pv, bool) or not isinstance(pv, int) or not (1024 <= pv <= 65535):
                                                self._send_json(400, {"ok": False, "error": f"lan_relay.{pk} must be between 1024 and 65535."})
                                                return
                                            new_lr[pk] = pv
                                    if "discovery_port" in lr_in:
                                        dv = lr_in["discovery_port"]
                                        if isinstance(dv, bool) or not isinstance(dv, int) or not (dv == 0 or 1024 <= dv <= 65535):
                                            self._send_json(400, {"ok": False, "error": "lan_relay.discovery_port must be 0 or 1024..65535."})
                                            return
                                        new_lr["discovery_port"] = dv
                                    if "auto_discover" in lr_in:
                                        if not isinstance(lr_in["auto_discover"], bool):
                                            self._send_json(400, {"ok": False, "error": "lan_relay.auto_discover must be boolean."})
                                            return
                                        new_lr["auto_discover"] = lr_in["auto_discover"]
                                    if "target_ip" in lr_in:
                                        tip = str(lr_in["target_ip"] or "").strip()
                                        if tip and not _is_valid_stored_lan_ip(tip):
                                            self._send_json(400, {"ok": False, "error": "Relay target IP must be a literal private or loopback IPv4/IPv6 address (no %zone or hostname)."})
                                            return
                                        new_lr["target_ip"] = tip
                                    eff_mode = str(new_lr.get("mode") or "local").lower()
                                    if bool(lr_in.get("generate_pin")):
                                        new_lr["pin"] = _generate_pairing_pin()
                                    elif "pin" in lr_in:
                                        raw_p = lr_in["pin"]
                                        if isinstance(raw_p, bool):
                                            self._send_json(400, {"ok": False, "error": "Pairing PIN must be 6 alphanumeric characters."})
                                            return
                                        s_p = str(raw_p or "").strip()
                                        if s_p == "":
                                            new_lr["pin"] = _generate_pairing_pin() if eff_mode == "receive" else ""
                                        else:
                                            norm_p = normalize_pairing_pin(s_p)
                                            if not norm_p:
                                                self._send_json(400, {"ok": False, "error": "Pairing PIN must be exactly 6 alphanumeric characters (A-Z, 0-9)."})
                                                return
                                            new_lr["pin"] = norm_p
                                    elif eff_mode == "receive" and not normalize_pairing_pin(new_lr.get("pin")):
                                        new_lr["pin"] = _generate_pairing_pin()

                                # All validations succeeded — apply mutations atomically under parent._lock
                                if "poll_interval_sec" in body:
                                    cur_cfg["poll_interval_sec"] = round(float(body["poll_interval_sec"]), 2)
                                if "application_id" in body:
                                    cur_cfg["application_id"] = str(body["application_id"]).strip()
                                if clean_ps5_patch is not None:
                                    base_ps5 = cur_cfg.get("ps5") if isinstance(cur_cfg.get("ps5"), dict) else dict(DEFAULT_CONFIG["ps5"])
                                    cur_cfg["ps5"] = deep_merge(base_ps5, clean_ps5_patch)
                                if new_lr is not None:
                                    cur_cfg["lan_relay"] = new_lr

                                disp = cur_cfg.setdefault("display", dict(DEFAULT_CONFIG["display"]))
                                for dk in ("show_multiplayer", "detect_mods"):
                                    if dk in body:
                                        bval = bool(body[dk])
                                        disp[dk] = bval
                                        applied_disp[dk] = bval
                                if applied_disp:
                                    if cur_cfg.get("active_preset", "default") == "default":
                                        cur_cfg.setdefault("user_default_display", dict(disp)).update(applied_disp)
                                    _record_web_overrides(cur_cfg, applied_disp, vise_overrides=v_ov)

                                save_config(parent.config_path, cur_cfg)
                                new_disp, _ = _resolve_effective_display(cur_cfg, v_ov, mutate_cfg=False)
                                adv_out = self._build_advanced_state(cur_cfg, new_disp)
                        except OSError as exc:
                            _safe_stderr_log(f"[dashboard] Failed to save config.json: {exc}")
                            self._send_json(500, {"ok": False, "error": "Could not save config.json (check file permissions)."})
                            return

                        if parent.on_display_changed is not None and applied_disp:
                            parent.on_display_changed(applied_disp)
                        if parent.action_handler is not None:
                            try:
                                parent.action_handler("advanced_updated", {"advanced": adv_out})
                            except Exception:
                                pass
                        self._send_json(200, {
                            "ok": True,
                            "advanced": adv_out,
                            "display": new_disp,
                        })
                        return
                    if parsed.path == "/api/action":
                        if clen <= 0 or clen > 560_000:
                            self._send_json(400, {"ok": False, "error": "Invalid payload size."})
                            return
                        try:
                            body = json.loads(self.rfile.read(clen).decode("utf-8"))
                        except Exception:
                            self._send_json(400, {"ok": False, "error": "Malformed JSON."})
                            return
                        act = str(body.get("action") or "").strip().lower()
                        if act != "send_feedback" and clen > 8192:
                            self._send_json(400, {"ok": False, "error": "Invalid payload size."})
                            return
                        cur_cfg = parent.cfg_getter()
                        if act == "check_update":
                            info = check_for_updates(timeout=6.0)
                            hf_rev = 0
                            if cur_cfg.get("auto_hotfixes", True):
                                hf = fetch_data_hotfix(timeout=6.0, force=True)
                                if hf:
                                    hf_rev = int(hf.get("revision", 0) or 0)
                            if parent.action_handler is not None:
                                try:
                                    parent.action_handler("check_update", {"update": info, "hotfix_rev": hf_rev})
                                except Exception:
                                    pass
                            self._send_json(200, {
                                "ok": True,
                                "current": APP_VERSION,
                                "update": info or {"update_available": False, "latest": APP_VERSION, "url": RELEASES_PAGE_URL},
                                "hotfix_rev": hf_rev,
                            })
                            return
                        if act == "debug_snapshot":
                            st_snap = self._safe_get_status(force=False)
                            if not st_snap and parent.status_getter is None:
                                try:
                                    st_snap = collect_dashboard_status(parent.config_path, cur_cfg)
                                except Exception:
                                    st_snap = {}
                            snap_payload = {
                                "category": "copy_debug",
                                "mod_version": APP_VERSION,
                                "vise_version": st_snap.get("vise_version", ""),
                                "sprite_budget": st_snap.get("sprite_budget", ""),
                                "runner": st_snap.get("detected_runner", ""),
                                "region": st_snap.get("region", ""),
                                "place": st_snap.get("place", ""),
                                "vehicle_name": st_snap.get("vehicle", ""),
                                "radio_station": st_snap.get("radio_station", ""),
                                "radio_song": st_snap.get("radio_song", ""),
                                "rpc_line1": st_snap.get("rpc_line1", ""),
                                "rpc_line2": st_snap.get("rpc_line2", ""),
                            }
                            self._send_json(200, {"ok": True, "text": format_debug_snapshot_text(snap_payload)})
                            return
                        if act == "send_feedback":
                            include_diag = body.get("include_diag") is not False
                            st_snap = self._safe_get_status(force=False) if include_diag else {}
                            if include_diag:
                                merged_fb: dict[str, Any] = {
                                    "category": body.get("category", "bug_report"),
                                    "vise_version": st_snap.get("vise_version", ""),
                                    "runner": st_snap.get("detected_runner", ""),
                                    "region": body.get("region") or st_snap.get("region", ""),
                                    "place": body.get("place") or st_snap.get("place", ""),
                                    "coords": st_snap.get("coords"),
                                    "vehicle_model": st_snap.get("vehicle_model", ""),
                                    "vehicle_name": body.get("vehicle_name") or st_snap.get("vehicle", ""),
                                    "radio_station": body.get("radio_station") or st_snap.get("radio_station", ""),
                                    "radio_song": body.get("radio_song") or st_snap.get("radio_song", ""),
                                    "radio_song_hash": st_snap.get("radio_song_hash", ""),
                                    "activity": body.get("activity") or st_snap.get("activity", ""),
                                    "note": body.get("note", ""),
                                    "rpc_line1": st_snap.get("rpc_line1", ""),
                                    "rpc_line2": st_snap.get("rpc_line2", ""),
                                    "diag": st_snap.get("diag_summary", ""),
                                    "screenshot_b64": body.get("screenshot_b64", ""),
                                }
                            else:
                                merged_fb = {
                                    "category": body.get("category", "bug_report"),
                                    "place": body.get("place", ""),
                                    "vehicle_name": body.get("vehicle_name", ""),
                                    "radio_song": body.get("radio_song", ""),
                                    "activity": body.get("activity", ""),
                                    "note": body.get("note", ""),
                                    "screenshot_b64": body.get("screenshot_b64", ""),
                                }
                            fb_meta: dict[str, str] = {}
                            ok_fb, msg_fb = _send_dashboard_feedback(
                                cur_cfg,
                                merged_fb,
                                config_path=parent.config_path,
                                out_meta=fb_meta,
                            )
                            self._send_json(
                                200 if ok_fb else 400,
                                {"ok": ok_fb, "message": msg_fb, "id": fb_meta.get("id", "")},
                            )
                            return
                        if act == "send_test_rpc":
                            live_st = self._safe_get_status(force=False)
                            if isinstance(live_st, dict) and live_st.get("game_running") and live_st.get("discord_connected"):
                                self._send_json(200, {
                                    "ok": True,
                                    "message": "GTA VI is already running and connected to Discord — check your profile for your live status!",
                                })
                                return
                            ok_t, msg_t = _send_test_rpc_once(cur_cfg, duration_sec=15.0)
                            self._send_json(200 if ok_t else 400, {"ok": ok_t, "message": msg_t})
                            return
                        if act == "list_runners":
                            active_vp = parent.vise_path_getter() if parent.vise_path_getter is not None else None
                            r_list = _discover_runner_scripts_dirs(parent.config_path, cur_cfg, active_vise_path=active_vp)
                            self._send_json(200, {"ok": True, "runners": r_list})
                            return
                        if act == "install_runner":
                            target_p = str(body.get("path") or "").strip()
                            with parent._lock:
                                ok_ir, msg_ir, new_vp = _install_mod_to_runner_scripts_dir(parent.config_path, cur_cfg, target_p)
                            if ok_ir and parent.action_handler is not None and new_vp is not None:
                                try:
                                    parent.action_handler("runner_switched", {"vise_path": new_vp})
                                except Exception:
                                    pass
                            active_vp = new_vp or (parent.vise_path_getter() if parent.vise_path_getter is not None else None)
                            r_list = _discover_runner_scripts_dirs(parent.config_path, cur_cfg, active_vise_path=active_vp)
                            self._send_json(200 if ok_ir else 400, {"ok": ok_ir, "message": msg_ir, "runners": r_list})
                            return
                        if act == "sync_all_runners":
                            active_vp = parent.vise_path_getter() if parent.vise_path_getter is not None else None
                            with parent._lock:
                                ok_sa, msg_sa, cnt_sa, r_list = _sync_mod_to_all_runners(
                                    parent.config_path, cur_cfg, active_vise_path=active_vp
                                )
                            self._send_json(
                                200 if ok_sa else 400,
                                {"ok": ok_sa, "message": msg_sa, "updated_count": cnt_sa, "runners": r_list},
                            )
                            return
                        if act == "self_update":
                            active_vp = parent.vise_path_getter() if parent.vise_path_getter is not None else None
                            is_live = parent.status_getter is not None
                            def _req_shutdown() -> None:
                                if parent.action_handler is not None:
                                    try:
                                        parent.action_handler("self_update_restart", {})
                                    except Exception:
                                        pass
                            ok_su, msg_su, meta_su = perform_self_update(
                                parent.config_path,
                                cur_cfg,
                                active_vise_path=active_vp,
                                force=bool(body.get("force", False)),
                                schedule_restart=True,
                                is_live_daemon=is_live,
                                shutdown_cb=_req_shutdown if is_live else None,
                                current_token=parent.token if is_live else "",
                            )
                            resp_obj = {"ok": ok_su, "message": msg_su}
                            resp_obj.update(meta_su)
                            self._send_json(200 if ok_su else 400, resp_obj)
                            return
                        if act == "lan_discover":
                            lr_cfg = cur_cfg.get("lan_relay") if isinstance(cur_cfg.get("lan_relay"), dict) else {}
                            raw_dp = body.get("discovery_port") if body.get("discovery_port") is not None else lr_cfg.get("discovery_port", LAN_RELAY_DISCOVERY_PORT)
                            if isinstance(raw_dp, bool):
                                self._send_json(400, {"ok": False, "error": "Invalid discovery_port."})
                                return
                            try:
                                dport = int(raw_dp)
                            except (TypeError, ValueError):
                                self._send_json(400, {"ok": False, "error": "Invalid discovery_port."})
                                return
                            if dport == 0:
                                dport = LAN_RELAY_DISCOVERY_PORT
                            if not (1024 <= dport <= 65535):
                                self._send_json(400, {"ok": False, "error": "discovery_port must be 1024..65535."})
                                return
                            receivers = discover_lan_receivers(discovery_port=dport, timeout=1.2)
                            self._send_json(200, {"ok": True, "receivers": receivers})
                            return
                        if act == "lan_relay_test":
                            lr_cfg = cur_cfg.get("lan_relay") if isinstance(cur_cfg.get("lan_relay"), dict) else {}
                            raw_tip = body.get("target_ip") if body.get("target_ip") is not None else lr_cfg.get("target_ip", "")
                            raw_tport = body.get("target_port") if body.get("target_port") is not None else lr_cfg.get("target_port", LAN_RELAY_DEFAULT_PORT)
                            raw_pin = body.get("pin") if body.get("pin") is not None else lr_cfg.get("pin", "")
                            tip = str(raw_tip or "").strip()
                            if not _is_valid_stored_lan_ip(tip):
                                self._send_json(400, {"ok": False, "message": "Enter a valid private or loopback IPv4/IPv6 address (no %zone or hostname)."})
                                return
                            if isinstance(raw_tport, bool):
                                self._send_json(400, {"ok": False, "message": "Target port must be between 1024 and 65535."})
                                return
                            try:
                                tport = int(raw_tport)
                            except (TypeError, ValueError):
                                self._send_json(400, {"ok": False, "message": "Target port must be between 1024 and 65535."})
                                return
                            if not (1024 <= tport <= 65535):
                                self._send_json(400, {"ok": False, "message": "Target port must be between 1024 and 65535."})
                                return
                            pin = normalize_pairing_pin(raw_pin)
                            if not pin:
                                self._send_json(400, {"ok": False, "message": "Enter a valid 6-character alphanumeric Pairing PIN first."})
                                return
                            ok_rt, msg_rt = LanRelaySender(
                                target_ip=tip,
                                target_port=tport,
                                pin=pin,
                                auto_discover=False,
                            ).test_connection(timeout=3.0)
                            if ok_rt:
                                self._send_json(200, {"ok": True, "message": "Relay connection & PIN verified!"})
                            else:
                                self._send_json(400, {"ok": False, "message": msg_rt or "Relay connection failed."})
                            return
                        self._send_json(400, {"ok": False, "error": "Unknown action."})
                        return
                    if parsed.path == "/api/upload":
                        qs = urllib.parse.parse_qs(parsed.query)
                        slot = str((qs.get("slot") or [""])[0]).strip().lower()
                        fname = str((qs.get("filename") or ["image.png"])[0]).strip()
                        if slot not in CUSTOM_IMAGE_SLOTS:
                            self._send_json(400, {"ok": False, "error": "Invalid image slot."})
                            return
                        if clen <= 0 or clen > MAX_CUSTOM_IMAGE_BYTES:
                            self._send_json(413, {"ok": False, "error": "Image must be between 1 byte and 8 MB."})
                            return
                        raw = self.rfile.read(clen)
                        url, err = upload_image_to_catbox(raw, filename=fname)
                        if not url:
                            self._send_json(502, {"ok": False, "error": err})
                            return
                        with parent._lock:
                            cur_cfg = parent.cfg_getter()
                            active_vp, v_ov = self._get_vise_overrides(cur_cfg)
                            updated = _save_custom_image_slot(parent.config_path, cur_cfg, slot, url, vise_overrides=v_ov)
                            _save_custom_slot_local_png(parent.config_path, cur_cfg, slot, raw, vise_path=active_vp)
                            ack_dirs = _collect_wallpaper_target_dirs(parent.config_path, cur_cfg, vise_path=active_vp)
                        parent._emit_wallpaper_ack(ack_dirs, slot=slot)
                        if parent.on_applied is not None:
                            parent.on_applied(slot, url)
                        self._send_json(200, {"ok": True, "url": url, "custom_images": updated})
                        return
                    if parsed.path == "/api/wallpaper":
                        max_wp_json = 16 * 1024 * 1024
                        if clen <= 0 or clen > max_wp_json:
                            self._send_json(413, {"ok": False, "error": "Wallpaper payload must be under 16 MB."})
                            return
                        try:
                            body = json.loads(self.rfile.read(clen).decode("utf-8"))
                        except Exception:
                            self._send_json(400, {"ok": False, "error": "Malformed JSON."})
                            return
                        if not isinstance(body, dict):
                            self._send_json(400, {"ok": False, "error": "Invalid JSON object."})
                            return
                        active_vp = parent.vise_path_getter() if parent.vise_path_getter is not None else None
                        if body.get("clear"):
                            with parent._lock:
                                cur_cfg = parent.cfg_getter()
                                ver = _clear_custom_wallpaper(parent.config_path, cur_cfg, vise_path=active_vp)
                                ack_dirs = _collect_wallpaper_target_dirs(parent.config_path, cur_cfg, vise_path=active_vp)
                            parent._emit_wallpaper_ack(ack_dirs)
                            self._send_json(200, {"ok": True, "has_custom_wallpaper": False, "wallpaper_version": ver})
                            return
                        img_b64 = str(body.get("image_b64") or "").strip()
                        blur_b64 = str(body.get("blur_b64") or "").strip()
                        if img_b64.startswith("data:"):
                            img_b64 = img_b64.split(",", 1)[-1]
                        if blur_b64.startswith("data:"):
                            blur_b64 = blur_b64.split(",", 1)[-1]
                        try:
                            png_bytes = base64.b64decode(img_b64, validate=True)
                            blur_bytes = base64.b64decode(blur_b64, validate=True) if blur_b64 else None
                        except Exception:
                            self._send_json(400, {"ok": False, "error": "Invalid base64 PNG data."})
                            return
                        raw_accent = body.get("accent_idx")
                        accent_idx = int(raw_accent) if isinstance(raw_accent, (int, float)) and 1 <= int(raw_accent) <= 13 else None
                        with parent._lock:
                            cur_cfg = parent.cfg_getter()
                            ok_wp, note_wp, ver = _save_custom_wallpaper(
                                parent.config_path,
                                cur_cfg,
                                png_bytes,
                                blur_bytes=blur_bytes,
                                vise_path=active_vp,
                                accent_idx=accent_idx,
                            )
                            ack_dirs = _collect_wallpaper_target_dirs(parent.config_path, cur_cfg, vise_path=active_vp) if ok_wp else []
                        if not ok_wp:
                            self._send_json(400, {"ok": False, "error": note_wp})
                            return
                        parent._emit_wallpaper_ack(ack_dirs, accent_idx=accent_idx)
                        self._send_json(200, {
                            "ok": True,
                            "has_custom_wallpaper": True,
                            "wallpaper_version": ver,
                            "note": note_wp,
                        })
                        return
                    self._send_json(404, {"ok": False, "error": "Not found."})

            class _Server(http.server.ThreadingHTTPServer):
                daemon_threads = True
                allow_reuse_address = True

            srv: Optional[http.server.ThreadingHTTPServer] = None
            if self._preferred_port > 0:
                try:
                    srv = _Server(("127.0.0.1", self._preferred_port), _Handler)
                except OSError:
                    srv = None
            if srv is None:
                srv = _Server(("127.0.0.1", 0), _Handler)
            self._server = srv
            self.port = int(srv.server_address[1])
            self._thread = threading.Thread(target=srv.serve_forever, name="gta6-rpc-studio", daemon=True)
            self._thread.start()
            if self._session_file is not None:
                _write_dashboard_session(self._session_file, self.port, self.token)
            return self._build_url(tab, anchor)

    def open_in_browser(
        self,
        tab: Optional[str] = None,
        anchor: Optional[str] = None,
        async_open: bool = False,
    ) -> str:
        url = self.ensure_started(tab=tab, anchor=anchor)
        if async_open:
            def _launch() -> None:
                if not _open_url_in_browser(url):
                    print(f"[dashboard] Open this URL in your browser: {url}")
            threading.Thread(target=_launch, name="gta6-rpc-open-browser", daemon=True).start()
        elif not _open_url_in_browser(url):
            print(f"[dashboard] Open this URL in your browser: {url}")
        return url

    def check_idle_shutdown(self) -> None:
        if self._idle_timeout_sec <= 0.0:
            return
        with self._lock:
            if self._server is not None and (time.monotonic() - self._last_activity) >= self._idle_timeout_sec:
                srv = self._server
                self._server = None
                self.port = 0
                _clear_dashboard_session(self._session_file, expected_token=self.token)
                threading.Thread(target=srv.shutdown, daemon=True).start()

    def stop(self) -> None:
        with self._lock:
            srv = self._server
            self._server = None
            self.port = 0
            _clear_dashboard_session(self._session_file, expected_token=self.token)
        if srv is not None:
            try:
                srv.shutdown()
                srv.server_close()
            except Exception:
                pass


def run_custom_image_studio_cli(config_path: Path, default_tab: str = "images") -> int:
    """Open the local Web Dashboard / Custom Image Studio in the browser until closed or idle."""
    is_tty = bool(sys.stdin is not None and hasattr(sys.stdin, "isatty") and sys.stdin.isatty())
    title = "Web Dashboard" if default_tab == "settings" else "Custom Image Studio"
    # If the live background RPC daemon is already running its dashboard server, open that exact
    # same port & session so Phone App, Start Menu, and CLI all share one live dashboard!
    live_session = _probe_live_dashboard_session(config_path)
    if live_session is not None:
        live_port, live_token = live_session
        live_url = _build_dashboard_url(live_port, live_token, tab=default_tab)
        if not _open_url_in_browser(live_url):
            print(f"[dashboard] Open this URL in your browser: {live_url}")
        elif is_tty:
            print(f"\nOpened live GTA VI RPC {title} on port {live_port}:\n  {live_url}")
        return 0

    cfg_state: dict[str, Any] = {
        "cfg": load_config(config_path),
        "mtime": config_path.stat().st_mtime if config_path.exists() else 0.0,
    }
    status_cache_lock = threading.Lock()
    status_cache: dict[str, Any] = {"at": 0.0, "val": None, "vise_path": None}
    STATUS_CACHE_TTL_SEC = 6.0

    def _get_cfg() -> dict[str, Any]:
        try:
            mt = config_path.stat().st_mtime
            if mt != cfg_state["mtime"]:
                cfg_state["cfg"] = load_config(config_path)
                cfg_state["mtime"] = mt
        except OSError:
            pass
        return cfg_state["cfg"]

    def _get_vise_path() -> Optional[Path]:
        c = _get_cfg()
        vp = detect_vise_json(c.get("paths", {}).get("vise_json", "auto"))
        if vp is not None:
            status_cache["vise_path"] = vp
            return vp
        return status_cache.get("vise_path")

    def _get_status(force: bool = False) -> dict[str, Any]:
        now_m = time.monotonic()
        with status_cache_lock:
            if not force and status_cache["val"] is not None and (now_m - float(status_cache["at"])) < STATUS_CACHE_TTL_SEC:
                return dict(status_cache["val"])
            c_snap = json.loads(json.dumps(_get_cfg()))
            fresh = collect_dashboard_status(config_path, c_snap)
            status_cache["val"] = fresh
            status_cache["at"] = time.monotonic()
            return dict(fresh)

    def _invalidate_status_cache(*_args: Any, **_kwargs: Any) -> None:
        with status_cache_lock:
            status_cache["at"] = 0.0

    def _on_action(act_name: str, payload: dict[str, Any]) -> None:
        if act_name == "runner_switched" and isinstance(payload.get("vise_path"), Path):
            status_cache["vise_path"] = payload["vise_path"]
        _invalidate_status_cache()

    studio = CustomImageStudioServer(
        config_path,
        _get_cfg,
        on_applied=_invalidate_status_cache,
        status_getter=_get_status,
        on_display_changed=_invalidate_status_cache,
        action_handler=_on_action,
        vise_path_getter=_get_vise_path,
        preferred_port=DASHBOARD_PREFERRED_PORT,
        session_file=_dashboard_session_path(config_path),
    )
    url = studio.open_in_browser(tab=default_tab)
    if is_tty:
        print(f"\nGTA VI RPC {title} running at:\n  {url}")
        print("Changes save automatically and hot-reload into the running RPC bridge.")
        print("Press Enter (or Ctrl+C) here when finished to close...")
        try:
            input()
        except (KeyboardInterrupt, EOFError):
            pass
        finally:
            studio.stop()
    else:
        # Windowless launch (e.g. Windows Start Menu shortcut via pythonw.exe or Linux .desktop entry)
        try:
            while studio._server is not None:
                time.sleep(5.0)
                studio.check_idle_shutdown()
        except KeyboardInterrupt:
            pass
        finally:
            studio.stop()
    return 0


def start_custom_image_action(
    action: str,
    config_path: Path,
    cfg: dict[str, Any],
    studio: CustomImageStudioServer,
    vise_path: Optional[Path] = None,
    on_applied: Optional[Any] = None,
) -> None:
    """Handle an in-game 3D Phone App Studio/Dashboard action (open_studio, open_dashboard, paste_url, upload_snap, clear)."""
    act = str(action or "").strip()
    if not act:
        return
    if act == "open_studio" or act.startswith("open_studio:"):
        s_nonce = act.split(":", 1)[1].strip() if ":" in act else ""
        if s_nonce:
            studio.set_wallpaper_ack_nonce(s_nonce)
        url = studio.open_in_browser(tab="images", async_open=True)
        print(f"[custom-images] Opened Studio at {url}")
        return
    if act == "open_dashboard" or act.startswith("open_dashboard:"):
        d_nonce = act.split(":", 1)[1].strip() if ":" in act else ""
        if d_nonce:
            studio.set_wallpaper_ack_nonce(d_nonce)
        url = studio.open_in_browser(tab="settings", async_open=True)
        print(f"[dashboard] Opened Web Dashboard at {url}")
        return
    if act == "open_wallpaper" or act.startswith("open_wallpaper:"):
        wp_nonce = act.split(":", 1)[1].strip() if ":" in act else ""
        if wp_nonce:
            studio.set_wallpaper_ack_nonce(wp_nonce)
        url = studio.open_in_browser(tab="images", anchor="phone-wallpaper", async_open=True)
        print(f"[wallpaper] Opened Phone Wallpaper uploader at {url}")
        return

    parts = act.split(":", 2)
    verb = parts[0].strip().lower()
    slot = parts[1].strip().lower() if len(parts) >= 2 else ""
    if slot not in CUSTOM_IMAGE_SLOTS:
        return
    slot_label = {"large": "Large Icon", "jason": "Jason Portrait", "lucia": "Lucia Portrait", "together": "Together Portrait"}[slot]

    def _worker() -> None:
        if verb == "clear":
            _save_custom_image_slot(config_path, cfg, slot, "")
            if on_applied is not None:
                on_applied(slot, "")
            msg = f"Cleared custom {slot_label} (back to built-in art)."
            print(f"[custom-images] {msg}")
            _send_desktop_notice("GTA VI Rich Presence", msg)
            return

        if verb == "paste_url":
            clip = _read_text_from_clipboard()
            if not _is_valid_custom_image_url(clip):
                msg = "Clipboard does not contain a valid https:// image URL."
                print(f"[custom-images] {msg}")
                _send_desktop_notice("GTA VI Rich Presence", msg)
                return
            _save_custom_image_slot(config_path, cfg, slot, clip)
            if on_applied is not None:
                on_applied(slot, clip)
            warn = " (Note: Discord attachment links expire after ~24h.)" if _is_expiring_discord_cdn_url(clip) else ""
            msg = f"Applied custom {slot_label} from clipboard!{warn}"
            print(f"[custom-images] {msg}")
            _send_desktop_notice("GTA VI Rich Presence", msg)
            return

        if verb == "upload_snap" and len(parts) == 3:
            fname = parts[2].strip()
            if not _SAFE_SNAP_NAME_RE.match(fname):
                return
            if not vise_path:
                _send_desktop_notice("GTA VI Rich Presence", "Could not locate VISE scripts folder for snapshot upload.")
                return
            snap_file = vise_path.parent.parent / "vise_exports" / fname
            if not snap_file.is_file() or snap_file.is_symlink():
                _send_desktop_notice("GTA VI Rich Presence", f"Snapshot file not found ({fname}).")
                return
            try:
                raw = snap_file.read_bytes()
            except OSError as exc:
                _send_desktop_notice("GTA VI Rich Presence", f"Could not read snapshot: {exc}")
                return
            # Ensure captured in-game icon snaps are crisp 1:1 squares even if VISE fell back to full-screen capture
            raw = _center_crop_png_square(raw)
            url, err = upload_image_to_catbox(raw, filename=fname)
            if not url:
                print(f"[custom-images] Snapshot upload failed: {err}")
                _send_desktop_notice("GTA VI Rich Presence", f"Snapshot upload failed: {err}")
                return
            _save_custom_image_slot(config_path, cfg, slot, url)
            _save_custom_slot_local_png(config_path, cfg, slot, raw, vise_path=vise_path)
            if on_applied is not None:
                on_applied(slot, url)
            msg = f"Snapped & applied custom {slot_label} to Discord!"
            print(f"[custom-images] {msg} ({url})")
            _send_desktop_notice("GTA VI Rich Presence", msg)

    threading.Thread(target=_worker, name="gta6-rpc-custom-img", daemon=True).start()


def build_feedback_payload(
    category: str,
    vise_live: Optional[dict[str, Any]],
    activity: Optional[dict[str, Any]],
    places: list[tuple[str, int, float, float, float]],
    vehicles: dict[str, tuple[str, str]],
    radio_tracks: Optional[tuple[list[tuple[str, str, float]], dict[int, int]]],
    detected_runner: Optional[str] = None,
    vise_path: Optional[Path] = None,
    *,
    diag: str = "",
    pre_phone_card: Optional[tuple[str, str]] = None,
) -> dict[str, Any]:
    """Build a strictly structured, zero-personal-data feedback payload from live game telemetry."""
    vl = vise_live if isinstance(vise_live, dict) else {}
    x_raw, y_raw, z_raw = vl.get("x"), vl.get("y"), vl.get("z")
    coords: Optional[list[float]] = None
    place = ""
    if all(isinstance(v, (int, float)) for v in (x_raw, y_raw, z_raw)):
        fx, fy, fz = float(x_raw), float(y_raw), float(z_raw)
        if abs(fx) > 0.1 or abs(fy) > 0.1 or abs(fz) > 0.1:
            coords = [round(fx, 1), round(fy, 1), round(fz, 1)]
            found_place = lookup_precise_place(places, fx, fy, fz)
            if found_place:
                place = found_place
    if not place:
        lm = str(vl.get("landmark") or "").strip()
        if lm and lm.lower() != "leonida":
            place = lm

    region = str(vl.get("region") or "").strip()[:64]
    veh_model = str(vl.get("vehicle_model") or "").strip()[:20]
    veh_name = ""
    if veh_model:
        veh_entry = vehicles.get(veh_model.upper())
        if veh_entry:
            veh_name = str(veh_entry[0])[:64]
        elif vl.get("vehicle_name"):
            veh_name = str(vl.get("vehicle_name") or "").strip()[:64]

    radio_station = str(vl.get("radio_station") or "").strip()[:64]
    raw_th = vl.get("radio_track_hash") or 0
    raw_sh = vl.get("radio_song_text_hash") or 0
    song_hash = ""
    try:
        h_int = int(raw_th or raw_sh or 0) & 0xFFFFFFFF
        if h_int:
            song_hash = str(h_int)
    except (TypeError, ValueError):
        pass
    radio_song = ""
    if vl.get("radio_is_custom") and vl.get("radio_song_title"):
        ct = str(vl.get("radio_song_title") or "").strip()
        ca = str(vl.get("radio_song_artist") or "").strip()
        radio_song = f"{ct} — {ca}" if ca else ct
    else:
        tr_info = lookup_radio_track(radio_tracks, raw_th, raw_sh)
        if tr_info:
            radio_song = f"{tr_info[0]} — {tr_info[1]}" if tr_info[1] else tr_info[0]

    vise_ver = read_vise_bundle_version(vise_path) or str(vl.get("vise_luau_version") or "").strip()
    rpc_l1 = str((activity or {}).get("details") or "").strip()[:128]
    rpc_l2 = str((activity or {}).get("state") or "").strip()[:128]
    # When reporting from the 3D Phone App, prefer the pre-phone card/activity so opening the phone to report doesn't mask the real issue
    if vl.get("phone_open") and pre_phone_card and pre_phone_card[0] and rpc_l1.startswith("On the Phone"):
        rpc_l1 = str(pre_phone_card[0])[:128]
        rpc_l2 = str(pre_phone_card[1])[:128]
    pre_ph_act = str(vl.get("pre_phone_activity") or "").strip()
    eff_fb_act = pre_ph_act if (vl.get("phone_open") and pre_ph_act) else str(vl.get("activity") or "").strip()
    sprite_budget_str = ""
    sp_cur = vl.get("script_sprites")
    sp_peak = vl.get("script_sprites_peak")
    sp_cap = vl.get("script_sprites_cap")
    if isinstance(sp_peak, (int, float)) and sp_peak >= 0:
        cap_i = int(sp_cap) if isinstance(sp_cap, (int, float)) and sp_cap > 0 else 400
        cur_i = int(sp_cur) if isinstance(sp_cur, (int, float)) and sp_cur >= 0 else 0
        sprite_budget_str = f"{cur_i}/{cap_i} (peak {int(sp_peak)})"

    return {
        "category": category,
        "mod_version": APP_VERSION,
        "vise_version": vise_ver[:32],
        "runner": str(detected_runner or "").strip().lower()[:32],
        "coords": coords,
        "region": region,
        "place": place[:64],
        "vehicle_model": veh_model,
        "vehicle_name": veh_name,
        "radio_station": radio_station,
        "radio_song_hash": song_hash,
        "radio_song": radio_song[:96],
        "activity": eff_fb_act[:64],
        "rpc_line1": rpc_l1,
        "rpc_line2": rpc_l2,
        "sprite_budget": sprite_budget_str[:32],
        "diag": str(diag or "").strip()[:220],
    }


def format_debug_snapshot_text(payload: dict[str, Any]) -> str:
    """Format a clean, paste-ready debug snapshot for Discord or GitHub Issues."""
    lines = [
        f"GTA VI Rich Presence Debug Snapshot (v{payload.get('mod_version', APP_VERSION)})",
        f"- Category : {payload.get('category', 'copy_debug')}",
    ]
    if payload.get("vise_version"):
        lines.append(f"- VISE     : {payload['vise_version']}")
    if payload.get("sprite_budget"):
        lines.append(f"- Sprites  : {payload['sprite_budget']}")
    if payload.get("runner"):
        lines.append(f"- Runner   : {payload['runner']}")
    if payload.get("region") or payload.get("place"):
        lines.append(f"- Location : {payload.get('place') or '-'} ({payload.get('region') or '-'})")
    if payload.get("coords"):
        c = payload["coords"]
        lines.append(f"- Coords   : {c[0]}, {c[1]}, {c[2]}")
    if payload.get("vehicle_model") or payload.get("vehicle_name"):
        lines.append(f"- Vehicle  : {payload.get('vehicle_name') or 'Unknown'} ({payload.get('vehicle_model') or '-'})")
    if payload.get("radio_station") or payload.get("radio_song") or payload.get("radio_song_hash"):
        lines.append(
            f"- Radio    : {payload.get('radio_station') or '-'} | "
            f"{payload.get('radio_song') or 'Unknown'} | hash={payload.get('radio_song_hash') or '-'}"
        )
    if payload.get("activity"):
        lines.append(f"- Activity : {payload['activity']}")
    if payload.get("rpc_line1") or payload.get("rpc_line2"):
        lines.append(f"- RPC Card : {payload.get('rpc_line1') or '-'}  ||  {payload.get('rpc_line2') or '-'}")
    return "\n".join(lines) + "\n"


def start_feedback_action(
    category: str,
    cfg: dict[str, Any],
    vise_live: Optional[dict[str, Any]],
    activity: Optional[dict[str, Any]],
    places: list[tuple[str, int, float, float, float]],
    vehicles: dict[str, tuple[str, str]],
    radio_tracks: Optional[tuple[list[tuple[str, str, float]], dict[int, int]]],
    detected_runner: Optional[str] = None,
    vise_path: Optional[Path] = None,
    out_dir: Optional[Path] = None,
    *,
    diag: str = "",
    pre_phone_card: Optional[tuple[str, str]] = None,
    nonce: str = "",
) -> None:
    """Handle an explicit player-triggered Report Issue or Copy Debug Info action from the 3D Phone App."""
    payload = build_feedback_payload(
        category,
        vise_live,
        activity,
        places,
        vehicles,
        radio_tracks,
        detected_runner,
        vise_path,
        diag=diag,
        pre_phone_card=pre_phone_card,
    )
    debug_text = format_debug_snapshot_text(payload)
    save_path = (out_dir or SCRIPT_DIR) / "last_debug_report.txt"

    def _save_local() -> None:
        try:
            save_path.parent.mkdir(parents=True, exist_ok=True)
            save_path.write_text(debug_text, encoding="utf-8")
        except OSError:
            pass

    if category == "copy_debug":
        _save_local()

        def _copy_worker() -> None:
            copied = _copy_text_to_clipboard(debug_text)
            msg = (
                f"Debug info copied to clipboard & saved to {save_path.name}."
                if copied
                else f"Debug info saved to {save_path}."
            )
            print(f"[feedback] {msg}")
            _send_desktop_notice("GTA VI Rich Presence", msg)

        threading.Thread(target=_copy_worker, name="gta6-rpc-copy-debug", daemon=True).start()
        return

    if category not in FEEDBACK_CATEGORIES:
        return

    url = str(cfg.get("feedback_url") or "").strip()

    def _worker() -> None:
        _save_local()
        if not url.startswith("https://"):
            copied = _copy_text_to_clipboard(debug_text)
            msg = (
                f"Feedback endpoint not configured yet — report copied & saved to {save_path.name}."
                if copied
                else f"Feedback endpoint not configured yet — report saved to {save_path}."
            )
            print(f"[feedback] {msg}")
            _send_desktop_notice("GTA VI Rich Presence", msg)
            return
        body_bytes = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=body_bytes,
            method="POST",
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json",
                "User-Agent": f"GTA-VI-Rich-Presence/{APP_VERSION}",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=10.0) as resp:
                if 200 <= resp.status < 300:
                    rid = ""
                    try:
                        rdata = json.loads(resp.read(4096).decode("utf-8", errors="replace"))
                        if isinstance(rdata, dict) and isinstance(rdata.get("id"), str):
                            cand = rdata["id"].strip().upper()
                            if _SUBMITTED_REPORT_ID_RE.match(cand):
                                rid = cand
                    except Exception:
                        rid = ""
                    if rid:
                        _record_submitted_report(save_path.parent / "config.json", rid, category)
                        print(f"[feedback] Sent {category} report successfully (ID: {rid}).")
                        _send_desktop_notice("GTA VI Rich Presence", f"Report sent (ID: {rid}) — check Web Dashboard for status!")
                    else:
                        print(f"[feedback] Sent {category} report successfully.")
                        _send_desktop_notice("GTA VI Rich Presence", "Report sent — thank you!")
                    if nonce:
                        _emit_feedback_ack(save_path.parent / "config.json", cfg, nonce, "ok", vise_path=vise_path)
                    return
                print(f"[feedback] Unexpected HTTP {resp.status} from feedback server.")
        except urllib.error.HTTPError as exc:
            if exc.code == 429:
                msg = "Report rate limit reached — please wait a bit before sending another."
                print(f"[feedback] {msg}")
                if nonce:
                    _emit_feedback_ack(save_path.parent / "config.json", cfg, nonce, "rl", vise_path=vise_path)
                _send_desktop_notice("GTA VI Rich Presence", msg)
                return
            print(f"[feedback] HTTP {exc.code} sending {category} report.")
        except Exception as exc:
            print(f"[feedback] Failed to send {category} report: {exc}")
        if nonce:
            _emit_feedback_ack(save_path.parent / "config.json", cfg, nonce, "err", vise_path=vise_path)
        _copy_text_to_clipboard(debug_text)
        _send_desktop_notice(
            "GTA VI Rich Presence",
            f"Could not reach feedback server — report saved to {save_path.name}.",
        )

    threading.Thread(target=_worker, name="gta6-rpc-feedback", daemon=True).start()


def start_manual_update_check(
    cfg: dict[str, Any],
    on_hotfix: Optional[Any] = None,
    *,
    config_path: Optional[Path] = None,
    vise_path: Optional[Path] = None,
    nonce: str = "",
) -> None:
    """Run an immediate live GitHub update + hotfix check triggered from in-game UI."""
    def _worker() -> None:
        info = check_for_updates(timeout=6.0)
        hf_updated = False
        if cfg.get("auto_hotfixes", True):
            prev_hf = read_cached_hotfix()
            prev_rev = int(prev_hf.get("revision", 0) or 0) if isinstance(prev_hf, dict) else 0
            new_hf = fetch_data_hotfix(timeout=5.0, force=True)
            if isinstance(new_hf, dict):
                new_rev = int(new_hf.get("revision", 0) or 0)
                if new_rev > prev_rev:
                    hf_updated = True
                if on_hotfix is not None:
                    on_hotfix(new_hf)
        title, body = _format_manual_update_notice(info, hotfix_updated=hf_updated)
        print(f"[update] Manual check: {title} — {body}")
        if nonce and config_path is not None:
            if info is None:
                ack_tag = "err"
            elif info.get("update_available"):
                ack_tag = "new"
            elif hf_updated:
                ack_tag = "ok_hf"
            else:
                ack_tag = "ok"
            _emit_update_check_ack(config_path, cfg, nonce, ack_tag, vise_path=vise_path)
        _send_desktop_notice(title, body)

    threading.Thread(target=_worker, name="gta6-rpc-manual-update", daemon=True).start()


def start_background_update_check(
    cfg: dict[str, Any],
    verbose: bool = False,
    vise_overrides: Optional[dict[str, Any]] = None,
) -> None:
    enabled = bool(cfg.get("check_updates", True))
    if cfg.get("prefer_ingame_menu_toggles", True) and vise_overrides and "check_updates" in vise_overrides:
        enabled = bool(vise_overrides["check_updates"])
    if not enabled:
        return

    def _worker() -> None:
        st = _read_update_state()
        now = int(time.time())
        last_checked = int(st.get("checked_at", 0) or 0)
        if (now - last_checked) < UPDATE_CHECK_INTERVAL_SEC:
            info = read_cached_update()
        else:
            info = check_for_updates(timeout=5.0)
        if not info or not info.get("update_available"):
            return
        latest = str(info["latest"])
        url = str(info.get("url") or RELEASES_PAGE_URL)
        print(f"[update] New version v{latest} available (current: v{APP_VERSION}) -> {url}")
        st2 = _read_update_state()
        if str(st2.get("notified_version", "")) != latest:
            _send_desktop_update_notice(latest, url)
            st2["notified_version"] = latest
            _write_update_state(st2)

    threading.Thread(target=_worker, name="gta6-rpc-update-check", daemon=True).start()


def run_update_check_cli(
    open_browser: bool = False,
    *,
    apply_update: bool = False,
    config_path: Path = DEFAULT_CONFIG_PATH,
) -> int:
    print(f"GTA VI Discord Rich Presence v{APP_VERSION}")
    if apply_update:
        print("Checking GitHub for the latest verified release...")
        cfg = load_config(config_path) if config_path.is_file() else dict(DEFAULT_CONFIG)
        ok, msg, meta = perform_self_update(
            config_path,
            cfg,
            force=False,
            schedule_restart=False,
        )
        print(f"[{'ok' if ok else 'warn'}] {msg}")
        if ok and meta.get("updated"):
            if _restart_installed_bridge_sync(SCRIPT_DIR, config_path):
                print("[ok] Restarted background GTA VI Discord RPC bridge!")
            else:
                print("[note] Restart the bridge (or reboot) if it was already running in the background.")
            return 0
        if ok:
            return 0
        if open_browser and not meta.get("dev_checkout"):
            url = str(meta.get("url") or RELEASES_PAGE_URL)
            print(f"Opening release page for manual download: {url}")
            webbrowser.open(url)
        return 1
    print("Checking GitHub for the latest release...")
    info = check_for_updates(timeout=8.0)
    if info is None:
        print("[error] Could not reach GitHub (offline or rate-limited).", file=sys.stderr)
        if open_browser:
            print(f"Opening releases page anyway: {RELEASES_PAGE_URL}")
            webbrowser.open(RELEASES_PAGE_URL)
        return 1
    if info["update_available"]:
        print(f"[update] New version available: v{info['latest']} (you have v{info['current']})")
        print(f"         Download: {info['url']}")
        print("         Run with --update (or click 'Install Update Now' in Web Dashboard) to auto-update with SHA-256 verification!")
        if open_browser:
            print("Opening release download page in your browser...")
            webbrowser.open(info["url"])
    else:
        print(f"[ok] You are up to date! (latest: v{info['latest']})")
        if open_browser:
            print(f"Releases page: {info['url']}")
    return 0


# ---------------------------------------------------------------------------
# Passive data-only hotfix sync (links, runners, locations, vehicles, radio)
# Never downloads or executes code; strictly validates JSON data fields only.
# ---------------------------------------------------------------------------

_SAFE_ASSET_KEY_RE = re.compile(r"^[a-z0-9_]{1,64}$")
_SAFE_PROC_NAME_RE = re.compile(r"^[A-Za-z0-9._-]{2,64}$")
_SAFE_TITLE_ID_RE = re.compile(r"^[A-Z0-9]{4,16}$")


def _safe_https_url(val: Any) -> str:
    s = str(val or "").strip()
    return s[:512] if s.startswith("https://") else ""


def _safe_asset_ref(val: Any) -> str:
    s = str(val or "").strip()
    if not s:
        return ""
    if s.startswith("https://"):
        return s[:512]
    return s if _SAFE_ASSET_KEY_RE.fullmatch(s) else ""


def _sanitize_hotfix(raw: Any) -> Optional[dict[str, Any]]:
    """Strictly validate passive data-only hotfix.json payload (rejects code or unsafe URLs)."""
    if not isinstance(raw, dict) or raw.get("schema") != 1:
        return None
    try:
        rev = int(raw.get("revision", 0) or 0)
    except (TypeError, ValueError):
        return None
    if rev < 0:
        return None

    clean_runners: dict[str, dict[str, str]] = {}
    raw_runners = raw.get("runners")
    if isinstance(raw_runners, dict):
        for r_id, r_val in list(raw_runners.items())[:64]:
            rk = str(r_id or "").strip().lower()
            if not _SAFE_ASSET_KEY_RE.fullmatch(rk) or not isinstance(r_val, dict):
                continue
            entry: dict[str, str] = {}
            if "name" in r_val and str(r_val["name"]).strip():
                entry["name"] = str(r_val["name"]).strip()[:64]
            if "button_label" in r_val and str(r_val["button_label"]).strip():
                entry["button_label"] = str(r_val["button_label"]).strip()[:32]
            if "button_url" in r_val:
                u = _safe_https_url(r_val["button_url"])
                if u or r_val["button_url"] == "":
                    entry["button_url"] = u
            if "image" in r_val:
                im = _safe_asset_ref(r_val["image"])
                if im or r_val["image"] == "":
                    entry["image"] = im
            if "fallback_image" in r_val:
                fb = _safe_asset_ref(r_val["fallback_image"])
                if fb or r_val["fallback_image"] == "":
                    entry["fallback_image"] = fb
            if entry:
                clean_runners[rk] = entry

    clean_procs: list[str] = []
    if isinstance(raw.get("process_names_add"), list):
        for p in raw["process_names_add"][:64]:
            ps = str(p or "").strip()
            if _SAFE_PROC_NAME_RE.fullmatch(ps):
                clean_procs.append(ps)

    clean_tids: list[str] = []
    if isinstance(raw.get("ps5_title_ids_add"), list):
        for t in raw["ps5_title_ids_add"][:32]:
            ts = str(t or "").strip().upper()
            if _SAFE_TITLE_ID_RE.fullmatch(ts):
                clean_tids.append(ts)

    clean_aliases: dict[str, str] = {}
    if isinstance(raw.get("place_aliases"), dict):
        for k, v in list(raw["place_aliases"].items())[:256]:
            ks = str(k or "").strip()[:96]
            vs = str(v or "").strip()[:96]
            if ks and vs:
                clean_aliases[ks] = vs

    clean_places: list[list[Any]] = []
    if isinstance(raw.get("places_add"), list):
        for item in raw["places_add"][:512]:
            if isinstance(item, list) and len(item) >= 5:
                try:
                    nm = str(item[0]).strip()[:96]
                    pr = int(item[1])
                    px, py, pz = float(item[2]), float(item[3]), float(item[4])
                    if nm and all(-25000.0 <= c <= 25000.0 for c in (px, py, pz)):
                        clean_places.append([nm, pr, px, py, pz])
                except (TypeError, ValueError):
                    continue

    clean_vehicles: dict[str, list[str]] = {}
    if isinstance(raw.get("vehicles_patch"), dict):
        for k, v in list(raw["vehicles_patch"].items())[:512]:
            ks = str(k or "").strip().upper()
            if ks and isinstance(v, list) and len(v) >= 2:
                nm = str(v[0] or "").strip()[:64]
                vb = str(v[1] or "Driving").strip()[:24] or "Driving"
                rn = str(v[2] or "").strip()[:64] if len(v) >= 3 and v[2] else ""
                if nm:
                    clean_vehicles[ks] = [nm, vb, rn] if rn else [nm, vb]

    clean_radio: dict[str, list[Any]] = {}
    if isinstance(raw.get("radio_tracks_patch"), dict):
        for k, v in list(raw["radio_tracks_patch"].items())[:512]:
            try:
                hk = str(int(k))
            except (TypeError, ValueError):
                continue
            if isinstance(v, list) and len(v) >= 2:
                tt = str(v[0] or "").strip()[:96]
                ar = str(v[1] or "").strip()[:96]
                try:
                    dur = float(v[2]) if len(v) >= 3 and v[2] else 0.0
                except (TypeError, ValueError):
                    dur = 0.0
                if tt:
                    clean_radio[hk] = [tt, ar, max(0.0, min(3600.0, dur))]

    clean_changelog: list[dict[str, Any]] = []
    if isinstance(raw.get("changelog"), list):
        for entry in raw["changelog"][:20]:
            if not isinstance(entry, dict):
                continue
            try:
                erev = int(entry.get("revision", 0) or 0)
            except (TypeError, ValueError):
                continue
            edate = str(entry.get("date") or "").strip()[:32]
            raw_changes = entry.get("changes")
            changes: list[str] = []
            if isinstance(raw_changes, list):
                for ch in raw_changes[:20]:
                    cs = str(ch or "").strip()[:160]
                    if cs:
                        changes.append(cs)
            if erev >= 0 and changes:
                clean_changelog.append({"revision": erev, "date": edate, "changes": changes})

    clean_feedback_url = _safe_https_url(raw.get("feedback_url")) if "feedback_url" in raw else ""

    return {
        "schema": 1,
        "revision": rev,
        "updated_at": str(raw.get("updated_at") or "")[:32],
        "changelog": clean_changelog,
        "feedback_url": clean_feedback_url,
        "runners": clean_runners,
        "process_names_add": clean_procs,
        "ps5_title_ids_add": clean_tids,
        "place_aliases": clean_aliases,
        "places_add": clean_places,
        "vehicles_patch": clean_vehicles,
        "radio_tracks_patch": clean_radio,
    }


def _read_hotfix_cache() -> dict[str, Any]:
    try:
        if HOTFIX_CACHE_PATH.is_file():
            d = json.loads(HOTFIX_CACHE_PATH.read_text(encoding="utf-8"))
            if isinstance(d, dict):
                return d
    except Exception:
        pass
    return {}


def _write_hotfix_cache(state: dict[str, Any]) -> None:
    try:
        HOTFIX_CACHE_PATH.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    except OSError:
        pass


def read_cached_hotfix() -> Optional[dict[str, Any]]:
    st = _read_hotfix_cache()
    return _sanitize_hotfix(st.get("data"))


def fetch_data_hotfix(timeout: float = 5.0, force: bool = False) -> Optional[dict[str, Any]]:
    """Fetch and cache data-only hotfix.json from GitHub. Returns sanitized hotfix or None on error."""
    st = _read_hotfix_cache()
    now = int(time.time())
    if not force and (now - int(st.get("checked_at", 0) or 0)) < HOTFIX_CHECK_INTERVAL_SEC:
        return _sanitize_hotfix(st.get("data"))

    headers = {
        "User-Agent": f"GTA-VI-Rich-Presence/{APP_VERSION}",
        "Accept": "application/json",
    }
    etag = str(st.get("etag") or "").strip()
    if etag and not force:
        headers["If-None-Match"] = etag

    req = urllib.request.Request(HOTFIX_URL, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw_bytes = resp.read(HOTFIX_MAX_BYTES + 1)
            if len(raw_bytes) > HOTFIX_MAX_BYTES:
                return _sanitize_hotfix(st.get("data"))
            parsed = json.loads(raw_bytes.decode("utf-8-sig"))
            new_etag = str(resp.headers.get("ETag") or "").strip()
    except urllib.error.HTTPError as exc:
        if exc.code == 304:
            st["checked_at"] = now
            _write_hotfix_cache(st)
            return _sanitize_hotfix(st.get("data"))
        return _sanitize_hotfix(st.get("data"))
    except Exception:
        return _sanitize_hotfix(st.get("data"))

    clean = _sanitize_hotfix(parsed)
    if clean is None:
        return _sanitize_hotfix(st.get("data"))

    st["checked_at"] = now
    st["etag"] = new_etag
    st["data"] = clean
    _write_hotfix_cache(st)
    return clean


_HOTFIX_APPLIED_RUNNER_VALUES: dict[tuple[str, str], str] = {}
_HOTFIX_APPLIED_FEEDBACK_URL: Optional[str] = None


def apply_data_hotfix(
    hotfix: Optional[dict[str, Any]],
    cfg: dict[str, Any],
    places: list[tuple[str, int, float, float, float]],
    vehicles: dict[str, tuple[str, str]],
    radio_tracks: tuple[list[tuple[str, str, float]], dict[int, int]],
) -> int:
    """
    Merge validated data-only hotfix into live in-memory tables & config defaults.
    Respects user-customized runner URLs (only updates built-in defaults or adds new runners).
    Returns the applied hotfix revision (0 if none).
    """
    if not hotfix:
        return 0
    global _HOTFIX_APPLIED_FEEDBACK_URL
    rev = int(hotfix.get("revision", 0) or 0)

    # 0. Optional feedback relay URL (never overwrites user-customized feedback_url)
    hf_fb_url = str(hotfix.get("feedback_url") or "").strip()
    if hf_fb_url.startswith("https://"):
        cur_fb = str(cfg.get("feedback_url") or "").strip()
        def_fb = str(DEFAULT_CONFIG.get("feedback_url") or "").strip()
        if (
            not cur_fb
            or cur_fb == def_fb
            or (cur_fb.startswith("https://gta6-rpc-feedback.") and cur_fb.endswith(".workers.dev/report"))
            or (_HOTFIX_APPLIED_FEEDBACK_URL is not None and cur_fb == _HOTFIX_APPLIED_FEEDBACK_URL)
        ):
            cfg["feedback_url"] = hf_fb_url
            _HOTFIX_APPLIED_FEEDBACK_URL = hf_fb_url

    # 1. Runner links / icons / labels (never overwrite user-customized button_url)
    runners_dst = cfg.setdefault("runners", {})
    default_runners = DEFAULT_CONFIG.get("runners") or {}
    for rk, patch in (hotfix.get("runners") or {}).items():
        if not isinstance(patch, dict):
            continue
        cur = runners_dst.get(rk)
        if not isinstance(cur, dict):
            runners_dst[rk] = dict(patch)
            for field in ("name", "button_label", "button_url", "image", "fallback_image"):
                if field in patch:
                    _HOTFIX_APPLIED_RUNNER_VALUES[(rk, field)] = str(patch[field])
        else:
            def_r = default_runners.get(rk) if isinstance(default_runners.get(rk), dict) else {}
            for field in ("name", "button_label", "button_url", "image", "fallback_image"):
                if field not in patch:
                    continue
                cur_v = str(cur.get(field) or "")
                def_v = str(def_r.get(field) or "")
                prev_hf = _HOTFIX_APPLIED_RUNNER_VALUES.get((rk, field))
                # Apply if field matches built-in default, a previous hotfix value, or is blank
                if not cur_v or cur_v == def_v or (prev_hf is not None and cur_v == prev_hf) or (
                    field == "button_url" and rk == "larp" and "larpcity" in cur_v
                ):
                    cur[field] = patch[field]
                    _HOTFIX_APPLIED_RUNNER_VALUES[(rk, field)] = str(patch[field])

    # 2. Additional runner process names
    procs = cfg.setdefault("process_names", [])
    if isinstance(procs, list):
        existing_low = {str(p).lower() for p in procs}
        for pn in hotfix.get("process_names_add") or []:
            if pn.lower() not in existing_low and _extract_basename(str(pn)) not in _NON_GAME_LAUNCHER_EXES:
                procs.append(pn)
                existing_low.add(pn.lower())

    # 3. Additional PS5 Title IDs
    ps5_c = cfg.setdefault("ps5", dict(DEFAULT_CONFIG["ps5"]))
    tids = ps5_c.setdefault("title_ids", ["PPSA38500"])
    if isinstance(tids, list):
        existing_tids = {str(t).upper() for t in tids}
        for tid in hotfix.get("ps5_title_ids_add") or []:
            if tid not in existing_tids:
                tids.append(tid)
                existing_tids.add(tid)

    # 4. Place name aliases & new landmarks
    for k, v in (hotfix.get("place_aliases") or {}).items():
        PLACE_NAME_ALIASES[k] = v
    existing_places = {(p[0], round(p[2], 1), round(p[3], 1)) for p in places}
    for item in hotfix.get("places_add") or []:
        key = (item[0], round(float(item[2]), 1), round(float(item[3]), 1))
        if key not in existing_places:
            places.append((str(item[0]), int(item[1]), float(item[2]), float(item[3]), float(item[4])))
            existing_places.add(key)

    # 5. Vehicle names
    for vh, val in (hotfix.get("vehicles_patch") or {}).items():
        vk = str(vh).upper()
        prev_real = ""
        prev = vehicles.get(vk)
        if isinstance(prev, (tuple, list)) and len(prev) >= 3 and prev[2]:
            prev_real = str(prev[2])
        new_real = str(val[2]).strip() if len(val) >= 3 and val[2] else prev_real
        vehicles[vk] = (str(val[0]), str(val[1]), new_real)

    # 6. Radio track metadata
    tracks_list, hash_map = radio_tracks
    for hk_str, val in (hotfix.get("radio_tracks_patch") or {}).items():
        try:
            hk = int(hk_str)
        except ValueError:
            continue
        idx = len(tracks_list)
        tracks_list.append((str(val[0]), str(val[1]), float(val[2])))
        hash_map[hk] = idx

    return rev


def start_background_hotfix_sync(
    cfg: dict[str, Any],
    on_updated: Optional[Any] = None,
    verbose: bool = False,
) -> None:
    if not cfg.get("auto_hotfixes", True):
        return

    def _worker() -> None:
        prev = read_cached_hotfix()
        prev_rev = int(prev.get("revision", 0)) if prev else 0
        latest = fetch_data_hotfix(timeout=5.0, force=False)
        if latest and int(latest.get("revision", 0)) != prev_rev:
            if verbose:
                print(f"[hotfix] Applied data hotfix rev {latest['revision']} ({latest.get('updated_at', '')})")
            if callable(on_updated):
                on_updated(latest)

    threading.Thread(target=_worker, name="gta6-rpc-hotfix-sync", daemon=True).start()


def run_hotfix_sync_cli() -> int:
    print(f"GTA VI Discord Rich Presence v{APP_VERSION}")
    print(f"Syncing data-only hotfix from {HOTFIX_URL}...")
    hf = fetch_data_hotfix(timeout=8.0, force=True)
    if hf is None:
        print("[error] Could not fetch hotfix.json (offline or invalid).", file=sys.stderr)
        return 1
    print(
        f"[ok] Synced hotfix rev {hf['revision']} (updated {hf.get('updated_at') or 'n/a'}): "
        f"runners={len(hf['runners'])}, procs=+{len(hf['process_names_add'])}, "
        f"places=+{len(hf['places_add'])}, aliases={len(hf['place_aliases'])}, "
        f"vehicles={len(hf['vehicles_patch'])}, radio={len(hf['radio_tracks_patch'])}"
    )
    cl = hf.get("changelog") or []
    if cl:
        print("Latest hotfix notes:")
        for entry in cl[:3]:
            hdr = f"  rev {entry['revision']}" + (f" ({entry['date']})" if entry.get("date") else "")
            print(hdr + ":")
            for line in entry.get("changes") or []:
                print(f"    - {line}")
    return 0


# ---------------------------------------------------------------------------
# Linux systemd user autostart helper
# ---------------------------------------------------------------------------


def install_autostart(config_path: Path) -> None:
    if not sys.platform.startswith("linux"):
        print("--install-autostart is Linux-only (on Windows, add a shortcut to shell:startup).")
        return
    service_dir = Path.home() / ".config" / "systemd" / "user"
    service_dir.mkdir(parents=True, exist_ok=True)
    service_file = service_dir / "gta6-discord-rpc.service"
    py = sys.executable
    script = Path(__file__).resolve()
    unit = (
        "[Unit]\n"
        "Description=GTA VI Discord Rich Presence Bridge (Equibop/Vesktop/Discord)\n"
        "After=graphical-session.target\n\n"
        "[Service]\n"
        f'ExecStart="{py}" "{script}" --config-file "{config_path}"\n'
        "Restart=on-failure\n"
        "RestartSec=5\n\n"
        "[Install]\n"
        "WantedBy=default.target\n"
    )
    service_file.write_text(unit, encoding="utf-8")
    subprocess.run(
        [
            "systemctl",
            "--user",
            "import-environment",
            "DISPLAY",
            "WAYLAND_DISPLAY",
            "XDG_CURRENT_DESKTOP",
            "XDG_SESSION_TYPE",
            "DBUS_SESSION_BUS_ADDRESS",
        ],
        check=False,
    )
    subprocess.run(["systemctl", "--user", "daemon-reload"], check=False)
    subprocess.run(["systemctl", "--user", "enable", "--now", "gta6-discord-rpc.service"], check=False)
    subprocess.run(["systemctl", "--user", "restart", "gta6-discord-rpc.service"], check=False)
    # Install Linux desktop app entry for 1-click Web Dashboard launch
    apps_dir = Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share")) / "applications"
    apps_dir.mkdir(parents=True, exist_ok=True)
    desktop_file = apps_dir / "gta6-discord-rpc-dashboard.desktop"
    icon_path = ""
    for icand in (
        script.parent / "assets" / "discord_rpc_logo.png",
        script.parent / "scripts" / "discord_rpc_logo.png",
        script.parent / "discord_rpc_logo.png",
    ):
        if icand.is_file():
            icon_path = str(icand)
            break
    desktop_entry = (
        "[Desktop Entry]\n"
        "Type=Application\n"
        "Name=GTA VI RPC Dashboard\n"
        "Comment=Live settings, Custom Image Studio & diagnostics for GTA VI Rich Presence\n"
        f'Exec="{py}" "{script}" --dashboard --config-file "{config_path}"\n'
        f"Icon={icon_path}\n"
        "Terminal=false\n"
        "Categories=Game;Utility;\n"
    )
    try:
        desktop_file.write_text(desktop_entry, encoding="utf-8")
    except OSError:
        pass
    print(f"Installed and started {service_file}")
    print(f"Installed app launcher {desktop_file}")
    print("Check status with: systemctl --user status gta6-discord-rpc.service")


def uninstall_autostart() -> None:
    if not sys.platform.startswith("linux"):
        return
    service_file = Path.home() / ".config" / "systemd" / "user" / "gta6-discord-rpc.service"
    subprocess.run(["systemctl", "--user", "disable", "--now", "gta6-discord-rpc.service"], check=False)
    if service_file.exists():
        service_file.unlink()
    apps_dir = Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share")) / "applications"
    desktop_file = apps_dir / "gta6-discord-rpc-dashboard.desktop"
    if desktop_file.exists():
        try:
            desktop_file.unlink()
        except OSError:
            pass
    subprocess.run(["systemctl", "--user", "daemon-reload"], check=False)
    print("Removed gta6-discord-rpc.service")


# ---------------------------------------------------------------------------
# Single-instance guard (prevents two bridges fighting over Discord RPC)
# ---------------------------------------------------------------------------


class SingleInstanceLock:
    """OS-enforced single-instance lock (Windows named mutex / Linux flock)."""

    def __init__(self) -> None:
        self._handle: Any = None

    def acquire(self) -> bool:
        if sys.platform == "win32":
            try:
                import ctypes
                from ctypes import wintypes

                ERROR_ALREADY_EXISTS = 183
                kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
                kernel32.CreateMutexW.restype = wintypes.HANDLE
                kernel32.CreateMutexW.argtypes = [ctypes.c_void_p, wintypes.BOOL, wintypes.LPCWSTR]
                handle = kernel32.CreateMutexW(None, False, "Local\\GTA6_Discord_RPC_SingleInstance")
                if not handle:
                    return True  # fail-open if OS refuses mutex
                if ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
                    kernel32.CloseHandle(handle)
                    return False
                self._handle = handle
                return True
            except Exception:
                return True
        if sys.platform.startswith("linux"):
            try:
                import fcntl

                base = Path(os.environ.get("XDG_RUNTIME_DIR") or "/tmp")
                lock_path = base / f"gta6-discord-rpc-{os.getuid()}.lock"
                fp = lock_path.open("a+", encoding="utf-8")
                try:
                    fcntl.flock(fp.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    fp.close()
                    return False
                fp.seek(0)
                fp.truncate()
                fp.write(f"{os.getpid()}\n")
                fp.flush()
                self._handle = fp
                return True
            except Exception:
                return True
        return True

    def release(self) -> None:
        if self._handle is None:
            return
        try:
            if sys.platform == "win32":
                import ctypes
                ctypes.windll.kernel32.CloseHandle(self._handle)
            else:
                self._handle.close()
        except Exception:
            pass
        self._handle = None


def run_status_diagnostics(
    config_path: Path,
    ps5_override: Optional[dict[str, Any]] = None,
    relay_override: Optional[dict[str, Any]] = None,
) -> int:
    print(f"=== GTA VI Discord Rich Presence v{APP_VERSION} Diagnostics ===")
    print(f"Platform    : {platform.platform()}")
    print(f"Config path : {config_path} (exists={config_path.is_file()})")
    if config_path.is_file():
        try:
            raw_bytes = config_path.read_bytes()
            has_bom = raw_bytes.startswith(b"\xef\xbb\xbf")
            json.loads(raw_bytes.decode("utf-8-sig"))
            print(f"Config JSON : OK (utf8_bom={has_bom})")
        except Exception as exc:
            print(f"Config JSON : ERROR ({exc})")
    cfg = load_config(config_path)
    if ps5_override:
        cfg["ps5"] = deep_merge(cfg.get("ps5", DEFAULT_CONFIG["ps5"]), ps5_override)
    if relay_override:
        cfg["lan_relay"] = deep_merge(cfg.get("lan_relay", DEFAULT_CONFIG["lan_relay"]), relay_override)
    _set_last_aux_processes(set())
    game_up, proc_start, runner_dirs, detected_runner = find_running_game(
        cfg.get("process_names", DEFAULT_CONFIG["process_names"]),
        ps5_title_ids=(cfg.get("ps5") or {}).get("title_ids"),
    )
    aux_procs = get_last_aux_processes()
    hosting_sixm = any(p.startswith("sixm-server") for p in aux_procs)
    vise_path = detect_vise_json(cfg["paths"].get("vise_json", "auto"), runner_dirs)
    vise_fallback_up = False
    if not game_up and _check_vise_active_fallback(vise_path):
        game_up = True
        vise_fallback_up = True
    if not detected_runner:
        detected_runner = infer_runner_id(set(), runner_dirs, vise_path)
    print(f"Game running: {game_up} (start_epoch={proc_start}, runner={detected_runner}, vise_fallback={vise_fallback_up}, runner_dirs={[str(d) for d in runner_dirs]})")
    _, _, coroq_discord_on = _read_script_hook_host_settings(runner_dirs=runner_dirs)
    if coroq_discord_on is True:
        print("  [tip] Coroq's built-in Discord presence appears to be enabled; turn it off in Coroq Settings so it does not override GTA VI Rich Presence.")
    _, _, tequila_discord_on = _read_vodka_family_launcher_configs()
    if tequila_discord_on is True:
        print("  [tip] Tequila's built-in Discord Rich Presence is enabled; turn it off in Tequila -> Settings -> Game & Paths -> Discord Rich Presence so it does not conflict.")
    _, americas_discord_on, _ = _read_americas_launcher_config()
    if americas_discord_on is True:
        print("  [tip] Americas Launcher's built-in Discord Rich Presence is enabled; turn it off in Americas Launcher Settings so it does not conflict.")
    print(f"VISE JSON   : {vise_path} (exists={bool(vise_path and vise_path.is_file())})")
    for health_tip in _inspect_vise_install_health(vise_path):
        print(f"  [tip] {health_tip}")
    if vise_path and vise_path.is_file():
        try:
            age = time.time() - vise_path.stat().st_mtime
        except OSError:
            age = -1.0
        vise_live, vise_overrides = read_vise_state(vise_path)
        print(f"  file age  : {age:.1f}s (stale if >30s)")
        if isinstance(vise_live, dict):
            bundle_ver = read_vise_bundle_version(vise_path)
            luau_ver = str(vise_live.get("vise_luau_version") or "").strip()
            abi_ver = str(vise_live.get("vise_abi") or "").strip()
            v_plat = str(vise_live.get("vise_platform") or "").strip()
            avg_ms = vise_live.get("script_avg_ms")
            max_ms = vise_live.get("script_max_ms")
            mem_kb = vise_live.get("script_mem_kb")
            sp_cur = vise_live.get("script_sprites")
            sp_peak = vise_live.get("script_sprites_peak")
            sp_cap = vise_live.get("script_sprites_cap")
            if bundle_ver or luau_ver or (isinstance(avg_ms, (int, float)) and avg_ms >= 0) or (isinstance(sp_peak, (int, float)) and sp_peak >= 0):
                ver_txt = f"v{bundle_ver}" if bundle_ver else "installed"
                meta_bits: list[str] = []
                if v_plat:
                    meta_bits.append(v_plat)
                if luau_ver:
                    meta_bits.append(f"Luau {luau_ver}")
                if abi_ver:
                    meta_bits.append(f"ABI {abi_ver}")
                if meta_bits:
                    ver_txt += f" ({', '.join(meta_bits)})"
                perf_bits: list[str] = []
                if isinstance(avg_ms, (int, float)) and avg_ms >= 0:
                    perf_bits.append(f"avg={avg_ms:.2f}ms")
                if isinstance(max_ms, (int, float)) and max_ms >= 0:
                    perf_bits.append(f"max={max_ms:.2f}ms")
                if isinstance(mem_kb, (int, float)) and mem_kb >= 0:
                    perf_bits.append(f"mem={int(mem_kb)}KB")
                if isinstance(sp_peak, (int, float)) and sp_peak >= 0:
                    cap_i = int(sp_cap) if isinstance(sp_cap, (int, float)) and sp_cap > 0 else 400
                    cur_i = int(sp_cur) if isinstance(sp_cur, (int, float)) and sp_cur >= 0 else 0
                    perf_bits.append(f"sprites={cur_i}/{cap_i} (peak {int(sp_peak)})")
                perf_txt = f" | discord_rpc tick {', '.join(perf_bits)}" if perf_bits else ""
                print(f"  VISE info : {ver_txt}{perf_txt}")
                if isinstance(sp_peak, (int, float)) and sp_peak >= 360:
                    cap_i = int(sp_cap) if isinstance(sp_cap, (int, float)) and sp_cap > 0 else 400
                    print(f"  [tip] Process-wide script sprites reached {int(sp_peak)}/{cap_i} (GTA VI's shared 400-sprite cap); disable unused HUD mods if sprites clip.")
        print(f"  live state: {vise_live}")
        print(f"  overrides : {len(vise_overrides)} keys (prefer_ingame={cfg.get('prefer_ingame_menu_toggles', True)})")
    else:
        vise_live, vise_overrides = None, {}
    ps5_cfg = cfg.get("ps5") or {}
    if ps5_cfg.get("enabled") and str(ps5_cfg.get("ip") or "").strip():
        print(f"PS5 Beta    : Probing {ps5_cfg['ip']} (etaHEN:{ps5_cfg.get('etahen_port', 8000)}, FTP:{ps5_cfg.get('ftp_port', 1337)})...")
        probe = PS5Bridge(ps5_cfg, verbose=False)
        probe.start()
        time.sleep(2.5)
        ps5_up, ps5_live, ps5_runner = probe.get_state()
        info = probe.status_summary()
        probe.stop()
        print(f"  etaHEN    : connected={info['etahen_connected']}, title_id={info['etahen_title_id'] or '(none)'}")
        print(f"  FTP       : port={info['ftp_port']}, path={info['ftp_path']}, seq={info['latest_seq']}")
        if info["last_error"]:
            print(f"  last err  : {info['last_error']}")
        if ps5_up and not game_up:
            game_up = True
            vise_live = ps5_live
            detected_runner = ps5_runner
    else:
        print("PS5 Beta    : disabled (enable via --ps5 <PS5_IP> or --config [Z])")
    cached_hf = read_cached_hotfix() if cfg.get("auto_hotfixes", True) else None
    if cfg.get("auto_hotfixes", True):
        if cached_hf:
            print(f"Data hotfix : enabled (cached rev={cached_hf['revision']}, updated={cached_hf.get('updated_at') or 'n/a'})")
            cl = cached_hf.get("changelog") or []
            if cl and cl[0].get("changes"):
                print(f"  latest    : {cl[0]['changes'][0]}")
        else:
            print("Data hotfix : enabled (no cached hotfix yet; run --sync-hotfix to fetch now)")
    else:
        print("Data hotfix : disabled (enable via --config [H])")
    save_dirs = detect_larp_data_dirs(cfg["paths"].get("larp_data_dir", "auto"), vise_path, runner_dirs)
    save_info = read_latest_save_info(save_dirs)
    print(f"Save dirs   : {[str(d) for d in save_dirs]} (mission={save_info.get('mission')}, pct={save_info.get('completion_pct')})")
    play_log = detect_play_log(cfg["paths"].get("play_log", "auto"), vise_path, runner_dirs)
    print(f"play.log    : {play_log} (exists={bool(play_log and play_log.is_file())})")
    rcl_dll = detect_real_car_logos_mod(runner_dirs, vise_path, use_cache=False)
    cr_dir = detect_custom_radio_dir(runner_dirs, vise_path, use_cache=False)
    print(f"Car Logos   : {f'DETECTED ({rcl_dll})' if rcl_dll else 'Not detected'}")
    print(f"Custom Radio: {f'DETECTED ({cr_dir})' if cr_dir else 'Not detected'}")
    display_cfg = dict(cfg["display"])
    if cfg.get("prefer_ingame_menu_toggles", True) and vise_overrides:
        display_cfg.update(vise_overrides)
    detected_mods = (
        detect_detected_mods(runner_dirs, vise_path, matched_procs=aux_procs, use_cache=False, display_cfg=display_cfg)
        if bool(display_cfg.get("detect_mods", True))
        else []
    )
    if not bool(display_cfg.get("detect_mods", True)):
        print("Mods        : disabled (display.detect_mods=false)")
    else:
        print(f"Mods        : {', '.join(detected_mods) if detected_mods else 'None'}")
    if hosting_sixm:
        print("SixM Server : DETECTED (dedicated server process active)")
    lr_st = _lan_relay_status_from_cfg(cfg)
    print(
        f"LAN Relay   : mode={lr_st['mode']} (port={lr_st['port']}, target_port={lr_st['target_port']}, "
        f"pin={'set' if lr_st['has_pin'] else 'unset'}, target={'set' if lr_st['has_target'] else 'auto/unset'})"
    )
    app_id = OFFICIAL_GTA6_APP_ID if display_cfg.get("use_official_app_id") else str(cfg.get("application_id", "")).strip()
    mode_tag = "official GTA VI entry" if display_cfg.get("use_official_app_id") else "custom app"
    ipc = DiscordIPC(app_id, cfg["paths"].get("ipc_socket", "auto"))
    if ipc.connect():
        print(f"Discord IPC : CONNECTED ({ipc.connected_path}, app={app_id} [{mode_tag}])")
        ipc.close()
    else:
        print(f"Discord IPC : NOT CONNECTED (app={app_id} [{mode_tag}]; is Discord/Equibop/Vesktop open with arRPC enabled?)")
    places = load_places(SCRIPT_DIR / "places.json")
    radio_tracks = load_radio_tracks(SCRIPT_DIR / "radio_tracks.json")
    vehicles = load_vehicles(SCRIPT_DIR / "vehicles.json")
    map_regions = load_map_regions(SCRIPT_DIR / "map_regions.json")
    status_cr = CustomRadioCompanion(enable_os_media=False)
    status_cr.set_radio_dir(cr_dir)
    act = build_activity(
        display_cfg,
        cfg["assets"],
        vise_live,
        save_info,
        None,
        int(time.time()),
        places,
        cfg.get("buttons"),
        vise_installed=is_vise_installed(vise_path),
        session_age_s=999.0,
        radio_tracks=radio_tracks,
        vehicles=vehicles,
        map_regions=map_regions,
        detected_runner=detected_runner,
        runners_cfg=cfg.get("runners"),
        custom_images=cfg.get("custom_images"),
        real_car_logos_installed=bool(rcl_dll),
        custom_radio=status_cr,
        detected_mods=detected_mods,
        hosting_sixm_server=hosting_sixm,
    )
    print(f"Preview RPC : {json.dumps(act)}")
    return 0


# ---------------------------------------------------------------------------
# Windows installer / background lifecycle helpers (zero PowerShell / VBS / taskkill)
# ---------------------------------------------------------------------------


def _detach_own_console() -> None:
    if sys.platform != "win32":
        return
    import ctypes
    from ctypes import wintypes

    k32 = ctypes.windll.kernel32
    if not k32.GetConsoleWindow():
        return
    pids = (wintypes.DWORD * 2)()
    if k32.GetConsoleProcessList(pids, 2) == 1:
        k32.FreeConsole()


def _windows_install_dir() -> Path:
    local = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    return Path(local) / "GTA6-Discord-RPC"


def _windows_startup_dir() -> Path:
    appdata = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
    return Path(appdata) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"


def _create_windows_shortcut(
    lnk_path: Path,
    target: str,
    arguments: str,
    workdir: Path,
    show_cmd: int = 7,
) -> None:
    import ctypes
    from ctypes import wintypes

    class GUID(ctypes.Structure):
        _fields_ = [
            ("Data1", wintypes.DWORD),
            ("Data2", wintypes.WORD),
            ("Data3", wintypes.WORD),
            ("Data4", ctypes.c_ubyte * 8),
        ]

        @classmethod
        def from_str(cls, value: str) -> "GUID":
            parsed = uuid.UUID(value)
            return cls(
                parsed.time_low,
                parsed.time_mid,
                parsed.time_hi_version,
                (ctypes.c_ubyte * 8)(*parsed.bytes[8:]),
            )

    def vcall(ptr: ctypes.c_void_p, idx: int, restype: Any, argtypes: list[Any], *call_args: Any) -> Any:
        vtable = ctypes.cast(
            ctypes.cast(ptr, ctypes.POINTER(ctypes.c_void_p)).contents,
            ctypes.POINTER(ctypes.c_void_p),
        )
        fn = ctypes.WINFUNCTYPE(restype, ctypes.c_void_p, *argtypes)(vtable[idx])
        return fn(ptr, *call_args)

    ole32 = ctypes.windll.ole32
    ole32.CoInitialize(None)
    psl = ctypes.c_void_p()
    ppf = ctypes.c_void_p()
    try:
        clsid_sl = GUID.from_str("{00021401-0000-0000-C000-000000000046}")
        iid_sl = GUID.from_str("{000214F9-0000-0000-C000-000000000046}")
        iid_pf = GUID.from_str("{0000010b-0000-0000-C000-000000000046}")
        if ole32.CoCreateInstance(ctypes.byref(clsid_sl), None, 1, ctypes.byref(iid_sl), ctypes.byref(psl)) != 0:
            raise OSError("CoCreateInstance(IShellLinkW) failed")
        if vcall(psl, 20, ctypes.c_long, [wintypes.LPCWSTR], target) != 0:
            raise OSError("IShellLinkW.SetPath failed")
        if arguments and vcall(psl, 11, ctypes.c_long, [wintypes.LPCWSTR], arguments) != 0:
            raise OSError("IShellLinkW.SetArguments failed")
        if vcall(psl, 9, ctypes.c_long, [wintypes.LPCWSTR], str(workdir)) != 0:
            raise OSError("IShellLinkW.SetWorkingDirectory failed")
        if vcall(psl, 15, ctypes.c_long, [ctypes.c_int], show_cmd) != 0:
            raise OSError("IShellLinkW.SetShowCmd failed")
        if vcall(
            psl,
            0,
            ctypes.c_long,
            [ctypes.POINTER(GUID), ctypes.POINTER(ctypes.c_void_p)],
            ctypes.byref(iid_pf),
            ctypes.byref(ppf),
        ) != 0:
            raise OSError("QueryInterface(IPersistFile) failed")
        lnk_path.parent.mkdir(parents=True, exist_ok=True)
        if vcall(ppf, 6, ctypes.c_long, [wintypes.LPCWSTR, wintypes.BOOL], str(lnk_path), True) != 0:
            raise OSError("IPersistFile.Save failed")
    finally:
        if ppf.value:
            vcall(ppf, 2, wintypes.ULONG, [])
        if psl.value:
            vcall(psl, 2, wintypes.ULONG, [])
        ole32.CoUninitialize()


def _stop_installed_instance(install_dir: Path) -> int:
    stop_file = install_dir / ".stop"
    probe = SingleInstanceLock()
    if probe.acquire():
        probe.release()
        stop_file.unlink(missing_ok=True)
        return 0
    install_dir.mkdir(parents=True, exist_ok=True)
    stop_file.write_text("stop\n", encoding="utf-8")
    stopped = False
    deadline = time.monotonic() + 5.0
    while time.monotonic() < deadline:
        if probe.acquire():
            probe.release()
            stopped = True
            break
        time.sleep(0.25)
    stop_file.unlink(missing_ok=True)
    return 0 if stopped else 1


def _find_pythonw_exe(install_dir: Optional[Path] = None) -> str:
    if install_dir is not None:
        bundled = install_dir / "python" / "pythonw.exe"
        if bundled.is_file():
            return str(bundled)
    exe_dir = Path(sys.executable).resolve().parent
    sibling = exe_dir / "pythonw.exe"
    if sibling.is_file():
        return str(sibling)
    return shutil.which("pythonw") or sys.executable


def _use_legacy_exe(install_dir: Path) -> bool:
    return (install_dir / "gta6_rpc.exe").is_file() and not (install_dir / "python" / "pythonw.exe").is_file()


def _install_windows_startup_shortcut(install_dir: Path, use_exe: bool) -> int:
    if sys.platform != "win32":
        return 1
    startup_dir = _windows_startup_dir()
    startup_lnk = startup_dir / "GTA6-Discord-RPC.lnk"
    target = str(install_dir / "gta6_rpc.exe") if use_exe else _find_pythonw_exe(install_dir)
    lnk_args = "" if use_exe else f'"{install_dir / "gta6_rpc.py"}"'
    _create_windows_shortcut(startup_lnk, target, lnk_args, install_dir, show_cmd=7)
    # Also create a Start Menu Programs shortcut for 1-click Web Dashboard launch
    dash_lnk = startup_dir.parent / "GTA VI RPC Dashboard.lnk"
    dash_args = "--dashboard" if use_exe else f'"{install_dir / "gta6_rpc.py"}" --dashboard'
    try:
        _create_windows_shortcut(dash_lnk, target, dash_args, install_dir, show_cmd=7)
    except OSError:
        pass
    return 0


def _get_vise_scripts_dir(config_path: Path) -> Optional[Path]:
    if not config_path.is_file():
        return None
    try:
        cfg_data = json.loads(config_path.read_text(encoding="utf-8-sig"))
        vj = str(cfg_data.get("paths", {}).get("vise_json", "")).strip()
        if vj and vj != "auto":
            vp = Path(vj).expanduser()
            if not vp.is_absolute():
                return None
            sd = vp.parent.parent
            if sd.is_dir():
                return sd
    except Exception:
        pass
    return None


def _set_vise_json_path(config_path: Path, vise_json: str) -> int:
    if not config_path.is_file():
        return 1
    try:
        cfg_data = json.loads(config_path.read_text(encoding="utf-8-sig"))
        if not isinstance(cfg_data.get("paths"), dict):
            cfg_data["paths"] = {}
        cfg_data["paths"]["vise_json"] = vise_json
        config_path.write_text(json.dumps(cfg_data, indent=2) + "\n", encoding="utf-8")
        return 0
    except Exception:
        return 1


def _start_windows_background(install_dir: Path, use_exe: bool) -> int:
    if sys.platform != "win32":
        return 1
    cmd = [str(install_dir / "gta6_rpc.exe")] if use_exe else [_find_pythonw_exe(install_dir), str(install_dir / "gta6_rpc.py")]
    flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    subprocess.Popen(
        cmd,
        cwd=str(install_dir),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        close_fds=True,
        creationflags=flags,
    )
    return 0


# ---------------------------------------------------------------------------
# Main watcher loop
# ---------------------------------------------------------------------------


def main() -> int:
    parser = argparse.ArgumentParser(description="GTA VI Discord Rich Presence Bridge (VISE + LarpCity)")
    parser.add_argument("--version", action="store_true", help="Print installed version and exit")
    parser.add_argument("--check-update", action="store_true", help="Check GitHub for a newer release and exit")
    parser.add_argument("--update", action="store_true", help="Download, SHA-256 verify, and apply the latest release automatically")
    parser.add_argument("--sync-hotfix", action="store_true", help="Fetch latest data-only hotfix.json (links, runners, locations, radio) and exit")
    parser.add_argument("--status", action="store_true", help="Print full diagnostic status (paths, VISE JSON, IPC) and exit")
    parser.add_argument("--config", action="store_true", help="Open interactive config menu")
    parser.add_argument("--dashboard", action="store_true", help="Open browser Web Dashboard (live settings, Custom Image Studio & diagnostics)")
    parser.add_argument("--custom-images", action="store_true", help="Open browser Custom Image Studio to upload/crop custom Discord RPC art")
    parser.add_argument("--config-file", type=Path, default=DEFAULT_CONFIG_PATH, help="Path to config.json")
    parser.add_argument("--test", action="store_true", help="Send a live test presence to Equibop/Discord for 15s")
    parser.add_argument("--verbose", "-v", action="store_true", help="Log presence updates to stdout")
    parser.add_argument("--install-autostart", action="store_true", help="Install Linux systemd user background service")
    parser.add_argument("--uninstall-autostart", action="store_true", help="Remove Linux systemd user background service")
    parser.add_argument("--stop", action="store_true", help="Stop any running Windows background instance")
    parser.add_argument("--install-startup", action="store_true", help="Create Windows Startup shortcut")
    parser.add_argument("--start", action="store_true", help="Start installed Windows background instance")
    parser.add_argument("--get-vise-dir", action="store_true", help="Print configured VISE scripts directory if present")
    parser.add_argument("--detect-vise-dir", action="store_true", help="Auto-detect VISE scripts directory from runner settings if present")
    parser.add_argument("--list-vise-dirs", action="store_true", help="Print all auto-detected VISE scripts directories (one per line)")
    parser.add_argument("--set-vise-json", default=None, help="Update paths.vise_json in installed config.json")
    parser.add_argument("--ps5", default=None, metavar="IP", help="Enable PS5 Beta LAN Bridge targeting this PS5 IP (etaHEN + Leonida Menu)")
    parser.add_argument("--ps5-ftp-port", type=int, default=None, help="Override PS5 etaHEN FTP port (default: 1337, auto-falls back to 2121)")
    parser.add_argument("--ps5-ftp-path", default=None, help="Override remote FTP path to Leonida SDK storage file (default: auto)")
    parser.add_argument("--relay-mode", choices=["local", "receive", "send"], default=None, help="Override LAN RPC Relay mode (local, receive, or send)")
    parser.add_argument("--relay-pin", default=None, metavar="PIN", help="Override 6-character LAN RPC Relay pairing PIN")
    parser.add_argument("--relay-target", default=None, metavar="IP[:PORT]", help="Target Receiver IP[:PORT] for LAN RPC Relay send mode")
    parser.add_argument("--relay-port", type=int, default=None, help="Override LAN RPC Relay TCP port (default: 47620)")
    args = parser.parse_args()

    ps5_cli_override: dict[str, Any] = {}
    if args.ps5:
        ps5_cli_override["enabled"] = True
        ps5_cli_override["ip"] = args.ps5.strip()
    if args.ps5_ftp_port is not None:
        ps5_cli_override["ftp_port"] = args.ps5_ftp_port
    if args.ps5_ftp_path is not None:
        ps5_cli_override["ftp_path"] = args.ps5_ftp_path.strip()

    relay_cli_override: dict[str, Any] = {}
    if args.relay_mode is not None:
        relay_cli_override["mode"] = args.relay_mode
    if args.relay_pin is not None:
        norm_cli_pin = normalize_pairing_pin(args.relay_pin)
        if not norm_cli_pin:
            print("[error] --relay-pin must be a 6-character alphanumeric PIN (A-Z, 0-9).", file=sys.stderr)
            return 1
        relay_cli_override["pin"] = norm_cli_pin
    if args.relay_target is not None:
        raw_tgt = args.relay_target.strip()
        tgt_ip = ""
        tgt_port: Optional[int] = None
        if raw_tgt.startswith("["):
            end_br = raw_tgt.find("]")
            if end_br <= 1:
                print("[error] Invalid IPv6 --relay-target format.", file=sys.stderr)
                return 1
            tgt_ip = raw_tgt[1:end_br].strip()
            rest = raw_tgt[end_br + 1 :].strip()
            if rest:
                if not rest.startswith(":") or not rest[1:].isdigit():
                    print("[error] Invalid port in --relay-target.", file=sys.stderr)
                    return 1
                tgt_port = int(rest[1:])
        elif raw_tgt.count(":") == 1:
            tgt_ip, p_str = raw_tgt.split(":", 1)
            tgt_ip = tgt_ip.strip()
            if not p_str.strip().isdigit():
                print("[error] Invalid port in --relay-target.", file=sys.stderr)
                return 1
            tgt_port = int(p_str.strip())
        else:
            tgt_ip = raw_tgt
        if not _is_valid_stored_lan_ip(tgt_ip):
            print("[error] --relay-target IP must be a literal private or loopback IPv4/IPv6 address.", file=sys.stderr)
            return 1
        relay_cli_override["target_ip"] = tgt_ip
        if tgt_port is not None:
            if not (1024 <= tgt_port <= 65535):
                print("[error] --relay-target port must be between 1024 and 65535.", file=sys.stderr)
                return 1
            relay_cli_override["target_port"] = tgt_port
    if args.relay_port is not None:
        if not (1024 <= args.relay_port <= 65535):
            print("[error] --relay-port must be between 1024 and 65535.", file=sys.stderr)
            return 1
        relay_cli_override["port"] = args.relay_port
        if "target_port" not in relay_cli_override and (args.relay_mode == "send" or args.relay_target is not None):
            relay_cli_override["target_port"] = args.relay_port

    if args.version:
        print(f"GTA VI Discord Rich Presence v{APP_VERSION}")
        return 0
    if args.check_update:
        return run_update_check_cli(open_browser=False)
    if args.update:
        return run_update_check_cli(open_browser=True, apply_update=True, config_path=args.config_file)
    if args.sync_hotfix:
        return run_hotfix_sync_cli()
    if args.status:
        return run_status_diagnostics(
            args.config_file,
            ps5_override=ps5_cli_override or None,
            relay_override=relay_cli_override or None,
        )
    if args.config:
        run_config_menu(args.config_file)
        return 0
    if args.dashboard:
        return run_custom_image_studio_cli(args.config_file, default_tab="settings")
    if args.custom_images:
        return run_custom_image_studio_cli(args.config_file, default_tab="images")
    if args.install_autostart:
        install_autostart(args.config_file)
        return 0
    if args.uninstall_autostart:
        uninstall_autostart()
        return 0
    if args.stop:
        return _stop_installed_instance(_windows_install_dir())
    if args.get_vise_dir:
        sd = _get_vise_scripts_dir(_windows_install_dir() / "config.json")
        if sd is not None:
            print(sd)
        return 0
    if args.detect_vise_dir:
        sd = _detect_vise_scripts_dir()
        if sd is None:
            cfg_probe = load_config(args.config_file) if args.config_file.is_file() else dict(DEFAULT_CONFIG)
            found_all = _discover_runner_scripts_dirs(args.config_file, cfg_probe)
            if found_all:
                sd = Path(str(found_all[0]["path"]))
        if sd is not None:
            print(sd)
        return 0
    if args.list_vise_dirs:
        probe_cfg_path = args.config_file
        if sys.platform == "win32" and probe_cfg_path == DEFAULT_CONFIG_PATH:
            win_cfg = _windows_install_dir() / "config.json"
            if win_cfg.is_file():
                probe_cfg_path = win_cfg
        cfg_probe = load_config(probe_cfg_path) if probe_cfg_path.is_file() else dict(DEFAULT_CONFIG)
        for item in _discover_runner_scripts_dirs(probe_cfg_path, cfg_probe):
            print(item["path"])
        return 0
    if args.set_vise_json is not None:
        return _set_vise_json_path(_windows_install_dir() / "config.json", args.set_vise_json)
    if args.install_startup:
        install_dir = _windows_install_dir()
        return _install_windows_startup_shortcut(install_dir, _use_legacy_exe(install_dir))
    if args.start:
        install_dir = _windows_install_dir()
        return _start_windows_background(install_dir, _use_legacy_exe(install_dir))

    cfg = load_config(args.config_file)
    if ps5_cli_override:
        cfg["ps5"] = deep_merge(cfg.get("ps5", DEFAULT_CONFIG["ps5"]), ps5_cli_override)
    if relay_cli_override:
        cfg["lan_relay"] = deep_merge(cfg.get("lan_relay", DEFAULT_CONFIG["lan_relay"]), relay_cli_override)
    init_relay_mode = str((cfg.get("lan_relay") or {}).get("mode") or "local").lower()
    app_id = OFFICIAL_GTA6_APP_ID if cfg["display"].get("use_official_app_id") else str(cfg.get("application_id", "")).strip()
    if not app_id and init_relay_mode != "send":
        print(
            f"[error] No Discord application_id set in {args.config_file}.\n"
            f"Run: python3 \"{Path(__file__).name}\" --config\n"
            "See README.md for 30-second steps to create a free Discord Application ID.",
            file=sys.stderr,
        )
        return 1

    ipc = DiscordIPC(app_id or str(DEFAULT_CONFIG["application_id"]), cfg["paths"].get("ipc_socket", "auto"))

    if args.test:
        if not ipc.connect():
            print("[error] Could not connect to Equibop/Vesktop/Discord IPC socket. Is Equibop open with arRPC enabled?", file=sys.stderr)
            return 1
        print(f"[ok] Connected to {ipc.connected_path}")
        vise_path = detect_vise_json(cfg["paths"].get("vise_json", "auto"))
        save_info = read_latest_save_info(detect_larp_data_dirs(cfg["paths"].get("larp_data_dir", "auto"), vise_path))
        places = load_places(SCRIPT_DIR / "places.json")
        radio_tracks = load_radio_tracks(SCRIPT_DIR / "radio_tracks.json")
        vehicles = load_vehicles(SCRIPT_DIR / "vehicles.json")
        map_regions = load_map_regions(SCRIPT_DIR / "map_regions.json")
        sample_live = {
            "online": True,
            "protagonist": "Jason",
            "together": False,
            "in_mission": False,
            "in_vehicle": False,
            "activity": "On Foot",
            "region": "Vice Keys",
            "x": -2351.7,
            "y": -5527.5,
            "z": 7.0,
            "wanted_level": 0,
            "clock_h": 18,
            "clock_m": 45,
            "speed_mph": 0,
            "speed_kph": 0,
        }
        act = build_activity(
            cfg["display"],
            cfg["assets"],
            sample_live,
            save_info,
            "On Foot",
            int(time.time()),
            places,
            cfg.get("buttons"),
            radio_tracks=radio_tracks,
            vehicles=vehicles,
            map_regions=map_regions,
            custom_images=cfg.get("custom_images"),
        )
        ok = ipc.set_activity(act)
        print(f"[ok] Sent test activity (ok={ok}): {json.dumps(act)}")
        print("Check your Equibop/Discord profile! Clearing in 15 seconds (Ctrl+C to clear now)...")
        try:
            time.sleep(15)
        except KeyboardInterrupt:
            pass
        ipc.set_activity(None)
        ipc.close()
        return 0

    instance_lock = SingleInstanceLock()
    if not instance_lock.acquire():
        print("[info] Another GTA VI Discord RPC instance is already running; exiting.")
        return 0

    if not args.verbose:
        _detach_own_console()

    # Clear any stale cooperative stop marker left behind by an earlier install/uninstall
    try:
        (SCRIPT_DIR / ".stop").unlink(missing_ok=True)
    except OSError:
        pass

    running = True
    shutdown_evt = threading.Event()

    def _stop(_sig: int, _frame: Any) -> None:
        nonlocal running
        running = False
        shutdown_evt.set()

    signal.signal(signal.SIGINT, _stop)
    signal.signal(signal.SIGTERM, _stop)

    places = load_places(SCRIPT_DIR / "places.json")
    radio_tracks = load_radio_tracks(SCRIPT_DIR / "radio_tracks.json")
    vehicles = load_vehicles(SCRIPT_DIR / "vehicles.json")
    map_regions = load_map_regions(SCRIPT_DIR / "map_regions.json")
    hotfix_lock = threading.Lock()
    pending_hotfix: list[dict[str, Any]] = []

    def _on_hotfix_updated(new_hf: dict[str, Any]) -> None:
        with hotfix_lock:
            pending_hotfix.append(new_hf)

    if cfg.get("auto_hotfixes", True):
        cached_hf = read_cached_hotfix()
        if cached_hf:
            hf_rev = apply_data_hotfix(cached_hf, cfg, places, vehicles, radio_tracks)
            if args.verbose and hf_rev:
                print(f"[hotfix] Loaded cached data hotfix rev {hf_rev}")
        start_background_hotfix_sync(cfg, on_updated=_on_hotfix_updated, verbose=args.verbose)
    track_clock: dict[str, Any] = {}
    custom_radio_companion = CustomRadioCompanion(enable_os_media=True)
    active_player_heartbeat = _ActivePlayerHeartbeat()
    idle_since_mono: Optional[float] = None
    init_vise = detect_vise_json(cfg["paths"].get("vise_json", "auto"))
    _, init_vise_overrides = read_vise_state(init_vise)
    play_log_tailer = PlayLogTailer(detect_play_log(cfg["paths"].get("play_log", "auto"), init_vise))
    start_background_update_check(cfg, verbose=args.verbose, vise_overrides=init_vise_overrides)
    session_start: Optional[int] = None
    session_vise_min_mtime: Optional[float] = None
    saw_idle_before_launch: bool = False
    last_payload_json: Optional[str] = None
    last_activity_type: Optional[int] = None
    last_sent_at: float = 0.0
    cooldown_until: float = 0.0
    save_info_cache: dict[str, Any] = {}
    last_save_scan_at: float = 0.0
    last_save_write_count: str = ""
    SAVE_SCAN_INTERVAL_SEC: float = 15.0
    missed_game_polls: int = 0
    CLOSE_GRACE_POLLS = 3
    cached_vise_path: Optional[Path] = init_vise
    cached_vise_existed: bool = bool(init_vise and init_vise.is_file())
    cached_vise_dirs: tuple[str, ...] = ()
    cached_vise_at: float = time.monotonic()
    VISE_PATH_CACHE_SEC: float = 10.0
    last_synced_update_hint: Optional[tuple[Optional[Path], str]] = None
    last_update_check_req: Optional[int] = None
    last_feedback_req: Optional[int] = None
    last_custom_img_req: Optional[int] = None
    last_non_phone_card: tuple[str, str] = ("", "")
    warned_runner_rpc_conflict: set[str] = set()
    studio_override_lock = threading.Lock()
    studio_override_state: dict[str, Any] = {
        "large_base": None,
        "char_base": None,
        "display_overrides": {},
        "last_vise_overrides": {},
        "force_refresh": False,
        "last_vise_icon": None,
        "last_vise_cstyle": None,
        "last_l1": "Driving a Banshee in Vice City",
        "last_l2": "Chapter 1 • ★★ Wanted",
        "live_ctx": {
            "discord_connected": False,
            "discord_path": "",
            "discord_user": None,
            "game_running": False,
            "detected_runner": "",
            "vise_installed": False,
            "vise_version": "",
            "vise_online": False,
            "sprite_budget": "",
            "real_car_logos": False,
            "custom_radio": False,
            "detected_mods": [],
            "lan_relay": _lan_relay_status_from_cfg(cfg),
            "tequila_conflict": False,
            "coroq_conflict": False,
            "americas_conflict": False,
            "rpc_mode": "Playing",
            "rpc_title": "Grand Theft Auto VI",
            "rpc_line1": "",
            "rpc_line2": "",
            "protagonist": "Jason",
            "together": False,
            "region": "",
            "place": "",
            "vehicle": "",
            "radio_station": "",
            "radio_song": "",
            "elapsed_s": 0,
        },
    }

    def _on_custom_image_applied(slot: str, url: str) -> None:
        with studio_override_lock:
            if url:
                if slot == "large":
                    studio_override_state["large_base"] = studio_override_state.get("last_vise_icon")
                else:
                    studio_override_state["char_base"] = studio_override_state.get("last_vise_cstyle")
            else:
                if slot == "large":
                    studio_override_state["large_base"] = None
            studio_override_state["force_refresh"] = True

    def _on_dashboard_display_changed(applied: dict[str, Any]) -> None:
        with studio_override_lock:
            last_vo = studio_override_state.get("last_vise_overrides") or {}
            d_ov = studio_override_state.setdefault("display_overrides", {})
            for k, v in applied.items():
                if k in _DASHBOARD_BOOL_KEYS or k in _DASHBOARD_INT_RANGES:
                    d_ov[k] = (v, last_vo.get(k))
            studio_override_state["force_refresh"] = True

    def _get_live_preview_lines() -> tuple[str, str]:
        with studio_override_lock:
            return str(studio_override_state["last_l1"]), str(studio_override_state["last_l2"])

    force_config_reload = False

    def _on_dashboard_action(act_name: str, payload: dict[str, Any]) -> None:
        nonlocal cached_vise_path, cached_vise_existed, cached_vise_at, running, force_config_reload
        if act_name == "runner_switched" and isinstance(payload.get("vise_path"), Path):
            cached_vise_path = payload["vise_path"]
            cached_vise_existed = bool(cached_vise_path.is_file())
            cached_vise_at = time.monotonic()
        elif act_name == "advanced_updated":
            with studio_override_lock:
                force_config_reload = True
                studio_override_state["force_refresh"] = True
        elif act_name == "self_update_restart":
            running = False
            shutdown_evt.set()

    idle_ipc_probe_lock = threading.Lock()
    idle_ipc_probe_cache: dict[str, Any] = {"at": 0.0, "ok": False, "path": "", "user": None}

    def _get_live_dashboard_status(force: bool = False) -> dict[str, Any]:
        with studio_override_lock:
            ctx_copy = dict(studio_override_state["live_ctx"])
        if cached_vise_path is not None:
            ctx_copy["vise_path"] = str(cached_vise_path)
            if not ctx_copy.get("game_running"):
                ctx_copy["vise_installed"] = is_vise_installed(cached_vise_path)
                if not ctx_copy.get("vise_version"):
                    ctx_copy["vise_version"] = read_vise_bundle_version(cached_vise_path) or ""
        if not ctx_copy.get("game_running") and not ctx_copy.get("discord_connected"):
            now_m = time.monotonic()
            with idle_ipc_probe_lock:
                if force or (now_m - float(idle_ipc_probe_cache["at"])) >= 8.0:
                    ok_p, path_p, user_p = _probe_discord_ipc_once(cfg)
                    idle_ipc_probe_cache["at"] = time.monotonic()
                    idle_ipc_probe_cache["ok"] = ok_p
                    idle_ipc_probe_cache["path"] = path_p
                    idle_ipc_probe_cache["user"] = user_p
                ctx_copy["discord_connected"] = bool(idle_ipc_probe_cache["ok"])
                ctx_copy["discord_path"] = str(idle_ipc_probe_cache["path"] or "")
                ctx_copy["discord_user"] = idle_ipc_probe_cache["user"]
                ctx_copy["discord_probed"] = True
        return collect_dashboard_status(args.config_file, cfg, live_ctx=ctx_copy)

    studio_server = CustomImageStudioServer(
        args.config_file,
        lambda: cfg,
        preview_getter=_get_live_preview_lines,
        on_applied=_on_custom_image_applied,
        status_getter=_get_live_dashboard_status,
        on_display_changed=_on_dashboard_display_changed,
        action_handler=_on_dashboard_action,
        vise_path_getter=lambda: cached_vise_path,
        preferred_port=DASHBOARD_PREFERRED_PORT,
        session_file=_dashboard_session_path(args.config_file),
        idle_timeout_sec=0.0,
    )
    try:
        studio_server.ensure_started()
    except Exception as exc:
        _safe_stderr_log(f"[dashboard] Could not pre-start local dashboard listener: {type(exc).__name__}: {exc}")
    config_mtime = args.config_file.stat().st_mtime if args.config_file.exists() else 0.0

    def _resolve_vise_path(r_dirs: list[Path], force: bool = False) -> Optional[Path]:
        nonlocal cached_vise_path, cached_vise_existed, cached_vise_dirs, cached_vise_at
        now_m = time.monotonic()
        dirs_key = tuple(str(d) for d in r_dirs)
        if (
            not force
            and dirs_key == cached_vise_dirs
            and (now_m - cached_vise_at) < VISE_PATH_CACHE_SEC
            and (not cached_vise_existed or (cached_vise_path is not None and cached_vise_path.is_file()))
        ):
            return cached_vise_path
        cached_vise_path = detect_vise_json(cfg["paths"].get("vise_json", "auto"), r_dirs or None)
        cached_vise_existed = bool(cached_vise_path and cached_vise_path.is_file())
        cached_vise_dirs = dirs_key
        cached_vise_at = now_m
        return cached_vise_path

    def _make_ps5_bridge(c: dict[str, Any]) -> Optional[PS5Bridge]:
        pc = c.get("ps5") or {}
        if pc.get("enabled") and str(pc.get("ip") or "").strip():
            b = PS5Bridge(pc, verbose=args.verbose)
            b.start()
            return b
        return None

    ps5_bridge = _make_ps5_bridge(cfg)
    relay_receiver: Optional[LanRelayReceiver] = None
    relay_sender: Optional[LanRelaySender] = None
    last_relay_rx_active: bool = False
    last_relay_tx_payload_json: Optional[str] = None
    last_relay_tx_at: float = 0.0

    def _current_relay_status(c: dict[str, Any]) -> dict[str, Any]:
        if relay_receiver is not None:
            return relay_receiver.status_summary()
        if relay_sender is not None:
            return relay_sender.status_summary()
        return _lan_relay_status_from_cfg(c)

    def _push_ipc_activity(target_act: Optional[dict[str, Any]], eff_id: str) -> None:
        nonlocal last_payload_json, last_activity_type, last_sent_at, cooldown_until
        if eff_id and eff_id != ipc.client_id:
            if ipc.connected:
                ipc.set_activity(None)
            ipc.close()
            ipc.client_id = eff_id
            last_payload_json = None
            last_activity_type = None
            last_sent_at = 0.0
            cooldown_until = 0.0
            if args.verbose:
                print(f"[info] Switched Discord Application ID -> {eff_id}")

        if ipc.connected and not ipc.check_connection():
            last_payload_json = None
            last_activity_type = None
            if args.verbose:
                print("[info] Equibop/Discord disconnected; waiting to reconnect (preserving session timer)")

        if target_act is None:
            if ipc.connected and last_payload_json != "null":
                ipc.set_activity(None)
                last_payload_json = "null"
                last_activity_type = None
                last_sent_at = 0.0
                cooldown_until = 0.0
                if args.verbose:
                    print("[info] RPC paused via config/in-game toggle")
            return

        payload_json = json.dumps(target_act, sort_keys=True)
        if not ipc.connected:
            if ipc.connect():
                last_payload_json = None
                last_activity_type = None
                last_sent_at = 0.0
                cooldown_until = 0.0
                if args.verbose:
                    print(f"[info] Connected to IPC: {ipc.connected_path}")
        now_ipc = time.monotonic()
        heartbeat_sec = 45.0 if sys.platform == "win32" else 60.0
        changed = payload_json != last_payload_json
        can_send_now = last_sent_at == 0.0 or now_ipc >= cooldown_until
        need_heartbeat = (not changed) and last_sent_at > 0.0 and (now_ipc - last_sent_at) >= heartbeat_sec
        if ipc.connected and ((changed and can_send_now) or need_heartbeat):
            new_type = int(target_act.get("type", 0))
            if last_activity_type is not None and new_type != last_activity_type:
                ipc.set_activity(None)
                time.sleep(0.2)
            if ipc.set_activity(target_act):
                last_payload_json = payload_json
                last_activity_type = new_type
                last_sent_at = now_ipc
                cooldown_until = now_ipc + 15.0
                if args.verbose:
                    print(f"[rpc] {target_act.get('details')} | {target_act.get('state')}")
            else:
                last_payload_json = None
                last_activity_type = None
                last_sent_at = 0.0
                cooldown_until = 0.0
                if args.verbose:
                    print("[info] IPC send failed; will reconnect automatically (preserving session timer)")

    def _reconcile_relay_workers(c: dict[str, Any]) -> None:
        nonlocal relay_receiver, relay_sender, last_relay_rx_active, last_relay_tx_payload_json, last_relay_tx_at, config_mtime
        nonlocal last_payload_json, last_activity_type, last_sent_at, cooldown_until
        lr = deep_merge(DEFAULT_CONFIG["lan_relay"], c.get("lan_relay") if isinstance(c.get("lan_relay"), dict) else {})
        mode = str(lr.get("mode") or "local").lower()

        if mode == "receive":
            pin = _ensure_receive_pin(args.config_file, c)
            try:
                config_mtime = args.config_file.stat().st_mtime
            except OSError:
                pass
            cand_rx = LanRelayReceiver(
                port=int(lr.get("port", LAN_RELAY_DEFAULT_PORT) or LAN_RELAY_DEFAULT_PORT),
                discovery_port=int(
                    lr.get("discovery_port", LAN_RELAY_DISCOVERY_PORT)
                    if lr.get("discovery_port") is not None
                    else LAN_RELAY_DISCOVERY_PORT
                ),
                pin=pin,
                auto_discover=bool(lr.get("auto_discover", True)),
                verbose=args.verbose,
            )
            if relay_receiver is None or relay_receiver.config_signature() != cand_rx.config_signature():
                if relay_receiver is not None:
                    relay_receiver.stop()
                if last_relay_rx_active:
                    if ipc.connected:
                        ipc.set_activity(None)
                    last_payload_json = None
                    last_activity_type = None
                    last_sent_at = 0.0
                    cooldown_until = 0.0
                    last_relay_rx_active = False
                cand_rx.start()
                relay_receiver = cand_rx
        elif relay_receiver is not None:
            relay_receiver.stop()
            relay_receiver = None
            if last_relay_rx_active:
                if ipc.connected:
                    ipc.set_activity(None)
                    ipc.close()
                last_payload_json = None
                last_activity_type = None
                last_sent_at = 0.0
                cooldown_until = 0.0
                last_relay_rx_active = False

        if mode == "send":
            cand_tx = LanRelaySender(
                target_ip=str(lr.get("target_ip") or ""),
                target_port=int(lr.get("target_port", LAN_RELAY_DEFAULT_PORT) or LAN_RELAY_DEFAULT_PORT),
                pin=str(lr.get("pin") or ""),
                discovery_port=int(
                    lr.get("discovery_port", LAN_RELAY_DISCOVERY_PORT)
                    if lr.get("discovery_port") is not None
                    else LAN_RELAY_DISCOVERY_PORT
                ),
                auto_discover=bool(lr.get("auto_discover", True)),
                verbose=args.verbose,
            )
            if relay_sender is None or relay_sender.config_signature() != cand_tx.config_signature():
                if relay_sender is not None:
                    if last_relay_tx_payload_json not in (None, "null"):
                        relay_sender.send_activity(None, timeout=1.0)
                    relay_sender.stop()
                cand_tx.start()
                relay_sender = cand_tx
                last_relay_tx_payload_json = None
                last_relay_tx_at = 0.0
        elif relay_sender is not None:
            if last_relay_tx_payload_json not in (None, "null"):
                relay_sender.send_activity(None, timeout=1.0)
            relay_sender.stop()
            relay_sender = None
            last_relay_tx_payload_json = None
            last_relay_tx_at = 0.0

    _reconcile_relay_workers(cfg)

    if args.verbose:
        print(f"[info] Watching for GTA VI processes: {cfg['process_names']}")
        print(f"[info] VISE JSON : {init_vise}")
        print(f"[info] Save dirs : {[str(d) for d in detect_larp_data_dirs(cfg['paths'].get('larp_data_dir', 'auto'), init_vise)]}")
        print(f"[info] play.log  : {detect_play_log(cfg['paths'].get('play_log', 'auto'), init_vise)}")
        if ps5_bridge:
            print(f"[info] PS5 Beta  : {ps5_bridge.ip} (etaHEN:{ps5_bridge.etahen_port}, FTP:{ps5_bridge.ftp_port if ps5_bridge.ftp_enabled else 'off'})")

    try:
        while running:
            stop_file = SCRIPT_DIR / ".stop"
            if stop_file.is_file():
                try:
                    stop_file.unlink(missing_ok=True)
                except OSError:
                    pass
                break
            # Hot-reload config.json if edited externally (e.g. standalone --dashboard or --config)
            try:
                with studio_override_lock:
                    want_force_reload = force_config_reload
                    force_config_reload = False
                mt = args.config_file.stat().st_mtime
                if mt != config_mtime or want_force_reload:
                    with studio_server._lock:
                        mt = args.config_file.stat().st_mtime
                        if mt != config_mtime or want_force_reload:
                            config_mtime = mt
                            cfg = load_config(args.config_file)
                            if ps5_cli_override:
                                cfg["ps5"] = deep_merge(cfg.get("ps5", DEFAULT_CONFIG["ps5"]), ps5_cli_override)
                            if relay_cli_override:
                                cfg["lan_relay"] = deep_merge(cfg.get("lan_relay", DEFAULT_CONFIG["lan_relay"]), relay_cli_override)
                            new_ps5_cfg = cfg.get("ps5") or {}
                            want_ps5 = bool(new_ps5_cfg.get("enabled") and str(new_ps5_cfg.get("ip") or "").strip())
                            if want_ps5:
                                probe_sig = PS5Bridge(new_ps5_cfg).config_signature()
                                if ps5_bridge is None or ps5_bridge.config_signature() != probe_sig:
                                    if ps5_bridge is not None:
                                        ps5_bridge.stop()
                                    ps5_bridge = _make_ps5_bridge(cfg)
                            elif ps5_bridge is not None:
                                ps5_bridge.stop()
                                ps5_bridge = None
                            _reconcile_relay_workers(cfg)
                            new_id = OFFICIAL_GTA6_APP_ID if cfg["display"].get("use_official_app_id") else str(cfg.get("application_id", "")).strip()
                            if relay_sender is None and new_id and new_id != ipc.client_id:
                                if ipc.connected:
                                    ipc.set_activity(None)
                                ipc.close()
                                ipc.client_id = new_id
                            last_payload_json = None
                            cooldown_until = 0.0
                            cached_vise_at = 0.0
                            if cfg.get("auto_hotfixes", True):
                                apply_data_hotfix(read_cached_hotfix(), cfg, places, vehicles, radio_tracks)
                            if args.verbose:
                                print("[info] Reloaded config.json")
            except OSError:
                pass

            # Hot-apply any newly fetched background data hotfix safely on the main thread
            if cfg.get("auto_hotfixes", True):
                with hotfix_lock:
                    new_hfs = list(pending_hotfix)
                    pending_hotfix.clear()
                for nhf in new_hfs:
                    apply_data_hotfix(nhf, cfg, places, vehicles, radio_tracks)
                    last_payload_json = None

            poll_sec = max(1.0, float(cfg.get("poll_interval_sec", 2.5)))
            _set_last_aux_processes(set())
            game_up, proc_start, runner_dirs, detected_runner = find_running_game(
                cfg.get("process_names", DEFAULT_CONFIG["process_names"]),
                ps5_title_ids=(cfg.get("ps5") or {}).get("title_ids"),
            )
            aux_procs = get_last_aux_processes()
            hosting_sixm = any(p.startswith("sixm-server") for p in aux_procs)

            if game_up is None:
                # Transient process scan failure; keep existing presence & timer intact
                shutdown_evt.wait(poll_sec)
                continue

            using_ps5 = False
            ps5_live: Optional[dict[str, Any]] = None
            fb_vise: Optional[Path] = None
            if not game_up:
                fb_vise = _resolve_vise_path([])
                if _check_vise_active_fallback(fb_vise):
                    game_up = True
                    if fb_vise and not detected_runner:
                        detected_runner = infer_runner_id(set(), [], fb_vise)
            if not game_up and ps5_bridge is not None:
                ps5_up, ps5_live, ps5_runner = ps5_bridge.get_state()
                if ps5_up:
                    game_up = True
                    using_ps5 = True
                    detected_runner = ps5_runner

            if not game_up:
                saw_idle_before_launch = True
                if idle_since_mono is None:
                    idle_since_mono = time.monotonic()
                if session_start is not None:
                    missed_game_polls += 1
                    if missed_game_polls < CLOSE_GRACE_POLLS:
                        shutdown_evt.wait(poll_sec)
                        continue
                    if args.verbose:
                        print("[info] GTA VI closed; clearing Rich Presence")
                    if ipc.connected:
                        ipc.set_activity(None)
                        ipc.close()
                    if relay_sender is not None and last_relay_tx_payload_json not in (None, "null"):
                        relay_sender.send_activity_async(None)
                        last_relay_tx_payload_json = "null"
                        last_relay_tx_at = 0.0
                    session_start = None
                    session_vise_min_mtime = None
                    last_payload_json = None
                    last_activity_type = None
                    last_sent_at = 0.0
                    cooldown_until = 0.0
                    last_save_scan_at = 0.0
                    last_save_write_count = ""
                    missed_game_polls = 0
                    last_synced_update_hint = None
                    last_update_check_req = None
                    last_feedback_req = None
                    last_custom_img_req = None
                    custom_radio_companion.stop()
                    active_player_heartbeat.update(game_running=False, enabled=False)
                else:
                    active_player_heartbeat.update(game_running=False, enabled=False)

                if relay_receiver is not None:
                    rx_active, rx_act, rx_use_oa = relay_receiver.get_state(ttl_sec=LAN_RELAY_TTL_SEC)
                    if rx_active and rx_act is not None:
                        rx_app_id = OFFICIAL_GTA6_APP_ID if rx_use_oa else str(cfg.get("application_id", "")).strip()
                        _push_ipc_activity(rx_act, rx_app_id)
                        last_relay_rx_active = True
                        with studio_override_lock:
                            studio_override_state["live_ctx"]["game_running"] = False
                            studio_override_state["live_ctx"]["discord_connected"] = bool(ipc.connected)
                            studio_override_state["live_ctx"]["discord_path"] = str(ipc.connected_path or "")
                            studio_override_state["live_ctx"]["discord_user"] = ipc.user
                            studio_override_state["live_ctx"]["vise_online"] = False
                            studio_override_state["live_ctx"]["detected_mods"] = []
                            studio_override_state["live_ctx"]["lan_relay"] = relay_receiver.status_summary()
                            studio_override_state["live_ctx"]["rpc_mode"] = "Listening" if rx_act.get("type") == 2 else "Playing"
                            studio_override_state["live_ctx"]["rpc_line1"] = str(rx_act.get("details") or "")
                            studio_override_state["live_ctx"]["rpc_line2"] = str(rx_act.get("state") or "")
                        studio_server.check_idle_shutdown()
                        shutdown_evt.wait(poll_sec)
                        continue
                    elif last_relay_rx_active:
                        _push_ipc_activity(None, ipc.client_id)
                        if ipc.connected:
                            ipc.close()
                        last_relay_rx_active = False

                with studio_override_lock:
                    studio_override_state["live_ctx"]["game_running"] = False
                    studio_override_state["live_ctx"]["discord_connected"] = bool(ipc.connected)
                    studio_override_state["live_ctx"]["discord_user"] = ipc.user
                    studio_override_state["live_ctx"]["vise_online"] = False
                    studio_override_state["live_ctx"]["detected_mods"] = []
                    studio_override_state["live_ctx"]["lan_relay"] = _current_relay_status(cfg)
                studio_server.check_idle_shutdown()
                if cfg.get("check_updates", True):
                    cached_upd = read_cached_update()
                    hint_ver = str(cached_upd["latest"]) if (cached_upd and cached_upd.get("update_available")) else ""
                    idle_vise = fb_vise
                    hint_key = (idle_vise, hint_ver)
                    if hint_key != last_synced_update_hint:
                        _sync_update_hint_to_vise_json(idle_vise, hint_ver, APP_VERSION)
                        last_synced_update_hint = hint_key
                # Gently back off idle scanning to 5s after 30s idle (halves background CPU/process scans)
                now_idle = time.monotonic()
                studio_recently_active = (now_idle - studio_server._last_activity) < 30.0 if studio_server._last_activity > 0 else False
                idle_wait = min(6.0, poll_sec * 2.0) if (not studio_recently_active and (now_idle - idle_since_mono) >= 30.0) else poll_sec
                shutdown_evt.wait(idle_wait)
                continue

            idle_since_mono = None
            missed_game_polls = 0
            last_relay_rx_active = False
            if using_ps5:
                vise_path = None
                if session_start is None:
                    session_start = int(time.time())
                    session_vise_min_mtime = None
                    if args.verbose:
                        print(f"[info] GTA VI on PS5 detected ({detected_runner})! Session start epoch={session_start}")
                vise_live, vise_overrides = ps5_live, {}
            else:
                vise_path = _resolve_vise_path(runner_dirs, force=(session_start is None))
                if session_start is None and vise_path is not None:
                    _sync_custom_wallpaper_to_vise(args.config_file, cfg, vise_path)
                if not detected_runner:
                    detected_runner = infer_runner_id(set(), runner_dirs, vise_path)
                if session_start is None:
                    if proc_start is not None:
                        session_start = proc_start
                        session_vise_min_mtime = float(proc_start) - 5.0
                    else:
                        vise_probe, _ = read_vise_state(vise_path)
                        if not saw_idle_before_launch and vise_probe and isinstance(vise_probe.get("uptime_s"), (int, float)) and vise_probe["uptime_s"] > 0:
                            session_start = int(time.time() - float(vise_probe["uptime_s"]))
                            session_vise_min_mtime = None
                        else:
                            session_start = int(time.time())
                            session_vise_min_mtime = (float(session_start) - 3.0) if saw_idle_before_launch else None
                    play_log_tailer = PlayLogTailer(detect_play_log(cfg["paths"].get("play_log", "auto"), vise_path, runner_dirs))
                    if detected_runner == "tequila" and "tequila" not in warned_runner_rpc_conflict:
                        _, _, teq_rpc_on = _read_vodka_family_launcher_configs()
                        if teq_rpc_on is True:
                            warned_runner_rpc_conflict.add("tequila")
                            msg = "Tequila's built-in Discord RPC is ON — turn it off in Tequila -> Settings -> Game & Paths -> Discord Rich Presence so it doesn't override this mod."
                            print(f"[tip] {msg}")
                            _send_desktop_notice("GTA VI Rich Presence", msg)
                    elif detected_runner == "coroq" and "coroq" not in warned_runner_rpc_conflict:
                        _, _, coroq_rpc_on = _read_script_hook_host_settings(runner_dirs=runner_dirs)
                        if coroq_rpc_on is True:
                            warned_runner_rpc_conflict.add("coroq")
                            msg = "Coroq's built-in Discord presence is ON — hide/disable it in Coroq Settings so it doesn't override this mod."
                            print(f"[tip] {msg}")
                            _send_desktop_notice("GTA VI Rich Presence", msg)
                    if "americas" not in warned_runner_rpc_conflict:
                        _, al_rpc_on, _ = _read_americas_launcher_config()
                        if al_rpc_on is True:
                            warned_runner_rpc_conflict.add("americas")
                            msg = "Americas Launcher's built-in Discord RPC is ON — turn it off in Americas Launcher Settings so it doesn't override this mod."
                            print(f"[tip] {msg}")
                            _send_desktop_notice("GTA VI Rich Presence", msg)
                    if args.verbose:
                        print(f"[info] GTA VI detected! Session start epoch={session_start}")

                vise_live, vise_overrides = read_vise_state(vise_path, min_mtime=session_vise_min_mtime)
                if vise_live and isinstance(vise_live.get("update_check_req"), (int, float)):
                    cur_ucreq = int(vise_live["update_check_req"])
                    if last_update_check_req is None:
                        last_update_check_req = cur_ucreq
                    elif cur_ucreq > last_update_check_req:
                        last_update_check_req = cur_ucreq
                        uc_nonce = str(vise_live.get("update_check_nonce") or "").strip()
                        start_manual_update_check(
                            cfg,
                            on_hotfix=_on_hotfix_updated,
                            config_path=args.config_file,
                            vise_path=vise_path,
                            nonce=uc_nonce,
                        )
                    elif cur_ucreq < last_update_check_req:
                        last_update_check_req = cur_ucreq

            with studio_server._lock:
                display_cfg, web_ov_mutated = _resolve_effective_display(cfg, vise_overrides, mutate_cfg=True)
                if web_ov_mutated:
                    try:
                        save_config(args.config_file, cfg)
                        config_mtime = args.config_file.stat().st_mtime
                    except OSError:
                        pass
            with studio_override_lock:
                cur_vi_icon = vise_overrides.get("icon_option") if vise_overrides else None
                cur_vi_cstyle = vise_overrides.get("character_icon_style") if vise_overrides else None
                studio_override_state["last_vise_icon"] = cur_vi_icon
                studio_override_state["last_vise_cstyle"] = cur_vi_cstyle
                studio_override_state["last_vise_overrides"] = dict(vise_overrides or {})
                d_ov = studio_override_state.get("display_overrides") or {}
                for ov_k in list(d_ov.keys()):
                    ov_val, ov_base = d_ov[ov_k]
                    cur_vi_v = (vise_overrides or {}).get(ov_k)
                    if cur_vi_v != ov_base:
                        d_ov.pop(ov_k, None)
                    else:
                        display_cfg[ov_k] = ov_val
                if studio_override_state["large_base"] is not None:
                    if cur_vi_icon != studio_override_state["large_base"]:
                        studio_override_state["large_base"] = None
                    else:
                        display_cfg["icon_option"] = 6
                if studio_override_state["char_base"] is not None:
                    if cur_vi_cstyle != studio_override_state["char_base"]:
                        studio_override_state["char_base"] = None
                    else:
                        display_cfg["character_icon_style"] = 6
                        display_cfg["show_character_icon"] = True
                if studio_override_state["force_refresh"]:
                    studio_override_state["force_refresh"] = False
                    last_payload_json = None
                    cooldown_until = 0.0
            studio_server.check_idle_shutdown()

            eff_app_id = OFFICIAL_GTA6_APP_ID if display_cfg.get("use_official_app_id") else str(cfg.get("application_id", "")).strip()
            if relay_sender is None and eff_app_id and eff_app_id != ipc.client_id:
                if ipc.connected:
                    ipc.set_activity(None)
                ipc.close()
                ipc.client_id = eff_app_id
                last_payload_json = None
                last_activity_type = None
                last_sent_at = 0.0
                cooldown_until = 0.0
                if args.verbose:
                    print(f"[info] Switched Discord Application ID -> {eff_app_id}")

            if using_ps5:
                save_info = {}
                log_activity = None
            else:
                cur_save_write_count = str(vise_live.get("save_write_count") or "") if vise_live else ""
                save_written = bool(cur_save_write_count and last_save_write_count and cur_save_write_count != last_save_write_count)
                if cur_save_write_count:
                    last_save_write_count = cur_save_write_count
                now_mono = time.monotonic()
                if save_written or (now_mono - last_save_scan_at) >= SAVE_SCAN_INTERVAL_SEC or not save_info_cache:
                    save_info_cache = read_latest_save_info(detect_larp_data_dirs(cfg["paths"].get("larp_data_dir", "auto"), vise_path, runner_dirs))
                    # If VISE just observed a save submission, schedule one extra re-check 3s later in case the file flush finishes right after
                    last_save_scan_at = (now_mono - SAVE_SCAN_INTERVAL_SEC + 3.0) if save_written else now_mono
                save_info = save_info_cache
                if not play_log_tailer.path or not play_log_tailer.path.is_file():
                    found_log = detect_play_log(cfg["paths"].get("play_log", "auto"), vise_path, runner_dirs)
                    if found_log and found_log.is_file():
                        play_log_tailer = PlayLogTailer(found_log)
                log_activity = play_log_tailer.poll(session_start=session_start)
            rcl_installed = False if using_ps5 else bool(detect_real_car_logos_mod(runner_dirs, vise_path))
            custom_radio_companion.set_radio_dir(None if using_ps5 else detect_custom_radio_dir(runner_dirs, vise_path))
            detected_mods_live = (
                []
                if (using_ps5 or not bool(display_cfg.get("detect_mods", True)))
                else detect_detected_mods(runner_dirs, vise_path, matched_procs=aux_procs, display_cfg=display_cfg)
            )
            share_ping_on = bool(display_cfg.get("share_active_player_ping", cfg.get("share_active_player_ping", True)))
            active_player_heartbeat.update(game_running=True, enabled=share_ping_on)
            activity = build_activity(
                display_cfg,
                cfg["assets"],
                vise_live,
                save_info,
                log_activity,
                session_start,
                places,
                cfg.get("buttons"),
                vise_installed=False if using_ps5 else (bool(vise_live) or is_vise_installed(vise_path)),
                session_age_s=max(0.0, time.time() - session_start),
                radio_tracks=radio_tracks,
                track_clock=track_clock,
                vehicles=vehicles,
                map_regions=map_regions,
                detected_runner=detected_runner,
                runners_cfg=cfg.get("runners"),
                custom_images=cfg.get("custom_images"),
                real_car_logos_installed=rcl_installed,
                custom_radio=custom_radio_companion,
                detected_mods=detected_mods_live,
                hosting_sixm_server=hosting_sixm,
            )
            with studio_override_lock:
                if isinstance(activity, dict):
                    if activity.get("details"):
                        studio_override_state["last_l1"] = str(activity["details"])
                    if activity.get("state"):
                        studio_override_state["last_l2"] = str(activity["state"])
                vl_s = vise_live if isinstance(vise_live, dict) else {}
                if isinstance(activity, dict) and not vl_s.get("phone_open") and activity.get("details"):
                    last_non_phone_card = (str(activity.get("details") or ""), str(activity.get("state") or ""))
                sp_s = ""
                if isinstance(vl_s.get("script_sprites_peak"), (int, float)) and vl_s["script_sprites_peak"] >= 0:
                    sp_s = f"{int(vl_s.get('script_sprites') or 0)}/{int(vl_s.get('script_sprites_cap') or 400)} (peak {int(vl_s['script_sprites_peak'])})"
                live_coords: Optional[list[float]] = None
                if all(isinstance(vl_s.get(ax), (int, float)) for ax in ("x", "y", "z")):
                    fx_l, fy_l, fz_l = float(vl_s["x"]), float(vl_s["y"]), float(vl_s["z"])
                    if abs(fx_l) > 0.1 or abs(fy_l) > 0.1 or abs(fz_l) > 0.1:
                        live_coords = [round(fx_l, 1), round(fy_l, 1), round(fz_l, 1)]
                live_song_hash = ""
                try:
                    lsh_i = int(vl_s.get("radio_track_hash") or vl_s.get("radio_song_text_hash") or 0) & 0xFFFFFFFF
                    if lsh_i:
                        live_song_hash = str(lsh_i)
                except (TypeError, ValueError):
                    pass
                cur_relay_st = _current_relay_status(cfg)
                live_diag_str = _build_safe_diagnostics_line(
                    discord_connected=bool(ipc.connected),
                    game_running=True,
                    vise_online=bool(vl_s.get("online")),
                    rpc_enabled=bool(display_cfg.get("enabled", True)),
                    save_info=save_info,
                    vise_live=vl_s,
                    real_car_logos=bool(rcl_installed),
                    custom_radio=bool(custom_radio_companion.radio_dir),
                    tequila_conflict="tequila" in warned_runner_rpc_conflict,
                    coroq_conflict="coroq" in warned_runner_rpc_conflict,
                    americas_conflict="americas" in warned_runner_rpc_conflict,
                    hosting_sixm=bool(hosting_sixm and display_cfg.get("show_multiplayer", True)),
                    relay_mode=str(cur_relay_st.get("mode") or "local"),
                )
                studio_override_state["live_ctx"] = {
                    "discord_connected": bool(ipc.connected),
                    "discord_path": str(ipc.connected_path or ""),
                    "discord_user": ipc.user,
                    "game_running": True,
                    "detected_runner": str(detected_runner or ""),
                    "vise_installed": False if using_ps5 else (bool(vise_live) or is_vise_installed(vise_path)),
                    "vise_version": "" if using_ps5 else (read_vise_bundle_version(vise_path) or str(vl_s.get("vise_luau_version") or "")),
                    "vise_online": bool(vl_s.get("online")),
                    "sprite_budget": sp_s,
                    "real_car_logos": bool(rcl_installed),
                    "custom_radio": bool(custom_radio_companion.radio_dir),
                    "detected_mods": detected_mods_live,
                    "lan_relay": cur_relay_st,
                    "tequila_conflict": "tequila" in warned_runner_rpc_conflict,
                    "coroq_conflict": "coroq" in warned_runner_rpc_conflict,
                    "americas_conflict": "americas" in warned_runner_rpc_conflict,
                    "rpc_mode": ("Listening" if activity.get("type") == 2 else "Playing") if isinstance(activity, dict) else "Playing",
                    "rpc_title": str(activity.get("name") or "Grand Theft Auto VI") if isinstance(activity, dict) else "Grand Theft Auto VI",
                    "rpc_line1": str(activity.get("details") or "") if isinstance(activity, dict) else "",
                    "rpc_line2": str(activity.get("state") or "") if isinstance(activity, dict) else "",
                    "protagonist": str(vl_s.get("protagonist") or "Jason"),
                    "together": bool(vl_s.get("together")),
                    "region": str(vl_s.get("region") or ""),
                    "place": str(vl_s.get("landmark") or vl_s.get("place") or ""),
                    "coords": live_coords,
                    "vehicle": str(vl_s.get("vehicle_game_name") or vl_s.get("vehicle_addon_name") or ""),
                    "vehicle_model": str(vl_s.get("vehicle_model") or "")[:20],
                    "radio_station": str(vl_s.get("radio_station") or ""),
                    "radio_song": str(vl_s.get("radio_song_title") or ""),
                    "radio_song_hash": live_song_hash,
                    "activity": str(vl_s.get("activity") or "")[:64],
                    "diag_summary": live_diag_str,
                    "elapsed_s": max(0, int(time.time() - session_start)) if session_start else 0,
                }

            if not using_ps5 and vise_live and isinstance(vise_live.get("custom_img_req"), (int, float)):
                cur_cireq = int(vise_live["custom_img_req"])
                if last_custom_img_req is None:
                    last_custom_img_req = cur_cireq
                elif cur_cireq > last_custom_img_req:
                    last_custom_img_req = cur_cireq
                    ci_act = str(vise_live.get("custom_img_action") or "").strip()
                    if ci_act:
                        start_custom_image_action(
                            ci_act,
                            args.config_file,
                            cfg,
                            studio_server,
                            vise_path=vise_path,
                            on_applied=_on_custom_image_applied,
                        )
                elif cur_cireq < last_custom_img_req:
                    last_custom_img_req = cur_cireq

            if not using_ps5 and vise_live and isinstance(vise_live.get("feedback_req"), (int, float)):
                cur_fbreq = int(vise_live["feedback_req"])
                if last_feedback_req is None:
                    last_feedback_req = cur_fbreq
                elif cur_fbreq > last_feedback_req:
                    last_feedback_req = cur_fbreq
                    fb_cat = str(vise_live.get("feedback_cat") or "").strip().lower()
                    if fb_cat:
                        start_feedback_action(
                            fb_cat,
                            cfg,
                            vise_live,
                            activity,
                            places,
                            vehicles,
                            radio_tracks,
                            detected_runner=detected_runner,
                            vise_path=vise_path,
                            out_dir=args.config_file.parent,
                            diag=live_diag_str,
                            pre_phone_card=last_non_phone_card,
                            nonce=str(vise_live.get("feedback_nonce") or "").strip(),
                        )
                elif cur_fbreq < last_feedback_req:
                    last_feedback_req = cur_fbreq

            if relay_sender is not None:
                if ipc.connected:
                    ipc.set_activity(None)
                    ipc.close()
                last_payload_json = None
                last_activity_type = None
                last_sent_at = 0.0
                cooldown_until = 0.0
                use_oa_tx = bool(display_cfg.get("use_official_app_id", False))
                if activity is None:
                    if last_relay_tx_payload_json != "null":
                        relay_sender.send_activity_async(None)
                        last_relay_tx_payload_json = "null"
                        last_relay_tx_at = 0.0
                else:
                    tx_canon = encode_relay_payload(sanitize_relay_payload(activity, use_official_app=use_oa_tx)).decode("utf-8")
                    now_tx = time.monotonic()
                    if tx_canon != last_relay_tx_payload_json or (now_tx - last_relay_tx_at) >= LAN_RELAY_HEARTBEAT_SEC:
                        relay_sender.send_activity_async(activity, use_official_app=use_oa_tx)
                        last_relay_tx_payload_json = tx_canon
                        last_relay_tx_at = now_tx
            else:
                _push_ipc_activity(activity, eff_app_id)

            shutdown_evt.wait(poll_sec)
    finally:
        active_player_heartbeat.stop()
        custom_radio_companion.stop()
        studio_server.stop()
        if ps5_bridge is not None:
            ps5_bridge.stop()
        if relay_sender is not None:
            if last_relay_tx_payload_json not in (None, "null"):
                relay_sender.send_activity(None, timeout=1.0)
            relay_sender.stop()
        if relay_receiver is not None:
            relay_receiver.stop()
        if ipc.connected:
            ipc.set_activity(None)
            ipc.close()
        instance_lock.release()
        try:
            (SCRIPT_DIR / ".stop").unlink(missing_ok=True)
        except OSError:
            pass

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
