#!/usr/bin/env bash
set -euo pipefail

# One-click installer for GTA VI Discord Rich Presence (Linux / SteamOS)
# Usage: ./install.sh [--scripts-dir /path/to/VISE/scripts] [--no-vise] [--no-autostart] [--no-open]

SRC_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd -P)"
INSTALL_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/gta6-discord-rpc"
SCRIPTS_DIR=""
NO_VISE=0
NO_AUTOSTART=0
NO_OPEN=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    --scripts-dir)
      SCRIPTS_DIR="${2:-}"
      shift 2
      ;;
    --no-vise)
      NO_VISE=1
      shift
      ;;
    --no-autostart)
      NO_AUTOSTART=1
      shift
      ;;
    --no-open)
      NO_OPEN=1
      shift
      ;;
    -h|--help)
      cat <<'EOF'
Usage: ./install.sh [options]

Options:
  --scripts-dir <dir>   Path to your VISE scripts/ folder (e.g. Larp/bin/scripts)
  --no-vise             Install bridge only (no-VISE fallback: saves + play.log)
  --no-autostart        Do not install systemd --user background autostart
  --no-open             Skip the prompt to open the browser Web Dashboard after install
  -h, --help            Show this help message
EOF
      exit 0
      ;;
    *)
      printf 'Unknown argument: %s\n' "$1" >&2
      exit 1
      ;;
  esac
done

if ! command -v python3 >/dev/null 2>&1; then
  printf 'error: python3 is required.\n' >&2
  exit 1
fi

printf '\n=== GTA VI Discord Rich Presence Installer (Linux / SteamOS) ===\n\n'

# Resolve Luau source file
LUAU_SRC=""
if [[ -f "$SRC_DIR/scripts/discord_rpc.luau" ]]; then
  LUAU_SRC="$SRC_DIR/scripts/discord_rpc.luau"
elif [[ -f "$SRC_DIR/../bin/scripts/discord_rpc.luau" ]]; then
  LUAU_SRC="$SRC_DIR/../bin/scripts/discord_rpc.luau"
fi

# Auto-detect VISE scripts/ folders if not specified (supports Americas Launcher, Vodka Continued, Darner, Coroq, Larp, PengVIn, etc.)
TARGET_SCRIPTS_DIRS=()
if [[ "$NO_VISE" -eq 0 && -z "$SCRIPTS_DIR" ]]; then
  CANDIDATES=()
  add_candidate() {
    local dir="$1"
    [[ -n "$dir" && -d "$dir" ]] || return 0
    local resolved
    resolved="$(cd "$dir" && pwd -P)" || return 0
    local existing
    for existing in ${CANDIDATES[@]+"${CANDIDATES[@]}"}; do
      [[ "$existing" == "$resolved" ]] && return 0
    done
    CANDIDATES+=("$resolved")
  }

  if [[ -f "$SRC_DIR/gta6_rpc.py" ]]; then
    while IFS= read -r det_line; do
      add_candidate "$det_line"
    done < <(python3 "$SRC_DIR/gta6_rpc.py" --list-vise-dirs --config-file "$INSTALL_DIR/config.json" 2>/dev/null || true)
  fi

  if [[ -f "$INSTALL_DIR/config.json" ]]; then
    PREV_SCRIPTS="$(python3 - "$INSTALL_DIR/config.json" <<'PY' || true
import json, pathlib, sys
try:
    d = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8-sig"))
    vj = str(d.get("paths", {}).get("vise_json", "")).strip()
    if vj and vj != "auto":
        sd = pathlib.Path(vj).expanduser().parent.parent
        if sd.is_dir():
            print(sd.resolve())
except Exception:
    pass
