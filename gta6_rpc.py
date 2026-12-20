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
import glob
import json
import os
import platform
import re
import select
import shutil
import signal
import socket
import struct
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid
import webbrowser
from pathlib import Path
from typing import Any, Optional

APP_VERSION = "1.1.0"
GITHUB_REPO = "michaelpopi1/GTA-VI-Rich-Presence"
RELEASES_API_URL = f"https://api.github.com/repos/{GITHUB_REPO}/releases/latest"
RELEASES_PAGE_URL = f"https://github.com/{GITHUB_REPO}/releases/latest"
UPDATE_CHECK_INTERVAL_SEC = 12 * 3600

if getattr(sys, "frozen", False):
    SCRIPT_DIR = Path(sys.executable).resolve().parent
else:
    SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_CONFIG_PATH = SCRIPT_DIR / "config.json"
UPDATE_STATE_PATH = SCRIPT_DIR / ".update_state.json"

DEFAULT_CONFIG: dict[str, Any] = {
    "application_id": "1581823566062686361",
    "poll_interval_sec": 2.5,
    "process_names": [
        "game_scarlett_master.exe",
        "larp.exe",
        "cnf-larp.exe",
        "victory.exe",
        "victory-runtime.exe",
        "vodka.exe",
        "vodka-rdna.exe",
        "xmem",
        "vesper",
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
            "url": "https://github.com/michaelpopi1/GTA-VI-Rich-Presence",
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
            "button_url": "https://git.larpcity.xyz/larpcity/larp/releases",
        },
        "vodka": {
            "name": "VODKA",
            "image": "runner_vodka",
            "button_label": "VODKA Runner",
            "button_url": "https://github.com/skuza-oss/vodka",
        },
        "vodka_rdna": {
            "name": "vodka-rdna",
            "image": "runner_vodka",
            "button_label": "vodka-rdna Runner",
            "button_url": "https://github.com/VGLALALA/vodka-rdna",
        },
        "revive": {
            "name": "Project ReVIve",
            "image": "runner_revive",
            "button_label": "Project ReVIve",
            "button_url": "https://github.com/VictoryX-dev/Revive",
        },
    },
    "display": {
        "enabled": True,
        "show_mission": True,
        "show_progress": False,
        "show_location": True,
        "show_precise_location": True,
        "show_character": False,
        "show_character_icon": True,
        "icon_option": 1,
        "show_runner_logo": False,
        "show_activity": True,
        "show_vehicle": True,
        "show_menu_state": True,
        "show_button_1": True,
        "show_button_2": False,
        "button_2_use_runner": True,
        "show_wanted": True,
        "show_radio": True,
        "radio_listening_mode": True,
        "radio_station_icon": True,
        "show_clock": False,
        "use_12h_clock": True,
        "show_weather": False,
        "show_speed": False,
        "show_elapsed": True,
        "use_mph": True,
    },
    "prefer_ingame_menu_toggles": True,
    "check_updates": True,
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
            # Ensure newly added default runner executables are recognized on existing configs
            procs = merged.get("process_names")
            if isinstance(procs, list):
                existing_low = {str(p).lower() for p in procs}
                for dp in DEFAULT_CONFIG["process_names"]:
                    if dp.lower() not in existing_low:
                        procs.append(dp)
                        existing_low.add(dp.lower())
            return merged
    except Exception as exc:
        print(f"[warn] failed to read {path}: {exc}; using defaults", file=sys.stderr)
    return json.loads(json.dumps(DEFAULT_CONFIG))


