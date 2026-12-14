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

APP_VERSION = "1.0.6"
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
        "vodka.exe",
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
        "large_text": "Grand Theft Auto VI",
        "character_images": {
            "jason": "jason",
            "lucia": "lucia",
            "together": "together",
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
    "display": {
        "enabled": True,
        "show_mission": True,
        "show_progress": True,
        "show_location": True,
        "show_precise_location": True,
        "show_character": True,
        "show_character_icon": True,
        "icon_option": 1,
        "show_activity": True,
        "show_menu_state": True,
        "show_button_1": True,
        "show_button_2": True,
        "show_wanted": True,
        "show_clock": False,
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
            return deep_merge(DEFAULT_CONFIG, raw)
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


def _win_find_running_game(target_set: set[str]) -> tuple[bool, Optional[int], list[Path]]:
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
    try:
        pe = PROCESSENTRY32W()
        pe.dwSize = ctypes.sizeof(PROCESSENTRY32W)
        ok = kernel32.Process32FirstW(snap, ctypes.byref(pe))
        while ok:
            exe_name = pe.szExeFile.lower()
            if exe_name in target_set:
                found = True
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
    return found, None, runner_dirs


def find_running_game(process_names: list[str]) -> tuple[Optional[bool], Optional[int], list[Path]]:
    """
    Returns (is_running_or_None_on_error, process_start_epoch_or_None, detected_runner_dirs).
    Uses exact executable basename matching so e.g. 'larp.exe' does not match 'cnf-larp.exe'.
    """
    target_set = {_extract_basename(n) for n in process_names if n and n.strip()}
    target_set.discard("")
    if not target_set:
        return False, None, []

    if sys.platform.startswith("linux"):
        proc = Path("/proc")
        boot_time = _linux_boot_time()
        earliest_start: Optional[int] = None
        found = False
        runner_dirs: list[Path] = []
        seen_dirs: set[str] = set()
        try:
            entries = list(proc.iterdir())
        except OSError:
            return None, None, []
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
                if matched:
                    found = True
                    st = _linux_proc_start_epoch(entry, boot_time)
                    if st is not None and (earliest_start is None or st < earliest_start):
                        earliest_start = st
            except OSError:
                continue
        return found, earliest_start, runner_dirs

    if sys.platform == "win32":
        try:
            return _win_find_running_game(target_set)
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
                for row in csv.reader(out.splitlines()):
                    if row and row[0].strip().lower() in target_set:
                        return True, None, []
                return False, None, []
            except Exception:
                # Transient scan failure: return None so caller does not drop presence/reset timer
                return None, None, []

    return False, None, []


# ---------------------------------------------------------------------------
# Read-only game state readers (VISE JSON, ASAV saves, play.log)
# ---------------------------------------------------------------------------


def read_vise_state(path: Optional[Path]) -> tuple[Optional[dict[str, Any]], dict[str, Any]]:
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
        "cfg_show_activity": "show_activity",
        "cfg_show_menu_state": "show_menu_state",
        "cfg_show_button_1": "show_button_1",
        "cfg_show_button_2": "show_button_2",
        "cfg_show_wanted": "show_wanted",
        "cfg_show_clock": "show_clock",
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
    if isinstance(icon_opt, (int, float)) and 1 <= int(icon_opt) <= 3:
        overrides["icon_option"] = int(icon_opt)

    # Treat VISE live state as stale if file hasn't updated in > 30s or active==False
    if live is not None:
        age = time.time() - path.stat().st_mtime
        if live.get("active") is False or age > 30.0:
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

    def poll(self) -> Optional[str]:
        if not self.path or not self.path.is_file():
            return None
        try:
            st = self.path.stat()
            inode = getattr(st, "st_ino", None)
            if inode != self.inode or st.st_size < self.offset:
                self.inode = inode
                # Start near tail on first attach (last 64 KiB) so we get recent seat state
                self.offset = max(0, st.st_size - 65536)
                self.activity = None
                self.cinematic = False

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
    max_xy: float = 45.0,
    max_z: float = 25.0,
) -> Optional[str]:
    if not places:
        return None
    best_name: Optional[str] = None
    best_score = float("inf")
    max_xy_sq = max_xy * max_xy
    for name, tier, px, py, pz in places:
        dx = x - px
        dy = y - py
        d2 = dx * dx + dy * dy
        if d2 > max_xy_sq:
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


def build_activity(
    display_cfg: dict[str, Any],
    assets_cfg: dict[str, Any],
    vise_live: Optional[dict[str, Any]],
    save_info: dict[str, Any],
    log_activity: Optional[str],
    session_start: int,
    places: Optional[list[tuple[str, int, float, float, float]]] = None,
    buttons_cfg: Optional[list[dict[str, Any]]] = None,
) -> Optional[dict[str, Any]]:
    if not display_cfg.get("enabled", True):
        return None

    show_mission = bool(display_cfg.get("show_mission", True))
    show_progress = bool(display_cfg.get("show_progress", True))
    show_location = bool(display_cfg.get("show_location", True))
    show_precise = bool(display_cfg.get("show_precise_location", True))
    show_character = bool(display_cfg.get("show_character", True))
    show_activity = bool(display_cfg.get("show_activity", True))
    show_menu_state = bool(display_cfg.get("show_menu_state", True))
    show_wanted = bool(display_cfg.get("show_wanted", True))
    show_clock = bool(display_cfg.get("show_clock", False))
    show_speed = bool(display_cfg.get("show_speed", False))
    show_elapsed = bool(display_cfg.get("show_elapsed", True))
    use_mph = bool(display_cfg.get("use_mph", True))

    online = bool(vise_live and vise_live.get("online"))
    in_mission = bool(vise_live and vise_live.get("in_mission"))
    paused = bool(vise_live and vise_live.get("paused"))
    loading = bool(vise_live and vise_live.get("loading"))
    initial_loading = bool(vise_live and vise_live.get("initial_loading"))
    region = str(vise_live.get("region", "")).strip() if online and vise_live else ""
    protagonist = str(vise_live.get("protagonist", "")).strip() if online and vise_live else ""
    together = bool(vise_live and vise_live.get("together")) if online and vise_live else False
    wanted = int(vise_live.get("wanted_level", 0) or 0) if online and vise_live else 0

    # Combine VISE + play.log activity (skip play.log override when a VISE Demo Preset is active)
    is_demo = bool(vise_live and vise_live.get("demo"))
    eff_log = None if is_demo else log_activity
    activity_label = ""
    if eff_log == "In a Cutscene":
        activity_label = "In a Cutscene"
    elif eff_log in ("Flying", "Riding as Passenger"):
        activity_label = eff_log
    elif online and vise_live and vise_live.get("activity"):
        activity_label = str(vise_live["activity"])
    elif eff_log:
        activity_label = eff_log

    save_mission = save_info.get("mission")
    completion_pct = save_info.get("completion_pct")

    # --- Top line (details): In Menu / Loading OR natural "Exploring Vice Keys as Jason" ---
    # Only show "Main Menu / Loading" when VISE explicitly reports not-in-world or initial loading;
    # never trap no-VISE / unconfigured setups on "Main Menu / Loading" forever.
    in_main_or_boot = vise_live is not None and (not online or initial_loading)
    in_menu_override = show_menu_state and (in_main_or_boot or loading or paused)
    char_label = ("Jason & Lucia" if together else protagonist) if (
        show_character and protagonist and protagonist not in ("Unknown", "None", "Offline")
    ) else ""

    precise_place: Optional[str] = None
    if show_location and show_precise and online and vise_live and places:
        in_veh = bool(vise_live.get("in_vehicle"))
        spd_mph = float(vise_live.get("speed_mph", 0) or 0)
        if (not in_veh) or spd_mph <= 15.0:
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

    if show_menu_state and in_main_or_boot:
        details = "Main Menu / Loading"
    elif show_menu_state and loading:
        details = "Loading Screen"
    elif show_menu_state and paused:
        details = "In Menu"
    elif show_activity and activity_label == "In a Cutscene":
        details = "In a Cutscene"
    else:
        short_place_details: Optional[str] = None
        if show_mission and online and in_mission:
            if show_location and precise_place:
                details = f"On a Mission at {format_precise_place(precise_place, region)}"
                short_place_details = f"On a Mission at {PLACE_NAME_ALIASES.get(precise_place, precise_place)}"
            elif show_location and region:
                details = f"On a Mission in {region}"
            else:
                details = "On a Mission"
        elif precise_place:
            details = f"At {format_precise_place(precise_place, region)}"
            short_place_details = f"At {PLACE_NAME_ALIASES.get(precise_place, precise_place)}"
        elif show_activity and activity_label:
            if show_location and region:
                if activity_label == "Flying":
                    details = f"Flying over {region}"
                elif activity_label == "Driving":
                    details = f"Driving in {region}"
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

        if char_label:
            with_char = f"{details} as {char_label}"
            if len(with_char) <= MAX_COMPACT_LINE:
                details = with_char
            elif short_place_details and len(f"{short_place_details} as {char_label}") <= MAX_COMPACT_LINE:
                details = f"{short_place_details} as {char_label}"
            else:
                char_moved_to_state = True

    if not in_menu_override and show_speed and show_activity and online and vise_live and vise_live.get("in_vehicle"):
        spd = vise_live.get("speed_mph", 0) if use_mph else vise_live.get("speed_kph", 0)
        unit = "MPH" if use_mph else "KM/H"
        details = f"{details} ({spd} {unit})"

    # --- Bottom line (state): ultra-clean story progress (+ overflow character / wanted / clock) ---
    bot_parts: list[str] = []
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

    if show_clock and online and vise_live:
        ch = int(vise_live.get("clock_h", 0) or 0)
        cm = int(vise_live.get("clock_m", 0) or 0)
        bot_parts.append(f"{ch:02d}:{cm:02d}")

    state = " • ".join(bot_parts) if bot_parts else None

    activity: dict[str, Any] = {
        "details": details[:128],
    }
    if state:
        activity["state"] = state[:128]
    if show_elapsed:
        activity["timestamps"] = {"start": session_start}

    show_character_icon = bool(display_cfg.get("show_character_icon", True))
    demo_opt = vise_live.get("demo_icon_option") if (vise_live and vise_live.get("demo")) else None
    raw_opt = demo_opt if isinstance(demo_opt, (int, float)) and 1 <= int(demo_opt) <= 3 else display_cfg.get("icon_option", 1)
    icon_option = int(raw_opt) if isinstance(raw_opt, (int, float)) and 1 <= int(raw_opt) <= 3 else 1

    assets: dict[str, str] = {}
    imgs = [
        str(assets_cfg.get("large_image_1") or assets_cfg.get("large_image") or "").strip(),
        str(assets_cfg.get("large_image_2") or "").strip(),
        str(assets_cfg.get("large_image_3") or "").strip(),
    ]
    chosen_large = imgs[icon_option - 1] or next((x for x in imgs if x), "")
    if chosen_large:
        assets["large_image"] = chosen_large
        if assets_cfg.get("large_text"):
            assets["large_text"] = str(assets_cfg["large_text"])[:128]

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
            bool(display_cfg.get("show_button_2", True)),
        ]
        valid_buttons: list[dict[str, str]] = []
        for idx, btn in enumerate(buttons_cfg[:2]):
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
        ("show_activity", "Show Activity (Driving / On Foot / Flying / Cutscene)"),
        ("show_menu_state", "Show Paused / Main Menu / Loading State"),
        ("show_button_1", "Show Profile Button 1 (Mod Link)"),
        ("show_button_2", "Show Profile Button 2 (VISE Link)"),
        ("show_wanted", "Show Wanted Stars"),
        ("show_elapsed", "Show Elapsed Session Timer"),
        ("show_clock", "Show In-Game Clock"),
        ("show_speed", "Show Vehicle Speed"),
        ("use_mph", "Speed Units: MPH (off = KM/H)"),
    ]

    while True:
        assets = cfg["assets"]
        char_imgs = assets.setdefault("character_images", {"jason": "", "lucia": "", "together": ""})
        cur_opt = int(cfg["display"].get("icon_option", 1))
        if cur_opt not in (1, 2, 3):
            cur_opt = 1
        print("\n=== GTA VI Discord RPC Config ===")
        app_id = cfg.get("application_id") or "(NOT SET)"
        print(f"  [A] Discord Application ID   : {app_id}")
        print(f"  [I] GTA VI Icon Option 1     : {assets.get('large_image_1') or '(none)'}  [{assets.get('large_label_1', 'Icon 1')}]")
        print(f"  [O] GTA VI Icon Option 2     : {assets.get('large_image_2') or '(none)'}  [{assets.get('large_label_2', 'Icon 2')}]")
        print(f"  [P] GTA VI Icon Option 3     : {assets.get('large_image_3') or '(none)'}  [{assets.get('large_label_3', 'Icon 3')}]")
        print(f"  [C] Active Large Icon        : Option {cur_opt}  (cycle 1 -> 2 -> 3)")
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
        cached_upd = read_cached_update()
        if cached_upd and cached_upd.get("update_available"):
            print(f"\n  *** Update available: v{cached_upd['latest']} (you have v{APP_VERSION}) ***")
            print(f"      Download: {cached_upd.get('url', RELEASES_PAGE_URL)}")
        print()
        for idx, (key, label) in enumerate(toggles, 1):
            val = "ON " if cfg["display"].get(key, False) else "OFF"
            print(f"  [{idx:2d}] [{val}] {label}")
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
        elif choice == "c":
            cfg["display"]["icon_option"] = (cur_opt % 3) + 1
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
        elif choice.isdigit():
            n = int(choice)
            if 1 <= n <= len(toggles):
                key, _ = toggles[n - 1]
                cfg["display"][key] = not cfg["display"].get(key, False)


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
    game_up, proc_start, runner_dirs = find_running_game(cfg.get("process_names", DEFAULT_CONFIG["process_names"]))
    print(f"Game running: {game_up} (start_epoch={proc_start}, runner_dirs={[str(d) for d in runner_dirs]})")
    vise_path = detect_vise_json(cfg["paths"].get("vise_json", "auto"), runner_dirs)
    print(f"VISE JSON   : {vise_path} (exists={bool(vise_path and vise_path.is_file())})")
    if vise_path and vise_path.is_file():
        age = time.time() - vise_path.stat().st_mtime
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
    display_cfg = dict(cfg["display"])
    if cfg.get("prefer_ingame_menu_toggles", True) and vise_overrides:
        display_cfg.update(vise_overrides)
    act = build_activity(display_cfg, cfg["assets"], vise_live, save_info, None, int(time.time()), places, cfg.get("buttons"))
    print(f"Preview RPC : {json.dumps(act)}")
    return 0