PY
)"
    add_candidate "$PREV_SCRIPTS"
  fi
  for p in \
    "$SRC_DIR/../bin/scripts" \
    "${XDG_DATA_HOME:-$HOME/.local/share}/vodka-continued/scripts" \
    "${XDG_DATA_HOME:-$HOME/.local/share}/vodka/scripts" \
    "${XDG_DATA_HOME:-$HOME/.local/share}/darner/scripts" \
    "${XDG_DATA_HOME:-$HOME/.local/share}/PengVIn/mods"/*/scripts \
    "${XDG_DATA_HOME:-$HOME/.local/share}/PengVIn/scripts" \
    "${XDG_DATA_HOME:-$HOME/.local/share}/warp-hustler/program/scripts" \
    "${XDG_DATA_HOME:-$HOME/.local/share}/vesper/scripts" \
    "${XDG_DATA_HOME:-$HOME/.local/share}/xmem/scripts" \
    "/opt/xmem/scripts" \
    "$HOME/Games"/*/LarpMoreBetter*/bin/scripts \
    "$HOME/Games"/*/Larp/bin/scripts \
    "$HOME/Games"/*/*/Larp/bin/scripts \
    "$HOME/Games"/*/Anachronic*/bin/scripts \
    "$HOME/Games"/*/Clancy/bin/scripts \
    "$HOME/Games"/*/clancy/bin/scripts \
    "$HOME/Games"/*/Coroq*/VISE-Hook/scripts \
    "$HOME/Games"/*/Kelvaroq*/VISE-Hook/scripts \
    "$HOME/Games"/*/Kelvaroq/bin/native/scripts \
    "$HOME/Games"/*/Polka*/bin/scripts \
    "$HOME/Games"/*/Nerr*/runtime/bin/scripts \
    "$HOME/Games"/*/HustlerAMD*/amd/scripts \
    "$HOME/Games"/*/Hustler*/bin/scripts \
    "$HOME/Games"/*/LarpSandwich*/bin/scripts \
    "$HOME/Games"/*/Darner*/bin/scripts \
    "$HOME/Games"/*/Darner*/native/scripts \
    "$HOME/Games"/*/Darner*/scripts \
    "$HOME/Games"/*/*/native/scripts \
    "$HOME/Games"/*/vodka-continued*/scripts \
    "$HOME/Games"/*/VodkaContinued*/scripts \
    "$HOME/Games"/*/tequila*/scripts \
    "$HOME/Games"/*/Tequila*/scripts \
    "$HOME/Games"/*/CoinTosser*/bin/scripts \
    "$HOME/Games"/*/VIctory/bin/scripts \
    "$HOME/Games"/*/Vesper/scripts \
    "$HOME/Games"/*/xmem/scripts \
    "$HOME/Games"/*/bin/scripts; do
    if [[ -d "$p" && ( -f "$p/../vise_core.dll" || -f "$p/../vise_kelvaroq_hook.dll" || -f "$p/../libvise_core.so" || -f "$p/../libvise.so" || -d "$p/lib" ) ]]; then
      add_candidate "$p"
    fi
  done

  if [[ "${#CANDIDATES[@]}" -gt 1 ]]; then
    printf 'Detected %d VISE runner folders:\n' "${#CANDIDATES[@]}"
    for i in "${!CANDIDATES[@]}"; do
      printf '  [%d] %s\n' "$((i + 1))" "${CANDIDATES[$i]}"
    done
    read -r -p "Install to ALL detected runners [A] (recommended), pick a number [1-${#CANDIDATES[@]}], paste a path, or \"none\": " ans || ans=""
    case "${ans,,}" in
      ""|a|all|y|yes)
        TARGET_SCRIPTS_DIRS=("${CANDIDATES[@]}")
        ;;
      none|no-vise)
        NO_VISE=1
        ;;
      *)
        if [[ "$ans" =~ ^[0-9]+$ ]] && (( ans >= 1 && ans <= ${#CANDIDATES[@]} )); then
          TARGET_SCRIPTS_DIRS=("${CANDIDATES[$((ans - 1))]}")
        else
          ans="${ans%\"}"
          ans="${ans#\"}"
          ans="${ans%\'}"
          ans="${ans#\'}"
          if [[ -n "$ans" ]]; then
            TARGET_SCRIPTS_DIRS=("$ans")
          else
            NO_VISE=1
          fi
        fi
        ;;
    esac
  elif [[ "${#CANDIDATES[@]}" -eq 1 ]]; then
    DETECTED="${CANDIDATES[0]}"
    printf 'Detected VISE scripts folder:\n  %s\n' "$DETECTED"
    read -r -p 'Use this folder? [Y/n] (or type another path, or "none" for no-VISE mode): ' ans || ans=""
    case "${ans,,}" in
      ""|y|yes)
        TARGET_SCRIPTS_DIRS=("$DETECTED")
        ;;
      none|no-vise)
        NO_VISE=1
        ;;
      n|no)
        read -r -p 'Enter path to your VISE scripts/ folder (leave blank for no-VISE mode): ' custom || custom=""
        custom="${custom%\"}"
        custom="${custom#\"}"
        custom="${custom%\'}"
        custom="${custom#\'}"
        if [[ -n "$custom" ]]; then
          TARGET_SCRIPTS_DIRS=("$custom")
        else
          NO_VISE=1
        fi
        ;;
      *)
        ans="${ans%\"}"
        ans="${ans#\"}"
        ans="${ans%\'}"
        ans="${ans#\'}"
        TARGET_SCRIPTS_DIRS=("$ans")
        ;;
    esac
  else
    printf 'Could not auto-detect a VISE scripts/ folder.\n'
    read -r -p 'Paste path to your VISE scripts/ folder (or press Enter for no-VISE fallback mode): ' custom || custom=""
    custom="${custom%\"}"
    custom="${custom#\"}"
    custom="${custom%\'}"
    custom="${custom#\'}"
    if [[ -n "$custom" ]]; then
      TARGET_SCRIPTS_DIRS=("$custom")
    else
      NO_VISE=1
    fi
  fi