def save_config(path: Path, cfg: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(cfg, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


# ---------------------------------------------------------------------------
# Path auto-discovery (cross-platform, strictly read-only)
# ---------------------------------------------------------------------------


def detect_vise_json(cfg_val: str, runner_dirs: Optional[list[Path]] = None) -> Optional[Path]:
    if cfg_val and cfg_val != "auto":
        return Path(cfg_val).expanduser()
    candidates: list[Path] = []
    if runner_dirs:
        for rd in runner_dirs:
            candidates.append(rd / "scripts" / ".data" / "discord_rpc.json")
            candidates.append(rd / "bin" / "scripts" / ".data" / "discord_rpc.json")
            candidates.append(rd.parent / "scripts" / ".data" / "discord_rpc.json")
    candidates.extend([
        SCRIPT_DIR.parent / "bin" / "scripts" / ".data" / "discord_rpc.json",
        SCRIPT_DIR / "scripts" / ".data" / "discord_rpc.json",
        SCRIPT_DIR.parent / "scripts" / ".data" / "discord_rpc.json",
    ])
    for c in candidates:
        try:
            if c.is_file():
                return c
        except OSError:
            continue
    # Default expected path even before first game run
    return candidates[0]


def is_vise_installed(vise_path: Optional[Path]) -> bool:
    """Returns True if VISE's discord_rpc.luau or discord_rpc.json exists on disk."""
    if not vise_path:
        return False
    try:
        if vise_path.is_file():
            return True
        luau = vise_path.parent.parent / "discord_rpc.luau"
        return luau.is_file()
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
    """Returns all existing candidate save data directories (Larp, Vodka, runner roots)."""
    if cfg_val and cfg_val != "auto":
        p = Path(cfg_val).expanduser()
        return [p] if p.is_dir() else []
    xdg_data = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
    xdg_cfg = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    larp_home = os.environ.get("LARP_HOME")
    candidates: list[Path] = []
    if larp_home:
        candidates.append(Path(larp_home).expanduser() / "data")
    if sys.platform == "win32":
        for env_key in ("APPDATA", "LOCALAPPDATA"):
            base = os.environ.get(env_key)
            if base:
                bp = Path(base)
                candidates.append(bp / "larp" / "data")
                candidates.append(bp / "app.skuza.vodka" / "data")
    candidates.append(xdg_data / "larp" / "data")
    candidates.append(xdg_data / "app.skuza.vodka" / "data")
    candidates.append(xdg_cfg / "app.skuza.vodka" / "data")
    if runner_dirs:
        for rd in runner_dirs:
            candidates.append(rd / "data")
            candidates.append(rd.parent / "data")
    for root in _runner_roots_from_vise(vise_json):
        candidates.append(root / "data")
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
    candidates: list[Path] = []
    if larp_home:
        candidates.append(Path(larp_home).expanduser() / "play.log")
    if sys.platform == "win32":
        for env_key in ("APPDATA", "LOCALAPPDATA"):
            base = os.environ.get(env_key)
            if base:
                bp = Path(base)
                candidates.append(bp / "larp" / "play.log")
                candidates.append(bp / "app.skuza.vodka" / "play.log")
                candidates.append(bp / "app.skuza.vodka" / "logs" / "play.log")
    candidates.append(xdg_data / "larp" / "play.log")
    if runner_dirs:
        for rd in runner_dirs:
            candidates.append(rd / "logs" / "play.log")
            candidates.append(rd / "play.log")
            candidates.append(rd.parent / "logs" / "play.log")
            candidates.append(rd.parent / "play.log")
    for root in _runner_roots_from_vise(vise_json):
        candidates.append(root / "logs" / "play.log")
        candidates.append(root / "play.log")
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
    "cnf-larp.exe": "cnf_larp",
    "victory.exe": "revive",
    "victory-runtime.exe": "revive",
    "vodka.exe": "vodka",
    "vodka-rdna.exe": "vodka_rdna",
    "xmem": "xmem",
    "vesper": "vesper",
}


def infer_runner_id(
    matched_procs: set[str],
    runner_dirs: Optional[list[Path]] = None,
    vise_path: Optional[Path] = None,
) -> Optional[str]:
    """Identify the active GTA VI runner from matched executable names or runner folder paths."""
    paths_to_check: list[Path] = list(runner_dirs or [])
    if vise_path is not None:
        paths_to_check.append(vise_path)
    # Check specific fork paths first (e.g. vodka-rdna running as vodka.exe)
    for p in paths_to_check:
        low = str(p).replace("\\", "/").lower()
        if "vodka-rdna" in low or "vodka_rdna" in low:
            return "vodka_rdna"
    for proc_name, rid in RUNNER_BY_PROCESS.items():
        if proc_name in matched_procs:
            return rid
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
    return None


def _win_find_running_game(target_set: set[str]) -> tuple[bool, Optional[int], list[Path], set[str]]:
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
    try:
        pe = PROCESSENTRY32W()
        pe.dwSize = ctypes.sizeof(PROCESSENTRY32W)
        ok = kernel32.Process32FirstW(snap, ctypes.byref(pe))
        while ok:
            exe_name = pe.szExeFile.lower()
            if exe_name in target_set:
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
    return found, None, runner_dirs, matched_procs


def find_running_game(process_names: list[str]) -> tuple[Optional[bool], Optional[int], list[Path], Optional[str]]:
    """
    Returns (is_running_or_None_on_error, process_start_epoch_or_None, detected_runner_dirs, detected_runner_id).
    Uses exact executable basename matching so e.g. 'larp.exe' does not match 'cnf-larp.exe'.
    """
    target_set = {_extract_basename(n) for n in process_names if n and n.strip()}
    target_set.discard("")
    if not target_set:
        return False, None, [], None

    if sys.platform.startswith("linux"):
        proc = Path("/proc")
        boot_time = _linux_boot_time()
        earliest_start: Optional[int] = None
        found = False
        runner_dirs: list[Path] = []
        seen_dirs: set[str] = set()
        matched_procs: set[str] = set()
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
                for arg in parts:
                    base = _extract_basename(arg)
                    if base in target_set:
                        matched = True
                        matched_procs.add(base)
                        if "/" in arg:
                            cand = Path(arg).parent
                            if cand.is_dir():
                                k = str(cand)
                                if k not in seen_dirs:
                                    seen_dirs.add(k)
                                    runner_dirs.append(cand)
                if not matched:
                    comm = (entry / "comm").read_text(encoding="utf-8", errors="ignore").strip().lower()
                    if comm in target_set:
                        matched = True
                        matched_procs.add(comm)
                if matched:
                    found = True
                    st = _linux_proc_start_epoch(entry, boot_time)
                    if st is not None and (earliest_start is None or st < earliest_start):
                        earliest_start = st
            except OSError:
                continue
        return found, earliest_start, runner_dirs, infer_runner_id(matched_procs, runner_dirs)

    if sys.platform == "win32":
        try:
            found, start_ep, rdirs, mprocs = _win_find_running_game(target_set)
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
                for row in csv.reader(out.splitlines()):
                    if row:
                        name_l = row[0].strip().lower()
                        if name_l in target_set:
                            mprocs_fb.add(name_l)
                if mprocs_fb:
                    return True, None, [], infer_runner_id(mprocs_fb)
                return False, None, [], None
            except Exception:
                # Transient scan failure: return None so caller does not drop presence/reset timer
                return None, None, [], None

    return False, None, [], None


# ---------------------------------------------------------------------------
# Read-only game state readers (VISE JSON, ASAV saves, play.log)
# ---------------------------------------------------------------------------


def read_vise_state(path: Optional[Path], min_mtime: Optional[float] = None) -> tuple[Optional[dict[str, Any]], dict[str, Any]]:
    """Returns (live_dict_or_None, cfg_overrides_dict). Retries once after 50ms on transient Windows write lock."""
    if not path or not path.is_file():
        return None, {}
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

    live = store.get("live")
    if not isinstance(live, dict):
        live = None

    cfg_map = {
        "cfg_enabled": "enabled",
        "cfg_show_mission": "show_mission",
        "cfg_show_progress": "show_progress",
        "cfg_show_location": "show_location",
        "cfg_show_precise_location": "show_precise_location",
        "cfg_show_character": "show_character",
        "cfg_show_character_icon": "show_character_icon",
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
        "cfg_show_clock": "show_clock",
        "cfg_use_12h_clock": "use_12h_clock",
        "cfg_show_weather": "show_weather",
        "cfg_show_speed": "show_speed",
        "cfg_show_elapsed": "show_elapsed",
        "cfg_use_mph": "use_mph",
        "cfg_check_updates": "check_updates",
    }
    overrides: dict[str, Any] = {}
    for k_src, k_dst in cfg_map.items():
        val = store.get(k_src)
        if isinstance(val, bool):
            overrides[k_dst] = val
    icon_opt = store.get("cfg_icon_option")
    if isinstance(icon_opt, (int, float)) and 1 <= int(icon_opt) <= 5:
        overrides["icon_option"] = int(icon_opt)

    # Treat VISE live state as stale if file hasn't updated in > 30s, predates a fresh launch, or active==False
    if live is not None:
        try:
            mtime = path.stat().st_mtime
        except OSError:
            live = None
        else:
            age = time.time() - mtime
            if live.get("active") is False or age > 30.0 or (min_mtime is not None and mtime < min_mtime):
                live = None

    return live, overrides


def read_latest_save_info(data_dirs: Optional[Any]) -> dict[str, Any]:
    """Reads the newest ASAV save header strictly read-only across one or more runner data dirs."""
    if not data_dirs:
        return {}
    dirs: list[Path] = [data_dirs] if isinstance(data_dirs, Path) else list(data_dirs)
    dirs = [d for d in dirs if isinstance(d, Path) and d.is_dir()]
    if not dirs:
        return {}

    newest_mtime = -1.0
    newest_path: Optional[Path] = None

    # Layout: <data_dir>/<title_id>/saves/<user>/<container>/SARC*/v*/0
    for data_dir in dirs:
        pattern = str(data_dir / "*" / "saves" / "*" / "*" / "SARC*" / "v*" / "0")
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

    def _handshake(self) -> bool:
        try:
            self._send(self.OP_HANDSHAKE, {"v": 1, "client_id": self.client_id})
            op, data = self._recv()
            if op == self.OP_CLOSE:
                return False
            return op == self.OP_FRAME and data.get("evt") == "READY"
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


def load_vehicles(path: Path) -> dict[str, tuple[str, str]]:
    """Loads compact vehicles.json mapping 64-bit mm3_64 model hash -> (display_name, verb)."""
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(raw, dict):
            return {}
        out: dict[str, tuple[str, str]] = {}
        for k, v in raw.items():
            if isinstance(v, list) and len(v) >= 2:
                name = str(v[0]).strip()
                verb = str(v[1]).strip() or "Driving"
                key = str(k).strip().upper()
                if name and key:
                    out[key] = (name, verb)
        return out
    except Exception:
        return {}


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


def format_vehicle_phrase(verb: str, vehicle_name: str) -> str:
    """Format e.g. 'Driving a Banshee', 'Driving an Astron', 'Flying a Maverick', 'Boating in an Airboat 09'."""
    clean = vehicle_name.strip()
    probe = clean.lstrip("'0123456789 ").lower()
    art = "an" if probe[:1] in ("a", "e", "i", "o", "u") else "a"
    if verb == "Boating":
        return f"Boating in {art} {clean}"
    if verb == "Cycling":
        return f"Cycling on {art} {clean}"
    return f"{verb} {art} {clean}"


WEATHER_GROUPS: dict[str, tuple[int, ...]] = {
    "Clear": (0x03B6A39B, 0x194E77F6, 0x1FEF95B5, 0x2ADBAD80, 0x3A274B89, 0x4965BB04, 0x4C4EFB9C, 0x510B3E60, 0x552C0D4B, 0x5FC97822, 0x6014DE95, 0x628E100A, 0x631A746F, 0x666C0C6D, 0x66A5C215, 0x7CB2C46A, 0x8063D721, 0x8547D6E5, 0x8AE060C5, 0x8F5BD925, 0x93874CE2, 0x99B2C992, 0xA0730CC0, 0xB5DE659A, 0xB6D609DB, 0xBDE8630A, 0xC08AA363, 0xCF3A0F21, 0xE7392360, 0xF1444588, 0xF5A87B65),
    "Cloudy": (0x30FDAF5C, 0x744768B7, 0x8C065E51, 0xA12D089E, 0xA981634B),
    "Drizzle": (0x1A537E25, 0x42E1B4E4, 0x67523C6F, 0x748A55E2, 0x7FD1ED76, 0x995C7F44),
    "Foggy": (0x03F7CF58, 0x5F2A5843, 0x6563BA05, 0x675355EA, 0x8B0F7305, 0x9033FF87, 0x9837EAC2, 0xAEB5CE91, 0xB2AF5041, 0xC8702166, 0xD61BDE01, 0xE20F6B29, 0xE6BD6234),
    "Hail": (0x75A9E268,),
    "Hazy": (0x1FE6D881, 0x379A9462, 0x39B6473A, 0x5299CDA2, 0x825BB78A, 0xCFC8C858, 0xF9355365),
    "Heavy Rain": (0x2CEDDAA8, 0x3FD1FE72, 0x4C70F697, 0x504870D9, 0x58882776, 0x5F161BE1, 0x638B5A04, 0x69826357, 0xC989B7CA, 0xF5D36C70),
    "Hurricane": (0x03653F47, 0x2392C7AC, 0x320D0951),
    "Misty": (0x098EF45B, 0x536616C0, 0x5974E8E5, 0x600EB461, 0x649B7554, 0x75565573, 0x839EF13C, 0x9B48E592, 0xA8ABA221),
    "Overcast": (0x0F245231, 0x19D4F1D9, 0x1A562D08, 0x338D5A98, 0x4329EF95, 0x5EBC0DF0, 0xBB898D2D, 0xBCA2F75C, 0xCC230BC1, 0xCD489A71, 0xEB89E1AB, 0xFFC32DA9),
    "Partly Cloudy": (0x1CC021E0, 0x3A56B2B2, 0x43F7D610, 0x4C624F34, 0x5D5771EB, 0x5F207315, 0x6C34436A, 0x7CA23E01, 0x84AFB8DC, 0xA16949BE, 0xA3B49346, 0xA710CC6B, 0xAAF11679, 0xB6FBE7B4, 0xC1806B5A, 0xD544E88C, 0xD8EB1714, 0xE606165B, 0xEB29AE48, 0xF0D2DFEE, 0xF54C62EE),
    "Rain": (0x2F55E2BE, 0x2FA24E77, 0x53C9E2F1, 0x54A69840, 0xB277204A),
    "Sandstorm": (0xB17F6111,),
    "Showers": (0x01596B6E, 0x09A18F8E, 0x15E652CD, 0x28591695, 0x29FEDF36, 0x33001E02, 0x36B0AE4D, 0x4049FA3A, 0x414EA9A1, 0x45FE30AC, 0x4686F736, 0x8A190DDB, 0x8A3BC54C, 0x92B2C984, 0xABF218CE, 0xC804E97E, 0xC9FDCC1F, 0xD7247F6A, 0xE72679D5, 0xFB24BC2D, 0xFFD5D8B7),
    "Sunny": (0x065B91AE, 0x57F53C65, 0x5C46EF51, 0x614A1F91, 0x73E28C8A, 0x939FDE02),
    "Thunderstorm": (0x12704DF4, 0x437DDD7D, 0x5B0FC684, 0x65579A43, 0x770D508E, 0x7C1C4A13, 0x84FD42DC, 0xB677829F, 0xCAE7FD46, 0xCE56F454, 0xCF40F840, 0xD3219601, 0xFA4D667F),
    "Tropical Storm": (0x06695AA4, 0x0B40AF36, 0x48277893),
}
WEATHER_BY_HASH: dict[int, str] = {h: lbl for lbl, hs in WEATHER_GROUPS.items() for h in hs}


def lookup_weather(weather_hash: Any) -> str:
    try:
        h = int(weather_hash or 0) & 0xFFFFFFFF
    except (TypeError, ValueError):
        return ""
    return WEATHER_BY_HASH.get(h, "") if h else ""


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
    vehicles: Optional[dict[str, tuple[str, str]]] = None,
    map_regions: Optional[list[tuple[str, int, str, tuple[float, float, float, float], list[tuple[float, float]]]]] = None,
    detected_runner: Optional[str] = None,
    runners_cfg: Optional[dict[str, Any]] = None,
) -> Optional[dict[str, Any]]:
    if not display_cfg.get("enabled", True):
        return None

    is_demo = bool(vise_live and vise_live.get("demo"))
    show_mission = bool(display_cfg.get("show_mission", True))
    show_progress = bool(display_cfg.get("show_progress", True)) or (is_demo and bool(vise_live and vise_live.get("demo_show_progress")))
    show_location = bool(display_cfg.get("show_location", True))
    show_precise = bool(display_cfg.get("show_precise_location", True))
    show_character = bool(display_cfg.get("show_character", True)) or (is_demo and bool(vise_live and vise_live.get("demo_show_character")))
    show_activity = bool(display_cfg.get("show_activity", True))
    show_vehicle = bool(display_cfg.get("show_vehicle", True))
    show_menu_state = bool(display_cfg.get("show_menu_state", True))
    show_wanted = bool(display_cfg.get("show_wanted", True))
    show_radio = bool(display_cfg.get("show_radio", False)) or (is_demo and bool(vise_live and vise_live.get("demo_show_radio")))
    radio_listening_mode = bool(display_cfg.get("radio_listening_mode", False)) or (is_demo and bool(vise_live and vise_live.get("demo_listening_mode")))
    radio_station_icon = bool(display_cfg.get("radio_station_icon", False)) or (is_demo and bool(vise_live and vise_live.get("demo_radio_station_icon")))
    show_clock = bool(display_cfg.get("show_clock", False)) or (is_demo and bool(vise_live and vise_live.get("demo_show_clock")))
    use_12h_clock = bool(display_cfg.get("use_12h_clock", True))
    show_weather = bool(display_cfg.get("show_weather", False)) or (is_demo and bool(vise_live and vise_live.get("demo_show_weather")))
    show_speed = bool(display_cfg.get("show_speed", False)) or (is_demo and bool(vise_live and vise_live.get("demo_show_speed")))
    show_elapsed = bool(display_cfg.get("show_elapsed", True))
    use_mph = bool(display_cfg.get("use_mph", True))

    online = bool(vise_live and vise_live.get("online"))
    in_mission = bool(vise_live and vise_live.get("in_mission"))
    paused = bool(vise_live and vise_live.get("paused"))
    loading = bool(vise_live and vise_live.get("loading"))
    initial_loading = bool(vise_live and vise_live.get("initial_loading"))
    phone_open = bool(vise_live and vise_live.get("phone_open")) if online and vise_live else False
    on_call = bool(vise_live and vise_live.get("on_call")) if online and vise_live else False
    switching_char = bool(vise_live and vise_live.get("switching_char")) if online and vise_live else False
    wasted = bool(vise_live and vise_live.get("wasted")) if online and vise_live else False
    busted = bool(vise_live and vise_live.get("busted")) if online and vise_live else False
    in_shootout = bool(vise_live and vise_live.get("in_shootout")) if online and vise_live else False
    in_melee = bool(vise_live and vise_live.get("in_melee")) if online and vise_live else False
    minigame = str(vise_live.get("minigame", "")).strip() if online and vise_live else ""
    if minigame == "Watching TV" and in_mission:
        minigame = "On the JoySystem"
    weather_label = lookup_weather(vise_live.get("weather_hash", 0)) if (online and vise_live and show_weather) else ""
    radio_station = str(vise_live.get("radio_station", "")).strip() if online and vise_live else ""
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
    if online and vise_live and vise_live.get("in_vehicle") and vehicles:
        raw_vm = vise_live.get("vehicle_model")
        if isinstance(raw_vm, str):
            vm_key = raw_vm.strip().upper()
            if vm_key and vm_key in vehicles:
                veh_name, veh_verb = vehicles[vm_key]

    protagonist = str(vise_live.get("protagonist", "")).strip() if online and vise_live else ""
    together = bool(vise_live and vise_live.get("together")) if online and vise_live else False
    wanted = int(vise_live.get("wanted_level", 0) or 0) if online and vise_live else 0

    # Combine VISE + play.log activity (skip play.log override when a VISE Demo Preset is active)
    eff_log = None if is_demo else log_activity
    activity_label = ""
    if eff_log == "In a Cutscene":
        activity_label = "In a Cutscene"
    elif eff_log in ("Flying", "Riding as Passenger"):
        activity_label = eff_log
    elif veh_verb:
        activity_label = veh_verb
    elif online and vise_live and vise_live.get("activity"):
        activity_label = str(vise_live["activity"])
    elif eff_log:
        activity_label = eff_log

    save_mission = save_info.get("mission")
    completion_pct = save_info.get("completion_pct")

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

    precise_place: Optional[str] = None
    if show_location and show_precise and online and vise_live and places:
        if not bool(vise_live.get("in_vehicle")):
            try:
                px = float(vise_live.get("x", 0.0))
                py = float(vise_live.get("y", 0.0))
                pz = float(vise_live.get("z", 0.0))
                precise_place = lookup_precise_place(places, px, py, pz)
            except (TypeError, ValueError):
                precise_place = None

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
    elif show_activity and switching_char:
        details = "Switching Characters"
    elif show_activity and is_console_game:
        details = minigame
    elif show_activity and minigame:
        short_place = ""
        if show_location and precise_place:
            clean_p = PLACE_NAME_ALIASES.get(precise_place, precise_place)
            short_place = clean_p.split(" - ", 1)[0].strip() if " - " in clean_p else clean_p
        if short_place and " at " not in minigame and len(f"{minigame} at {short_place}") <= MAX_COMPACT_LINE + 4:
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
        elif show_activity and phone_open:
            details, short_place_details = _with_place("On the Phone")
        elif show_mission and online and in_mission:
            if show_location and precise_place:
                details = f"On a Mission at {format_precise_place(precise_place, region)}"
                short_place_details = f"On a Mission at {PLACE_NAME_ALIASES.get(precise_place, precise_place)}"
            elif show_location and region:
                details = f"On a Mission in {region}"
            else:
                details = "On a Mission"
        elif precise_place and activity_label not in ("Diving", "Swimming", "Boating", "Skydiving", "Parachuting", "Flying", "Riding", "Cycling"):
            details = f"At {format_precise_place(precise_place, region)}"
            short_place_details = f"At {PLACE_NAME_ALIASES.get(precise_place, precise_place)}"
        elif show_activity and show_vehicle and veh_name and activity_label != "Riding as Passenger":
            veh_phrase = format_vehicle_phrase(veh_verb or "Driving", veh_name)
            prep = "over" if veh_verb == "Flying" else "in"
            if show_location and region:
                # Avoid awkward double-"in" ("Boating in a Jetmax in Capri") by placing region on line 2
                full_veh = f"{veh_phrase} {prep} {region}"
                if veh_verb != "Boating" and len(full_veh) <= MAX_COMPACT_LINE:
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

    # --- Bottom line (state): ultra-clean story progress (+ overflow region / character / wanted / radio / clock) ---
    bot_parts: list[str] = []
    if region_moved_to_state and region:
        bot_parts.append(region)
    if char_moved_to_state and char_label:
        bot_parts.append(char_label)
    if show_mission and save_mission and show_progress and completion_pct is not None:
        bot_parts.append(f"{save_mission} ({completion_pct:.1f}%)")
    elif show_mission and save_mission:
        bot_parts.append(save_mission)
    elif show_progress and completion_pct is not None:
        bot_parts.append(f"{completion_pct:.1f}% Complete")

    if not in_menu_override and show_wanted and wanted > 0:
        stars = "★" * min(5, wanted)
        bot_parts.append(f"{stars} Wanted")

    if not in_menu_override and not wasted and not busted and (show_radio or radio_listening_mode) and radio_station:
        bot_parts.append(f"♪ {radio_station}")

    if show_clock and online and vise_live:
        ch = int(vise_live.get("clock_h", 0) or 0)
        cm = int(vise_live.get("clock_m", 0) or 0)
        bot_parts.append(format_clock(ch, cm, use_12h_clock))

    if not in_menu_override and show_weather and weather_label:
        bot_parts.append(weather_label)

    state = " • ".join(bot_parts) if bot_parts else None

    # Optional Discord "Listening to <Song>" mode when a titled radio song is playing
    listening_active = False
    song_info: Optional[tuple[str, str, float]] = None
    if radio_listening_mode and online and vise_live and not in_menu_override and not paused and not loading and not initial_loading and not wasted and not busted and not switching_char and activity_label != "In a Cutscene":
        song_info = lookup_radio_track(
            radio_tracks,
            vise_live.get("radio_track_hash", 0),
            vise_live.get("radio_song_text_hash", 0),
        )
        if song_info is not None:
            listening_active = True

    if listening_active and song_info is not None:
        song_title, song_artist, catalog_dur = song_info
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
        elif radio_station:
            activity["state"] = radio_station[:128]
        if show_elapsed:
            try:
                t_pos = float(vise_live.get("radio_track_time", 0.0) or 0.0) if vise_live else 0.0
                t_dur = float(vise_live.get("radio_track_duration", 0.0) or 0.0) if vise_live else 0.0
            except (TypeError, ValueError):
                t_pos, t_dur = 0.0, 0.0
            if t_dur <= 5.0 and catalog_dur > 5.0:
                t_dur = catalog_dur
            if t_dur > 5.0 and 0.0 <= t_pos <= (t_dur + 5.0):
                now_f = time.time()
                est_start = int(now_f - t_pos)
                est_end = int(est_start + t_dur)
                song_key = (song_title, song_artist, radio_station, is_demo)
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

    show_character_icon = bool(display_cfg.get("show_character_icon", True))
    demo_opt = vise_live.get("demo_icon_option") if (vise_live and vise_live.get("demo")) else None
    raw_opt = demo_opt if isinstance(demo_opt, (int, float)) and 1 <= int(demo_opt) <= 5 else display_cfg.get("icon_option", 1)
    icon_option = int(raw_opt) if isinstance(raw_opt, (int, float)) and 1 <= int(raw_opt) <= 5 else 1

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
    if listening_active and radio_station_icon and radio_station:
        rad_imgs = assets_cfg.get("radio_images") or {}
        slug = re.sub(r"[^a-z0-9]+", "_", radio_station.lower()).strip("_")
        chosen_large = str(rad_imgs.get(slug) or rad_imgs.get(radio_station) or "").strip()
    if not chosen_large and is_console_game and not in_menu_override:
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
        if r_img:
            chosen_large = r_img
            r_name = str(runner_meta.get("name") or detected_runner or "").strip()
            if r_name:
                large_hover = f"Running on {r_name} • Grand Theft Auto VI"
    if not chosen_large and icon_option == 5 and online and region and not in_menu_override and not is_console_game:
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
    if not chosen_large:
        idx_img = icon_option - 1 if 1 <= icon_option <= len(imgs) else 0
        chosen_large = imgs[idx_img] or next((x for x in imgs if x), "")
    if chosen_large:
        assets["large_image"] = chosen_large
        if listening_active:
            song_has_artist = bool(song_info and song_info[1])
            if radio_station and song_has_artist:
                large_hover = radio_station
            else:
                large_hover = "Grand Theft Auto VI Radio"
        if large_hover:
            assets["large_text"] = large_hover[:128]

    # Small image badge: Jason & Lucia duo when traveling together, else active character
    char_imgs = assets_cfg.get("character_images") or {}
    small_img = ""
    small_txt = ""
    if show_character_icon and protagonist.lower() in ("jason", "lucia"):
        if together:
            duo_img = str(char_imgs.get("together") or "").strip()
            if duo_img:
                small_img = duo_img
                small_txt = "Jason & Lucia together"
            else:
                small_img = str(char_imgs.get(protagonist.lower()) or "").strip()
                if small_img:
                    small_txt = "Jason & Lucia together"
        else:
            small_img = str(char_imgs.get(protagonist.lower()) or "").strip()
            if small_img:
                small_txt = f"Playing as {protagonist}"
    if not small_img:
        small_img = str(assets_cfg.get("fallback_small_image") or assets_cfg.get("small_image") or "").strip()
        small_txt = str(assets_cfg.get("fallback_small_text") or assets_cfg.get("small_text") or "").strip()
    if small_img:
        assets["small_image"] = small_img
        if small_txt:
            assets["small_text"] = small_txt[:128]

    if assets:
        activity["assets"] = assets

    if buttons_cfg and not (vise_live and vise_live.get("demo_hide_buttons")):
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
        valid_buttons: list[dict[str, str]] = []
        for idx, btn in enumerate(effective_buttons[:2]):
            if not btn_toggles[idx] or not isinstance(btn, dict):
                continue
            label = str(btn.get("label") or "").strip()[:32]
            url = str(btn.get("url") or "").strip()
            if label and url.startswith(("http://", "https://")) and "YOUR_USERNAME" not in url:
                valid_buttons.append({"label": label, "url": url})
        if valid_buttons:
            activity["buttons"] = valid_buttons

    return activity