# ---------------------------------------------------------------------------
# Main watcher loop
# ---------------------------------------------------------------------------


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

    running = True

    def _stop(_sig: int, _frame: Any) -> None:
        nonlocal running
        running = False

    signal.signal(signal.SIGINT, _stop)
    signal.signal(signal.SIGTERM, _stop)

    places = load_places(SCRIPT_DIR / "places.json")
    init_vise = detect_vise_json(cfg["paths"].get("vise_json", "auto"))
    _, init_vise_overrides = read_vise_state(init_vise)
    play_log_tailer = PlayLogTailer(detect_play_log(cfg["paths"].get("play_log", "auto"), init_vise))
    start_background_update_check(cfg, verbose=args.verbose, vise_overrides=init_vise_overrides)
    session_start: Optional[int] = None
    last_payload_json: Optional[str] = None
    last_sent_at: float = 0.0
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
            game_up, proc_start, runner_dirs = find_running_game(cfg.get("process_names", DEFAULT_CONFIG["process_names"]))

            if game_up is None:
                # Transient process scan failure; keep existing presence & timer intact
                time.sleep(poll_sec)
                continue

            if not game_up:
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
                    last_payload_json = None
                    missed_game_polls = 0
                time.sleep(poll_sec)
                continue

            missed_game_polls = 0
            vise_path = detect_vise_json(cfg["paths"].get("vise_json", "auto"), runner_dirs)
            vise_live, vise_overrides = read_vise_state(vise_path)

            if session_start is None:
                if proc_start is not None:
                    session_start = proc_start
                elif vise_live and isinstance(vise_live.get("uptime_s"), (int, float)) and vise_live["uptime_s"] > 0:
                    session_start = int(time.time() - float(vise_live["uptime_s"]))
                else:
                    session_start = int(time.time())
                play_log_tailer = PlayLogTailer(detect_play_log(cfg["paths"].get("play_log", "auto"), vise_path, runner_dirs))
                if args.verbose:
                    print(f"[info] GTA VI detected! Session start epoch={session_start}")

            display_cfg = dict(cfg["display"])
            if cfg.get("prefer_ingame_menu_toggles", True) and vise_overrides:
                display_cfg.update(vise_overrides)

            save_info = read_latest_save_info(detect_larp_data_dirs(cfg["paths"].get("larp_data_dir", "auto"), vise_path, runner_dirs))
            if not play_log_tailer.path or not play_log_tailer.path.is_file():
                found_log = detect_play_log(cfg["paths"].get("play_log", "auto"), vise_path, runner_dirs)
                if found_log and found_log.is_file():
                    play_log_tailer = PlayLogTailer(found_log)
            log_activity = play_log_tailer.poll()
            activity = build_activity(
                display_cfg,
                cfg["assets"],
                vise_live,
                save_info,
                log_activity,
                session_start,
                places,
                cfg.get("buttons"),
            )

            # Detect crashed/closed Equibop/Discord immediately even when paused/idle
            if ipc.connected and not ipc.check_connection():
                last_payload_json = None
                if args.verbose:
                    print("[info] Equibop/Discord disconnected; waiting to reconnect (preserving session timer)")

            payload_json = json.dumps(activity, sort_keys=True)
            if activity is None:
                if ipc.connected and last_payload_json != "null":
                    ipc.set_activity(None)
                    last_payload_json = "null"
                    if args.verbose:
                        print("[info] RPC paused via config/in-game toggle")
            else:
                if not ipc.connected:
                    if ipc.connect():
                        last_payload_json = None
                        if args.verbose:
                            print(f"[info] Connected to IPC: {ipc.connected_path}")
                # On Linux, check_connection() detects disconnects immediately, so only send on actual changes.
                # On Windows named pipes, also re-send every 30s to detect silent disconnects.
                now = time.monotonic()
                need_heartbeat = sys.platform == "win32" and (now - last_sent_at) >= 30.0
                if ipc.connected and (payload_json != last_payload_json or need_heartbeat):
                    if ipc.set_activity(activity):
                        last_payload_json = payload_json
                        last_sent_at = now
                        if args.verbose:
                            print(f"[rpc] {activity.get('details')} | {activity.get('state')}")
                    else:
                        last_payload_json = None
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