elif [[ "$NO_VISE" -eq 0 && -n "$SCRIPTS_DIR" ]]; then
  TARGET_SCRIPTS_DIRS=("$SCRIPTS_DIR")
fi

# Install bridge files into persistent user data dir so deleting Downloads won't break autostart
mkdir -p "$INSTALL_DIR"
cp "$SRC_DIR/gta6_rpc.py" "$INSTALL_DIR/gta6_rpc.py"
chmod +x "$INSTALL_DIR/gta6_rpc.py"
if [[ -f "$SRC_DIR/places.json" ]]; then
  cp "$SRC_DIR/places.json" "$INSTALL_DIR/places.json"
fi
if [[ -f "$SRC_DIR/radio_tracks.json" ]]; then
  cp "$SRC_DIR/radio_tracks.json" "$INSTALL_DIR/radio_tracks.json"
fi
if [[ -f "$SRC_DIR/vehicles.json" ]]; then
  cp "$SRC_DIR/vehicles.json" "$INSTALL_DIR/vehicles.json"
fi
if [[ -f "$SRC_DIR/map_regions.json" ]]; then
  cp "$SRC_DIR/map_regions.json" "$INSTALL_DIR/map_regions.json"
fi
if [[ -f "$SRC_DIR/custom_studio.html" ]]; then
  cp "$SRC_DIR/custom_studio.html" "$INSTALL_DIR/custom_studio.html"
fi
if [[ -f "$SRC_DIR/scripts/discord_rpc_logo.png" ]]; then
  cp "$SRC_DIR/scripts/discord_rpc_logo.png" "$INSTALL_DIR/discord_rpc_logo.png"
fi
if [[ -f "$SRC_DIR/scripts/discord_rpc_logo_clean.png" ]]; then
  cp "$SRC_DIR/scripts/discord_rpc_logo_clean.png" "$INSTALL_DIR/discord_rpc_logo_clean.png"
fi
if [[ -f "$SRC_DIR/scripts/discord_rpc_preview.png" ]]; then
  cp "$SRC_DIR/scripts/discord_rpc_preview.png" "$INSTALL_DIR/discord_rpc_preview.png"
fi
if [[ -f "$SRC_DIR/scripts/discord_rpc_bg_rain.png" ]]; then
  cp "$SRC_DIR/scripts/discord_rpc_bg_rain.png" "$INSTALL_DIR/discord_rpc_bg_rain.png"
fi
# Mirror scripts/ bundle into $INSTALL_DIR/scripts so Web Studio can 1-click install to other runners later
if [[ -d "$SRC_DIR/scripts" ]]; then
  mkdir -p "$INSTALL_DIR/scripts/lib" "$INSTALL_DIR/scripts/discord_rpc_sfx"
  for f in discord_rpc.luau discord_rpc_logo.png discord_rpc_logo_clean.png discord_rpc_bg_rain.png discord_rpc_bg_rain_blur.png discord_rpc_preview.png; do
    [[ -f "$SRC_DIR/scripts/$f" ]] && cp "$SRC_DIR/scripts/$f" "$INSTALL_DIR/scripts/$f"
  done
  for modf in "$SRC_DIR/scripts/lib/"*.luau; do
    [[ -f "$modf" ]] || continue
    modb="$(basename "$modf")"
    if [[ "$modb" == "discord_rpc_web_prefs.luau" && -f "$INSTALL_DIR/scripts/lib/$modb" ]]; then
      continue
    fi
    cp "$modf" "$INSTALL_DIR/scripts/lib/$modb"
  done
  cp "$SRC_DIR/scripts/discord_rpc_sfx/"*.wav "$INSTALL_DIR/scripts/discord_rpc_sfx/" 2>/dev/null || true