# ---------------------------------------------------------------------------
# Interactive terminal config menu (`--config`)
# ---------------------------------------------------------------------------


SETTINGS_PRESETS: dict[str, dict[str, Any]] = {
    "default": {
        "show_mission": True, "show_progress": False, "show_location": True, "show_precise_location": True,
        "show_character": False, "show_character_icon": True, "icon_option": 1, "show_runner_logo": False,
        "show_activity": True, "show_vehicle": True, "show_menu_state": True, "show_button_1": True,
        "show_button_2": False, "button_2_use_runner": True, "show_wanted": True, "show_radio": True,
        "radio_listening_mode": True, "radio_station_icon": True, "show_clock": False, "use_12h_clock": True,
        "show_weather": False, "show_speed": False, "show_elapsed": True, "use_mph": True,
    },
    "minimal": {
        "show_mission": False, "show_progress": False, "show_location": True, "show_precise_location": False,
        "show_character": False, "show_character_icon": False, "icon_option": 1, "show_runner_logo": False,
        "show_activity": True, "show_vehicle": False, "show_menu_state": True, "show_button_1": False,
        "show_button_2": False, "button_2_use_runner": True, "show_wanted": False, "show_radio": False,
        "radio_listening_mode": False, "radio_station_icon": False, "show_clock": False, "use_12h_clock": True,
        "show_weather": False, "show_speed": False, "show_elapsed": True, "use_mph": True,
    },
    "max": {
        "show_mission": True, "show_progress": True, "show_location": True, "show_precise_location": True,
        "show_character": True, "show_character_icon": True, "icon_option": 5, "show_runner_logo": False,
        "show_activity": True, "show_vehicle": True, "show_menu_state": True, "show_button_1": True,
        "show_button_2": True, "button_2_use_runner": True, "show_wanted": True, "show_radio": True,
        "radio_listening_mode": True, "radio_station_icon": True, "show_clock": True, "use_12h_clock": True,
        "show_weather": True, "show_speed": True, "show_elapsed": True, "use_mph": True,
    },
    "streamer": {
        "show_mission": False, "show_progress": False, "show_location": True, "show_precise_location": False,
        "show_character": False, "show_character_icon": True, "icon_option": 1, "show_runner_logo": False,
        "show_activity": True, "show_vehicle": True, "show_menu_state": True, "show_button_1": True,
        "show_button_2": False, "button_2_use_runner": True, "show_wanted": True, "show_radio": False,
        "radio_listening_mode": False, "radio_station_icon": False, "show_clock": False, "use_12h_clock": True,
        "show_weather": False, "show_speed": False, "show_elapsed": True, "use_mph": True,
    },
}


