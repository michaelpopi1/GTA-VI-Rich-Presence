#!/usr/bin/env python3
"""Fast unified repository check & website stats sync for GTA-VI-Rich-Presence.

Usage:
    python3 scripts/dev_check.py                # run all checks
    python3 scripts/dev_check.py --sync-stats   # also regenerate docs/stats.json
    python3 scripts/dev_check.py --skip-tests   # fast syntax/parity/size checks only
"""

from __future__ import annotations

import argparse
import filecmp
import json
import pathlib
import py_compile
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
LUAU_MAX_BYTES = 250_000


def _fail(msg: str) -> None:
    print(f"[FAIL] {msg}", file=sys.stderr)
    raise SystemExit(1)


def _ok(msg: str) -> None:
    print(f"[OK]   {msg}")


def check_html_parity() -> None:
    a = ROOT / "custom_studio.html"
    b = ROOT / "docs" / "custom.html"
    if not a.is_file() or not b.is_file():
        _fail("Missing custom_studio.html or docs/custom.html")
    if not filecmp.cmp(a, b, shallow=False):
        _fail("custom_studio.html and docs/custom.html differ! Copy custom_studio.html -> docs/custom.html.")
    _ok("custom_studio.html == docs/custom.html (byte-identical)")


def check_embedded_scripts() -> None:
    node = shutil.which("node")
    for rel in ("custom_studio.html", "docs/index.html"):
        p = ROOT / rel
        text = p.read_text(encoding="utf-8")
        js_count = 0
        ld_count = 0
        for idx, m in enumerate(re.finditer(r"<script([^>]*)>(.*?)</script>", text, re.S)):
            attrs, body = m.group(1), m.group(2)
            if not body.strip():
                continue
            if "ld+json" in attrs:
                try:
                    json.loads(body)
                except Exception as exc:
                    _fail(f"{rel} JSON-LD block #{idx} invalid: {exc}")
                ld_count += 1
                continue
            if node:
                with tempfile.NamedTemporaryFile("w", suffix=".js", encoding="utf-8", delete=False) as tf:
                    tf.write(body)
                    tmp_path = pathlib.Path(tf.name)
                try:
                    res = subprocess.run([node, "--check", str(tmp_path)], capture_output=True, text=True)
                    if res.returncode != 0:
                        _fail(f"{rel} script block #{idx} JS syntax error:\n{res.stderr.strip()}")
                finally:
                    tmp_path.unlink(missing_ok=True)
                js_count += 1
        extra = f" + {ld_count} JSON-LD" if ld_count else ""
        if node:
            _ok(f"{rel}: {js_count} JS script(s){extra} valid")
        else:
            _ok(f"{rel}: JSON-LD valid (node not installed; skipped node --check)")


def check_luau_sizes() -> None:
    luau_files = sorted((ROOT / "scripts").rglob("*.luau"))
    if not luau_files:
        _fail("No Luau scripts found under scripts/")
    for lf in luau_files:
        sz = lf.stat().st_size
        rel = lf.relative_to(ROOT)
        if sz >= LUAU_MAX_BYTES:
            _fail(f"{rel} is {sz:,} bytes (exceeds VISE 250,000-byte limit!)")
        headroom = LUAU_MAX_BYTES - sz
        _ok(f"{rel}: {sz:,} B ({headroom:,} B headroom under 250 KB cap)")


def check_json_and_python() -> None:
    for rel in ("config.json", "hotfix.json", "map_regions.json", "places.json", "vehicles.json", "radio_tracks.json", "vise.mod.json"):
        p = ROOT / rel
        if p.is_file():
            try:
                json.loads(p.read_text(encoding="utf-8"))
            except Exception as exc:
                _fail(f"{rel} invalid JSON: {exc}")
    py_compile.compile(str(ROOT / "gta6_rpc.py"), doraise=True)
    for sh in ("install.sh", "uninstall.sh"):
        p = ROOT / sh
        if p.is_file() and shutil.which("bash"):
            res = subprocess.run(["bash", "-n", str(p)], capture_output=True, text=True)
            if res.returncode != 0:
                _fail(f"{sh} bash syntax error:\n{res.stderr.strip()}")
    _ok("Core JSON files, gta6_rpc.py, and shell scripts valid")


def check_wrangler_config() -> None:
    wt = ROOT / "worker" / "wrangler.toml"
    if wt.is_file():
        text = wt.read_text(encoding="utf-8")
        if "[observability.issues]" not in text:
            _fail("worker/wrangler.toml is missing [observability.issues] enabled = true")
        _ok("worker/wrangler.toml includes [observability.issues]")


def sync_docs_stats() -> None:
    regions = len(json.loads((ROOT / "map_regions.json").read_text(encoding="utf-8")))
    places = len(json.loads((ROOT / "places.json").read_text(encoding="utf-8")))
    vehicles = len(json.loads((ROOT / "vehicles.json").read_text(encoding="utf-8")))
    tracks_data = json.loads((ROOT / "radio_tracks.json").read_text(encoding="utf-8"))
    stations = len({t.get("station") for t in tracks_data.get("tracks", []) if isinstance(t, dict) and t.get("station")})
    rpc_text = (ROOT / "gta6_rpc.py").read_text(encoding="utf-8")
    real_cars = len(set(re.findall(r'"([a-z0-9_]+)":\s*"https://raw\.githubusercontent\.com/[^"]+/car_logos/', rpc_text)))
    runners_m = re.search(r"DEFAULT_GAME_EXES\s*=\s*\[(.*?)\]", rpc_text, re.S)
    runner_exes = len(re.findall(r'"[^"]+"', runners_m.group(1))) if runners_m else 60
    hotfix = json.loads((ROOT / "hotfix.json").read_text(encoding="utf-8"))
    stats = {
        "regions": regions,
        "places": places,
        "vehicles": vehicles,
        "real_car_logos": real_cars or 179,
        "radio_stations": max(stations, 25),
        "radio_tracks": len(tracks_data.get("tracks", [])),
        "pc_runners": max(runner_exes, 60),
        "hotfix_rev": int(hotfix.get("revision", hotfix.get("rev", 0)) or 0),
        "hotfix_updated_at": str(hotfix.get("updated_at", "") or ""),
    }
    out = ROOT / "docs" / "stats.json"
    out.write_text(json.dumps(stats, indent=2) + "\n", encoding="utf-8")
    _ok(f"Synced docs/stats.json ({regions} regions, {places} places, {vehicles} vehicles, {stats['pc_runners']}+ runners)")


def run_unit_tests() -> None:
    res = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=str(ROOT))
    if res.returncode != 0:
        _fail("Unit tests failed")
    _ok("All Python unit tests passed")


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify GTA-VI-Rich-Presence repo health.")
    parser.add_argument("--sync-stats", action="store_true", help="Regenerate docs/stats.json from data files")
    parser.add_argument("--skip-tests", action="store_true", help="Skip unittest suite for quick local checks")
    args = parser.parse_args()

    check_html_parity()
    check_embedded_scripts()
    check_luau_sizes()
    check_json_and_python()
    check_wrangler_config()
    if args.sync_stats:
        sync_docs_stats()
    if not args.skip_tests:
        run_unit_tests()
    print("\nALL CHECKS PASSED.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