fi
if [[ ! -f "$INSTALL_DIR/config.json" ]]; then
  cp "$SRC_DIR/config.json" "$INSTALL_DIR/config.json"
else
  printf 'Keeping existing %s/config.json\n' "$INSTALL_DIR"
fi

# Install Luau script into one or all selected VISE runner folders
install_to_scripts_dir() {
  local sdir="${1%/}"
  if [[ -d "$sdir/VISE-Hook/scripts" || -f "$sdir/VISE-Hook/vise_kelvaroq_hook.dll" ]]; then
    sdir="$sdir/VISE-Hook/scripts"
  elif [[ -f "$sdir/vise_kelvaroq_hook.dll" || -f "$sdir/vise_core.dll" ]]; then
    sdir="$sdir/scripts"
  elif [[ -d "$sdir/bin/scripts" ]]; then
    sdir="$sdir/bin/scripts"
  elif [[ -d "$sdir/bin/native/scripts" ]]; then
    sdir="$sdir/bin/native/scripts"
  elif [[ -f "$sdir/Coroq.exe" || -f "$sdir/native/coroq-engine.exe" || -f "$sdir/native/coroq-engine-znver4.exe" || -f "$sdir/native/coroq-engine-znver5.exe" ]]; then
    sdir="$sdir/VISE-Hook/scripts"
  elif [[ -f "$sdir/coroq-engine.exe" || -f "$sdir/coroq-engine-znver4.exe" || -f "$sdir/coroq-engine-znver5.exe" ]]; then
    sdir="$sdir/../VISE-Hook/scripts"
  elif [[ -f "$sdir/Nerr.exe" || -f "$sdir/runtime/bin/hustler_game.dll" ]]; then
    sdir="$sdir/runtime/bin/scripts"
  elif [[ -f "$sdir/HustlerAMD.exe" || -f "$sdir/amd/hustler_game.dll" ]]; then
    sdir="$sdir/amd/scripts"
  elif [[ -f "$sdir/Anachronic.exe" || -f "$sdir/LarpSandwich.exe" || -f "$sdir/Polka.exe" || -f "$sdir/bin/clancy.exe" || -f "$sdir/bin/larp.exe" || -f "$sdir/bin/larp-znver5.exe" || -f "$sdir/bin/hustler_game.dll" || -f "$sdir/bin/polka_native.dll" || -f "$sdir/bin/darner_native.dll" || -f "$sdir/bin/vise_core.dll" ]]; then
    sdir="$sdir/bin/scripts"
  elif [[ -f "$sdir/bin/native/kelvaroq-engine.exe" || -f "$sdir/bin/native/vise_core.dll" ]]; then
    sdir="$sdir/bin/native/scripts"
  elif [[ -f "$sdir/darner.exe" && ( -f "$sdir/native/darner_native.dll" || -d "$sdir/native/scripts" ) ]]; then
    sdir="$sdir/native/scripts"
  elif [[ -f "$sdir/vodka-continued.exe" || -f "$sdir/vodka-continued-launcher.exe" || -f "$sdir/vodka.exe" || -f "$sdir/tequila.exe" || -f "$sdir/darner.exe" ]]; then
    sdir="$sdir/scripts"
  elif [[ -d "$sdir/scripts" && "${sdir##*/}" != "scripts" ]]; then
    sdir="$sdir/scripts"
  fi
  mkdir -p "$sdir"
  local sabs
  sabs="$(cd "$sdir" && pwd -P)"
  if [[ -n "$LUAU_SRC" ]]; then
    cp "$LUAU_SRC" "$sabs/discord_rpc.luau"
    printf '[ok] Installed VISE script -> %s/discord_rpc.luau\n' "$sabs"
  fi
  for f in discord_rpc_logo.png discord_rpc_logo_clean.png discord_rpc_bg_rain.png discord_rpc_bg_rain_blur.png discord_rpc_preview.png; do
    [[ -f "$SRC_DIR/scripts/$f" ]] && cp "$SRC_DIR/scripts/$f" "$sabs/$f"
  done
  if [[ -d "$SRC_DIR/scripts/lib" ]]; then
    mkdir -p "$sabs/lib"
    for modf in "$SRC_DIR/scripts/lib/"*.luau; do
      [[ -f "$modf" ]] || continue
      local modb
      modb="$(basename "$modf")"
      if [[ "$modb" == "discord_rpc_web_prefs.luau" && -f "$sabs/lib/$modb" ]]; then
        continue
      fi
      cp "$modf" "$sabs/lib/$modb"
    done
  fi
  if [[ -d "$SRC_DIR/scripts/discord_rpc_sfx" ]]; then
    mkdir -p "$sabs/discord_rpc_sfx"
    cp "$SRC_DIR/scripts/discord_rpc_sfx/"*.wav "$sabs/discord_rpc_sfx/" 2>/dev/null || true
  fi
  if [[ ! -f "$sabs/../vise_core.dll" && ! -f "$sabs/../vise_kelvaroq_hook.dll" && ! -f "$sabs/../libvise_core.so" && ! -f "$sabs/../libvise.so" ]]; then
    printf '[note] vise_core.dll / libvise_core.so was not found in %s/..\n' "$sabs"
    printf '       Make sure VISE is extracted next to your runner exe (e.g. Clancy/bin/ or Larp/bin/), not next to the launcher.\n'
    printf '       For Coroq / Kelvaroq: use your VISE-Hook folder and register vise_kelvaroq_hook.dll in Coroq'\''s Mods tab.\n'
  elif [[ -f "$sabs/../.vodka-quit-game" && ! -f "$sabs/../plugins/vise-luau.asi" ]]; then
    printf '[warn] Detected Vodka Continued'\''s stripped VISE 0.9.10 (installed by "Quit Game in pause menu").\n'
    printf '       That stripped bundle does NOT include vise-luau.asi or the 3D Phone App!\n'
    printf '       Install full VISE v1.2.0+ into %s/.. so the mod and Phone App load.\n' "$sabs"
  fi
  LAST_SCRIPTS_ABS="$sabs"
}