def run_config_menu(config_path: Path) -> None:
    cfg = load_config(config_path)
    toggles = [
        ("enabled", "Enable Discord RPC"),
        ("show_mission", "Show Mission / Free Roam"),
        ("show_progress", "Show Story Progress %"),
        ("show_location", "Show World Location (Leonida Region)"),
        ("show_precise_location", "Show Precise Location (Houses, Shops & Landmarks)"),
        ("show_character", "Show Character Text (Jason / Lucia)"),
        ("show_character_icon", "Show Character Small Icon (Jason / Lucia)"),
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
        ("show_elapsed", "Show Elapsed Session Timer"),
        ("show_clock", "Show In-Game Clock"),
        ("use_12h_clock", "Clock Format: 12-Hour (off = 24-Hour)"),
        ("show_weather", "Show Live Leonida Weather"),
        ("show_speed", "Show Vehicle Speed"),
        ("use_mph", "Speed Units: MPH (off = KM/H)"),
    ]

    while True:
        assets = cfg["assets"]
        char_imgs = assets.setdefault("character_images", {"jason": "", "lucia": "", "together": ""})
        cur_opt = int(cfg["display"].get("icon_option", 1))
        if cur_opt not in (1, 2, 3, 4, 5):
            cur_opt = 1
        print("\n=== GTA VI Discord RPC Config ===")
        app_id = cfg.get("application_id") or "(NOT SET)"
        print(f"  [A] Discord Application ID   : {app_id}")
        print(f"  [I] GTA VI Icon Option 1     : {assets.get('large_image_1') or '(none)'}  [{assets.get('large_label_1', 'Full Logo')}]")
        print(f"  [O] GTA VI Icon Option 2     : {assets.get('large_image_2') or '(none)'}  [{assets.get('large_label_2', 'VI Logo')}]")
        print(f"  [P] GTA VI Icon Option 3     : {assets.get('large_image_3') or '(none)'}  [{assets.get('large_label_3', 'Cover Art')}]")
        print(f"  [K] GTA VI Icon Option 4     : {assets.get('large_image_4') or '(none)'}  [{assets.get('large_label_4', 'Mono VI')}]")
        opt_names = {1: "Full Logo", 2: "VI Logo", 3: "Cover Art", 4: "Mono VI", 5: "Dynamic Region Postcards"}
        print(f"  [C] Active Large Icon        : Option {cur_opt} ({opt_names.get(cur_opt)})  (cycle 1 -> 5)")
        print(f"  [T] Large Image hover text   : {assets.get('large_text') or '(none)'}")
        print(f"  [J] Jason small icon key/URL : {char_imgs.get('jason') or '(none)'}")
        print(f"  [L] Lucia small icon key/URL : {char_imgs.get('lucia') or '(none)'}")
        print(f"  [B] Both (Together) key/URL  : {char_imgs.get('together') or '(none)'}")
        btns = cfg.setdefault("buttons", [])
        b1 = btns[0] if len(btns) > 0 and isinstance(btns[0], dict) else {"label": "", "url": ""}
        b2 = btns[1] if len(btns) > 1 and isinstance(btns[1], dict) else {"label": "", "url": ""}
        print(f"  [U] Button 1                 : {b1.get('label') or '(none)'} -> {b1.get('url') or '(off)'}")
        print(f"  [V] Button 2                 : {b2.get('label') or '(none)'} -> {b2.get('url') or '(off)'}")
        print(f"  [M] Prefer in-game VISE menu toggles: {'ON' if cfg.get('prefer_ingame_menu_toggles', True) else 'OFF'}")
        print(f"  [W] Auto-check for updates   : {'ON' if cfg.get('check_updates', True) else 'OFF'}  (current: v{APP_VERSION})")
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
            print(f"  [ 1] [{val_en}] Enable Discord RPC")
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
                cfg["display"]["icon_option"] = (cur_opt % 5) + 1
                cfg["user_default_display"] = dict(cfg["display"])
            else:
                print("Switch preset to 'default' ([X]) to change individual icon settings.")
        elif choice == "t":
            assets["large_text"] = input("Enter large image hover text: ").strip()
        elif choice == "j":
            char_imgs["jason"] = input("Enter Jason small icon asset key or https:// URL (blank to clear): ").strip()
        elif choice == "l":
            char_imgs["lucia"] = input("Enter Lucia small icon asset key or https:// URL (blank to clear): ").strip()
        elif choice == "b":
            char_imgs["together"] = input("Enter Jason & Lucia (Together) small icon asset key or https:// URL (blank to clear): ").strip()
        elif choice in ("u", "v"):
            idx_b = 0 if choice == "u" else 1
            while len(btns) <= idx_b:
                btns.append({"label": "", "url": ""})
            lbl = input(f"Button {idx_b + 1} label (max 32 chars, blank to clear): ").strip()[:32]
            url = input(f"Button {idx_b + 1} https:// URL (blank to disable): ").strip() if lbl else ""
            btns[idx_b] = {"label": lbl, "url": url}
        elif choice == "m":
            cfg["prefer_ingame_menu_toggles"] = not cfg.get("prefer_ingame_menu_toggles", True)
        elif choice == "w":
            cfg["check_updates"] = not cfg.get("check_updates", True)
        elif choice == "x":
            p_choice = input("Preset [default / minimal / max / streamer]: ").strip().lower()
            if p_choice in SETTINGS_PRESETS:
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
                cfg["active_preset"] = p_choice
        elif choice == "r" and cur_preset == "default":
            confirm = input("Type 'RESET' to restore factory defaults (anything else cancels): ").strip()
            if confirm == "RESET":
                cfg["display"].update(SETTINGS_PRESETS["default"])
                cfg["user_default_display"] = dict(cfg["display"])
                print("Restored Default settings to factory values.")
            else:
                print("Cancelled.")
        elif choice.isdigit():
            n = int(choice)
            if n == 1:
                cfg["display"]["enabled"] = not cfg["display"].get("enabled", True)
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


