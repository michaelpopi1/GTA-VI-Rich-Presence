#!/usr/bin/env bash
set -euo pipefail

INSTALL_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/gta6-discord-rpc"
SERVICE_FILE="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user/gta6-discord-rpc.service"

printf 'Uninstalling GTA VI Discord Rich Presence...\n'

if command -v systemctl >/dev/null 2>&1; then
  systemctl --user disable --now gta6-discord-rpc.service 2>/dev/null || true
fi
if [[ -f "$SERVICE_FILE" ]]; then
  rm -f "$SERVICE_FILE"
  command -v systemctl >/dev/null 2>&1 && systemctl --user daemon-reload 2>/dev/null || true
  printf '[ok] Removed %s\n' "$SERVICE_FILE"
fi

if [[ -f "$INSTALL_DIR/config.json" ]] && command -v python3 >/dev/null 2>&1; then
  LUAU_INSTALLED="$(python3 - "$INSTALL_DIR/config.json" <<'PY' || true
import json, pathlib, sys
try:
    d = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8-sig"))
    vj = d.get("paths", {}).get("vise_json", "")
    if vj and vj != "auto":
        p = pathlib.Path(vj).parent.parent / "discord_rpc.luau"
        if p.is_file():
            print(p)
except Exception:
    pass
PY
)"
  if [[ -n "$LUAU_INSTALLED" && -f "$LUAU_INSTALLED" ]]; then
    rm -f "$LUAU_INSTALLED"
    printf '[ok] Removed %s\n' "$LUAU_INSTALLED"
  fi
fi

if [[ -d "$INSTALL_DIR" ]]; then
  rm -rf "$INSTALL_DIR"
  printf '[ok] Removed %s\n' "$INSTALL_DIR"
fi

printf 'Uninstall complete.\n'