VISE_JSON_PATH="auto"
LAST_SCRIPTS_ABS=""
if [[ "$NO_VISE" -eq 0 && "${#TARGET_SCRIPTS_DIRS[@]}" -gt 0 ]]; then
  for tdir in "${TARGET_SCRIPTS_DIRS[@]}"; do
    install_to_scripts_dir "$tdir"
  done
  if [[ "${#TARGET_SCRIPTS_DIRS[@]}" -eq 1 && -n "$LAST_SCRIPTS_ABS" ]]; then
    VISE_JSON_PATH="$LAST_SCRIPTS_ABS/.data/discord_rpc.json"
  else
    VISE_JSON_PATH="auto"
  fi
fi

# Persist resolved vise_json path into installed config.json
python3 - "$INSTALL_DIR/config.json" "$VISE_JSON_PATH" <<'PY'
import json, pathlib, sys
cfg_path = pathlib.Path(sys.argv[1])
vise_json = sys.argv[2]
data = json.loads(cfg_path.read_text(encoding="utf-8-sig"))
data.setdefault("paths", {})["vise_json"] = vise_json
cfg_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
PY

printf '[ok] Installed bridge -> %s\n' "$INSTALL_DIR"

if [[ "$NO_AUTOSTART" -eq 0 ]]; then
  python3 "$INSTALL_DIR/gta6_rpc.py" --install-autostart --config-file "$INSTALL_DIR/config.json"
fi

printf '\nDone! Notes:\n'
printf '  - Using Equibop or Vesktop? Make sure arRPC / Rich Presence is enabled in settings.\n'
printf '  - Open browser Web Dashboard: python3 "%s/gta6_rpc.py" --dashboard  (or "GTA VI RPC Dashboard" in your app menu)\n' "$INSTALL_DIR"
printf '  - Configure in terminal:      python3 "%s/gta6_rpc.py" --config\n' "$INSTALL_DIR"
printf '  - Send a 15s test right now:  python3 "%s/gta6_rpc.py" --test\n' "$INSTALL_DIR"
printf '  - Uninstall anytime:          ./uninstall.sh\n\n'

if [[ "$NO_OPEN" -eq 0 && -t 0 ]]; then
  read -r -p 'Open Web Dashboard now to verify Discord & VISE? [Y/n]: ' OPEN_ANS || OPEN_ANS="n"
  if [[ -z "$OPEN_ANS" || "$OPEN_ANS" =~ ^[Yy]$ ]]; then
    nohup python3 "$INSTALL_DIR/gta6_rpc.py" --dashboard --config-file "$INSTALL_DIR/config.json" >/dev/null 2>&1 &
    printf '[ok] Opening GTA VI RPC Web Dashboard in your browser...\n\n'
  fi
fi