def _read_update_state() -> dict[str, Any]:
    try:
        if UPDATE_STATE_PATH.exists():
            data = json.loads(UPDATE_STATE_PATH.read_text(encoding="utf-8-sig"))
            if isinstance(data, dict):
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


def _send_desktop_update_notice(latest: str, url: str) -> None:
    """Send a single quiet native desktop notification on Linux/SteamOS when available."""
    if sys.platform.startswith("linux") and shutil.which("notify-send"):
        try:
            subprocess.Popen(
                [
                    "notify-send",
                    "--app-name=GTA VI Rich Presence",
                    "GTA VI Rich Presence Update Available",
                    f"v{latest} is out (you have v{APP_VERSION}).\nDownload: {url}",
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except OSError:
            pass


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


def run_update_check_cli(open_browser: bool = False) -> int:
    print(f"GTA VI Discord Rich Presence v{APP_VERSION}")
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
        print("         How to update: download the release for your OS, extract it, and run install.cmd (Windows) or ./install.sh (Linux).")
        print("         Your config.json and VISE scripts folder are preserved automatically!")
        if open_browser:
            print("Opening release download page in your browser...")
            webbrowser.open(info["url"])
    else:
        print(f"[ok] You are up to date! (latest: v{info['latest']})")
        if open_browser:
            print(f"Releases page: {info['url']}")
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
    subprocess.run(["systemctl", "--user", "daemon-reload"], check=False)
    subprocess.run(["systemctl", "--user", "enable", "--now", "gta6-discord-rpc.service"], check=False)
    subprocess.run(["systemctl", "--user", "restart", "gta6-discord-rpc.service"], check=False)
    print(f"Installed and started {service_file}")
    print("Check status with: systemctl --user status gta6-discord-rpc.service")


def uninstall_autostart() -> None:
    if not sys.platform.startswith("linux"):
        return
    service_file = Path.home() / ".config" / "systemd" / "user" / "gta6-discord-rpc.service"
    subprocess.run(["systemctl", "--user", "disable", "--now", "gta6-discord-rpc.service"], check=False)
    if service_file.exists():
        service_file.unlink()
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


def run_status_diagnostics(config_path: Path) -> int:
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
    game_up, proc_start, runner_dirs, detected_runner = find_running_game(cfg.get("process_names", DEFAULT_CONFIG["process_names"]))
    vise_path = detect_vise_json(cfg["paths"].get("vise_json", "auto"), runner_dirs)
    if not detected_runner:
        detected_runner = infer_runner_id(set(), runner_dirs, vise_path)
    print(f"Game running: {game_up} (start_epoch={proc_start}, runner={detected_runner}, runner_dirs={[str(d) for d in runner_dirs]})")
    print(f"VISE JSON   : {vise_path} (exists={bool(vise_path and vise_path.is_file())})")
    if vise_path and vise_path.is_file():
        try:
            age = time.time() - vise_path.stat().st_mtime
        except OSError:
            age = -1.0
        vise_live, vise_overrides = read_vise_state(vise_path)
        print(f"  file age  : {age:.1f}s (stale if >30s)")
        print(f"  live state: {vise_live}")
        print(f"  overrides : {len(vise_overrides)} keys (prefer_ingame={cfg.get('prefer_ingame_menu_toggles', True)})")
    else:
        vise_live, vise_overrides = None, {}
    save_dirs = detect_larp_data_dirs(cfg["paths"].get("larp_data_dir", "auto"), vise_path, runner_dirs)
    save_info = read_latest_save_info(save_dirs)
    print(f"Save dirs   : {[str(d) for d in save_dirs]} (mission={save_info.get('mission')}, pct={save_info.get('completion_pct')})")
    play_log = detect_play_log(cfg["paths"].get("play_log", "auto"), vise_path, runner_dirs)
    print(f"play.log    : {play_log} (exists={bool(play_log and play_log.is_file())})")
    app_id = str(cfg.get("application_id", "")).strip()
    ipc = DiscordIPC(app_id, cfg["paths"].get("ipc_socket", "auto"))
    if ipc.connect():
        print(f"Discord IPC : CONNECTED ({ipc.connected_path})")
        ipc.close()
    else:
        print("Discord IPC : NOT CONNECTED (is Discord/Equibop/Vesktop open with arRPC enabled?)")
    places = load_places(SCRIPT_DIR / "places.json")
    radio_tracks = load_radio_tracks(SCRIPT_DIR / "radio_tracks.json")
    vehicles = load_vehicles(SCRIPT_DIR / "vehicles.json")
    map_regions = load_map_regions(SCRIPT_DIR / "map_regions.json")
    display_cfg = dict(cfg["display"])
    if cfg.get("prefer_ingame_menu_toggles", True) and vise_overrides:
        display_cfg.update(vise_overrides)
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
    )
    print(f"Preview RPC : {json.dumps(act)}")
    return 0


# ---------------------------------------------------------------------------
# Main watcher loop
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


def _stop_installed_instance(install_dir: Path) -> None:
    stop_file = install_dir / ".stop"
    probe = SingleInstanceLock()
    if probe.acquire():
        probe.release()
        stop_file.unlink(missing_ok=True)
        return
    install_dir.mkdir(parents=True, exist_ok=True)
    stop_file.write_text("stop\n", encoding="utf-8")
    deadline = time.monotonic() + 5.0
    while time.monotonic() < deadline:
        if probe.acquire():
            probe.release()
            break
        time.sleep(0.25)
    stop_file.unlink(missing_ok=True)


def _find_pythonw_exe() -> str:
    exe_dir = Path(sys.executable).resolve().parent
    sibling = exe_dir / "pythonw.exe"
    if sibling.is_file():
        return str(sibling)
    return shutil.which("pythonw") or sys.executable


def _install_windows_startup_shortcut(install_dir: Path, use_exe: bool) -> int:
    if sys.platform != "win32":
        return 1
    startup_lnk = _windows_startup_dir() / "GTA6-Discord-RPC.lnk"
    target = str(install_dir / "gta6_rpc.exe") if use_exe else _find_pythonw_exe()
    lnk_args = "" if use_exe else f'"{install_dir / "gta6_rpc.py"}"'
    _create_windows_shortcut(startup_lnk, target, lnk_args, install_dir, show_cmd=7)
    return 0


def _get_vise_scripts_dir(config_path: Path) -> Optional[Path]:
    if not config_path.is_file():
        return None
    try:
        cfg_data = json.loads(config_path.read_text(encoding="utf-8-sig"))
        vj = cfg_data.get("paths", {}).get("vise_json", "")
        if vj and vj != "auto":
            sd = Path(vj).parent.parent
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
    cmd = [str(install_dir / "gta6_rpc.exe")] if use_exe else [_find_pythonw_exe(), str(install_dir / "gta6_rpc.py")]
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


def main() -> int:
    parser = argparse.ArgumentParser(description="GTA VI Discord Rich Presence Bridge (VISE + LarpCity)")
    parser.add_argument("--version", action="store_true", help="Print installed version and exit")
    parser.add_argument("--check-update", action="store_true", help="Check GitHub for a newer release and exit")
    parser.add_argument("--update", action="store_true", help="Check for updates and open the download page if a newer version is out")
    parser.add_argument("--status", action="store_true", help="Print full diagnostic status (paths, VISE JSON, IPC) and exit")
    parser.add_argument("--config", action="store_true", help="Open interactive config menu")
    parser.add_argument("--config-file", type=Path, default=DEFAULT_CONFIG_PATH, help="Path to config.json")
    parser.add_argument("--test", action="store_true", help="Send a live test presence to Equibop/Discord for 15s")
    parser.add_argument("--verbose", "-v", action="store_true", help="Log presence updates to stdout")
    parser.add_argument("--install-autostart", action="store_true", help="Install Linux systemd user background service")
    parser.add_argument("--uninstall-autostart", action="store_true", help="Remove Linux systemd user background service")
    parser.add_argument("--stop", action="store_true", help="Stop any running Windows background instance")
    parser.add_argument("--install-startup", action="store_true", help="Create Windows Startup shortcut")
    parser.add_argument("--start", action="store_true", help="Start installed Windows background instance")
    parser.add_argument("--get-vise-dir", action="store_true", help="Print configured VISE scripts directory if present")
    parser.add_argument("--set-vise-json", default=None, help="Update paths.vise_json in installed config.json")
    args = parser.parse_args()

    if args.version:
        print(f"GTA VI Discord Rich Presence v{APP_VERSION}")
        return 0
    if args.check_update:
        return run_update_check_cli(open_browser=False)
    if args.update:
        return run_update_check_cli(open_browser=True)
    if args.status:
        return run_status_diagnostics(args.config_file)
    if args.config:
        run_config_menu(args.config_file)
        return 0
    if args.install_autostart:
        install_autostart(args.config_file)
        return 0
    if args.uninstall_autostart:
        uninstall_autostart()
        return 0
    if args.stop:
        _stop_installed_instance(_windows_install_dir())
        return 0
    if args.get_vise_dir:
        sd = _get_vise_scripts_dir(_windows_install_dir() / "config.json")
        if sd is not None:
            print(sd)
        return 0
    if args.set_vise_json is not None:
        return _set_vise_json_path(_windows_install_dir() / "config.json", args.set_vise_json)
    if args.install_startup:
        install_dir = _windows_install_dir()
        return _install_windows_startup_shortcut(install_dir, (install_dir / "gta6_rpc.exe").is_file())
    if args.start:
        install_dir = _windows_install_dir()
        return _start_windows_background(install_dir, (install_dir / "gta6_rpc.exe").is_file())

    cfg = load_config(args.config_file)
    app_id = str(cfg.get("application_id", "")).strip()
    if not app_id:
        print(
            f"[error] No Discord application_id set in {args.config_file}.\n"
            f"Run: python3 \"{Path(__file__).name}\" --config\n"
            "See README.md for 30-second steps to create a free Discord Application ID.",
            file=sys.stderr,
        )
        return 1

    ipc = DiscordIPC(app_id, cfg["paths"].get("ipc_socket", "auto"))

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

    running = True

    def _stop(_sig: int, _frame: Any) -> None:
        nonlocal running
        running = False

    signal.signal(signal.SIGINT, _stop)
    signal.signal(signal.SIGTERM, _stop)

    places = load_places(SCRIPT_DIR / "places.json")
    radio_tracks = load_radio_tracks(SCRIPT_DIR / "radio_tracks.json")
    vehicles = load_vehicles(SCRIPT_DIR / "vehicles.json")
    map_regions = load_map_regions(SCRIPT_DIR / "map_regions.json")
    track_clock: dict[str, Any] = {}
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
    SAVE_SCAN_INTERVAL_SEC: float = 15.0
    missed_game_polls: int = 0
    CLOSE_GRACE_POLLS = 3
    config_mtime = args.config_file.stat().st_mtime if args.config_file.exists() else 0.0

    if args.verbose:
        print(f"[info] Watching for GTA VI processes: {cfg['process_names']}")
        print(f"[info] VISE JSON : {init_vise}")
        print(f"[info] Save dirs : {[str(d) for d in detect_larp_data_dirs(cfg['paths'].get('larp_data_dir', 'auto'), init_vise)]}")
        print(f"[info] play.log  : {detect_play_log(cfg['paths'].get('play_log', 'auto'), init_vise)}")

    try:
        while running:
            stop_file = SCRIPT_DIR / ".stop"
            if stop_file.is_file():
                stop_file.unlink(missing_ok=True)
                break
            # Hot-reload config.json if edited externally
            try:
                mt = args.config_file.stat().st_mtime
                if mt != config_mtime:
                    config_mtime = mt
                    cfg = load_config(args.config_file)
                    new_id = str(cfg.get("application_id", "")).strip()
                    if new_id and new_id != ipc.client_id:
                        ipc.close()
                        ipc.client_id = new_id
                    last_payload_json = None
                    if args.verbose:
                        print("[info] Reloaded config.json")
            except OSError:
                pass

            poll_sec = max(1.0, float(cfg.get("poll_interval_sec", 2.5)))
            game_up, proc_start, runner_dirs, detected_runner = find_running_game(cfg.get("process_names", DEFAULT_CONFIG["process_names"]))

            if game_up is None:
                # Transient process scan failure; keep existing presence & timer intact
                time.sleep(poll_sec)
                continue

            if not game_up:
                saw_idle_before_launch = True
                if session_start is not None:
                    missed_game_polls += 1
                    if missed_game_polls < CLOSE_GRACE_POLLS:
                        time.sleep(poll_sec)
                        continue
                    if args.verbose:
                        print("[info] GTA VI closed; clearing Rich Presence")
                    if ipc.connected:
                        ipc.set_activity(None)
                        ipc.close()
                    session_start = None
                    session_vise_min_mtime = None
                    last_payload_json = None
                    last_activity_type = None
                    last_sent_at = 0.0
                    cooldown_until = 0.0
                    last_save_scan_at = 0.0
                    missed_game_polls = 0
                time.sleep(poll_sec)
                continue

            missed_game_polls = 0
            vise_path = detect_vise_json(cfg["paths"].get("vise_json", "auto"), runner_dirs)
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
                if args.verbose:
                    print(f"[info] GTA VI detected! Session start epoch={session_start}")

            vise_live, vise_overrides = read_vise_state(vise_path, min_mtime=session_vise_min_mtime)

            display_cfg = dict(cfg["display"])
            if cfg.get("prefer_ingame_menu_toggles", True) and vise_overrides:
                display_cfg.update(vise_overrides)

            now_mono = time.monotonic()
            if (now_mono - last_save_scan_at) >= SAVE_SCAN_INTERVAL_SEC or not save_info_cache:
                save_info_cache = read_latest_save_info(detect_larp_data_dirs(cfg["paths"].get("larp_data_dir", "auto"), vise_path, runner_dirs))
                last_save_scan_at = now_mono
            save_info = save_info_cache
            if not play_log_tailer.path or not play_log_tailer.path.is_file():
                found_log = detect_play_log(cfg["paths"].get("play_log", "auto"), vise_path, runner_dirs)
                if found_log and found_log.is_file():
                    play_log_tailer = PlayLogTailer(found_log)
            log_activity = play_log_tailer.poll(session_start=session_start)
            activity = build_activity(
                display_cfg,
                cfg["assets"],
                vise_live,
                save_info,
                log_activity,
                session_start,
                places,
                cfg.get("buttons"),
                vise_installed=is_vise_installed(vise_path),
                session_age_s=max(0.0, time.time() - session_start),
                radio_tracks=radio_tracks,
                track_clock=track_clock,
                vehicles=vehicles,
                map_regions=map_regions,
                detected_runner=detected_runner,
                runners_cfg=cfg.get("runners"),
            )

            # Detect crashed/closed Equibop/Discord immediately even when paused/idle
            if ipc.connected and not ipc.check_connection():
                last_payload_json = None
                last_activity_type = None
                if args.verbose:
                    print("[info] Equibop/Discord disconnected; waiting to reconnect (preserving session timer)")

            payload_json = json.dumps(activity, sort_keys=True)
            if activity is None:
                if ipc.connected and last_payload_json != "null":
                    ipc.set_activity(None)
                    last_payload_json = "null"
                    last_activity_type = None
                    last_sent_at = 0.0
                    cooldown_until = 0.0
                    if args.verbose:
                        print("[info] RPC paused via config/in-game toggle")
            else:
                if not ipc.connected:
                    if ipc.connect():
                        last_payload_json = None
                        last_activity_type = None
                        last_sent_at = 0.0
                        cooldown_until = 0.0
                        if args.verbose:
                            print(f"[info] Connected to IPC: {ipc.connected_path}")
                # Discord's official SET_ACTIVITY rate limit is 1 update per 15 seconds.
                # Sending faster causes Discord to drop updates AND causes arRPC/Equibop to
                # deduplicate identical retries (leaving presence stuck on the previous state).
                # Send immediately when >= 15s has elapsed since the last send, or hold pending
                # changes in our local queue until the 15s window opens so every final state lands.
                now = time.monotonic()
                heartbeat_sec = 45.0 if sys.platform == "win32" else 60.0
                changed = payload_json != last_payload_json
                can_send_now = last_sent_at == 0.0 or now >= cooldown_until
                need_heartbeat = (not changed) and last_sent_at > 0.0 and (now - last_sent_at) >= heartbeat_sec
                if ipc.connected and ((changed and can_send_now) or need_heartbeat):
                    new_type = int(activity.get("type", 0))
                    if last_activity_type is not None and new_type != last_activity_type:
                        # Clear before switching between Playing (0) and Listening (2) so
                        # Discord/Equibop/arRPC never leaves a second stale RPC card open.
                        ipc.set_activity(None)
                        time.sleep(0.2)
                    if ipc.set_activity(activity):
                        last_payload_json = payload_json
                        last_activity_type = new_type
                        last_sent_at = now
                        cooldown_until = now + 15.0
                        if args.verbose:
                            print(f"[rpc] {activity.get('details')} | {activity.get('state')}")
                    else:
                        last_payload_json = None
                        last_activity_type = None
                        last_sent_at = 0.0
                        cooldown_until = 0.0
                        if args.verbose:
                            print("[info] IPC send failed; will reconnect automatically (preserving session timer)")

            time.sleep(poll_sec)
    finally:
        if ipc.connected:
            ipc.set_activity(None)
            ipc.close()
        instance_lock.release()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
