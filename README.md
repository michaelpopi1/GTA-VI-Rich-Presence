<div align="center">

# **🎉🎉🎉 THANK YOU SO MUCH FOR 1K DOWNLOADS!! 🎉🎉🎉**

It's been really fun working on this, and I hope you guys like it! I'm currently working on the next update which I hope improves it a lot. You can leave any ideas or bug reports in the issues tab if you'd like. Thank you! :)

<div align="center">

<p>
  <img src="assets/banner.png" alt="GTA VI Rich Presence" width="840" />
</p>

# GTA VI Rich Presence

**Live, spoiler-free Discord Rich Presence for *Grand Theft Auto VI* (`1.0.2.1`) on PC**
*Works with Discord, Equibop, and Vesktop on Windows, Linux, and SteamOS / Steam Deck.*

<p>
  <a href="https://github.com/michaelpopi1/GTA-VI-Rich-Presence/releases/latest"><img src="assets/badges/github-releases.svg" alt="Download on GitHub Releases" height="52" /></a>
  <a href="https://portwatch-vi.xyz/mods/#gta-vi-rich-presence"><img src="assets/badges/portwatch.svg" alt="Available on PortWatch" height="52" /></a>
  <a href="https://github.com/letilav0/VISE"><img src="assets/badges/requires-vise.svg" alt="Requires VISE Script Extender" height="52" /></a>
</p>

<p>
  <img src="assets/badges/clients.svg" alt="Works with Discord, Equibop, and Vesktop" height="52" />
  <img src="assets/badges/platforms.svg" alt="Supported on Windows, Linux, and SteamOS" height="52" />
  <a href="LICENSE"><img src="assets/badges/license-gpl3.svg" alt="Licensed under GPL-3.0" height="52" /></a>
</p>

<p>
  <a href="https://github.com/michaelpopi1/GTA-VI-Rich-Presence/releases"><img src="https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/michaelpopi1/GTA-VI-Rich-Presence/badges/downloads.json&style=flat&labelColor=1c1430&logo=github&logoColor=white" alt="Total Downloads" /></a>
  <a href="https://github.com/michaelpopi1/GTA-VI-Rich-Presence/releases/latest"><img src="https://img.shields.io/github/v/release/michaelpopi1/GTA-VI-Rich-Presence?style=flat&label=Latest%20Release&labelColor=1c1430&color=9b5cff&logo=git&logoColor=white" alt="Latest Release" /></a>
  <img src="https://img.shields.io/badge/Game%20Files-Zero%20Edits%20(Read--Only)-249b76?style=flat&labelColor=1c1430&logo=adguard&logoColor=white" alt="Read Only" />
  <a href="https://ko-fi.com/michaelpopi1"><img src="https://img.shields.io/badge/Ko--fi-Support%20(Optional)-ff5e5b?style=flat&labelColor=1c1430&logo=ko-fi&logoColor=white" alt="Support on Ko-fi (Optional)" /></a>
</p>

<p>
  <a href="#preview">Preview</a> •
  <a href="#prerequisites">Prerequisites</a> •
  <a href="#features">Features</a> •
  <a href="#quick-install">Quick Install</a> •
  <a href="#how-to-update">How to Update</a> •
  <a href="#configuration">Configuration</a> •
  <a href="#troubleshooting">Troubleshooting</a>
</p>

</div>

---

## Preview

<div align="center">
  <p>
    <img src="assets/gallery-1-showcase.png" alt="Live Locations, Characters & Switchable Logos" width="840" />
  </p>
  <p>
    <img src="assets/gallery-2-states.png" alt="Smart Pause, Loading & Crash-Proof Session Timer" width="840" />
  </p>
</div>

---

## Features

- **Real-time World & Precise Locations** — tracks your Leonida region (`Vice City`, `Vice Beach`, `Vice Keys`, `Grassrivers`, `South Coast`, `Port Gellhorn`, `Mount Kalaga`, etc.) plus **2,407 spoiler-free safehouses, shops, gyms, bars, marinas, and landmarks** (e.g. *At Jason's House as Jason*).
- **Dynamic Character & Duo Detection** — automatically detects **Jason**, **Lucia**, and when **Jason & Lucia are traveling together** (same vehicle or within 45m on foot), swapping both the text and small corner portrait badge.
- **3 Switchable GTA VI Icons** — switch live in-game between **Full Logo**, **VI Logo**, and **Cover Art** (no restart needed).
- **Live In-Game Config Menu** — toggle every single field live inside **VISE** (`F4` → **Extensions → Discord Rich Presence**, or VISE's ImGui overlay), including **Demo / Screenshot Presets** and independent toggles for **Button 1** and **Button 2**.
- **Pause & Loading Detection** — automatically shows `In Menu`, `Loading Screen`, and `Main Menu / Loading`.
- **Crash-Proof Session Timer** — if Discord or Equibop closes/crashes mid-session, reopening it automatically reconnects and **recovers your original play session timer**.
- **Zero Dependencies & Zero Game File Edits** — pure Python 3 stdlib on Linux, standalone `gta6_rpc.exe` on Windows, strictly read-only.

---

## Compatibility

| Category | Supported |
| :--- | :--- |
| **Operating Systems** | Windows 10/11, Linux (Desktop), SteamOS / Steam Deck |
| **Discord Clients** | Official Discord, Equibop (native & Flatpak), Vesktop (native & Flatpak) |
| **Game Runners** | LarpCity, CNF-Larp, VIctory, VODKA, native Linux `xmem` / Vesper |
| **Script Loader** | **[VISE](https://github.com/letilav0/VISE)** (full live features) **or no VISE** (automatic fallback mode) |

## Prerequisites

> [!IMPORTANT]
> **Install [VISE (VI Script Extender)](https://github.com/letilav0/VISE) first!**
> This mod uses a VISE Luau script (`discord_rpc.luau`) to read live in-game data (your exact location, Jason/Lucia/duo state, wanted stars, pause/loading screens) and to show the in-game config menu.
>
> - **Windows:** install VISE into your runner folder (e.g. `Larp\bin\`) so you have a `scripts\` folder.
> - **Linux / Proton (LarpCity):** place the Windows VISE bundle next to `larp.exe` (`Larp/bin/`) and add `WINEDLLOVERRIDES="xinput1_4=n,b"` to `~/.config/larp/linux.env` (or Steam Launch Options).
> - **Native Linux runners (`xmem` / Vesper):** use VISE's native Linux bundle.

You will also need:
- **A supported GTA VI (`1.0.2.1`) runner:** LarpCity, CNF-Larp, VIctory, VODKA, or native Linux `xmem` / Vesper.
- **Discord, Equibop, or Vesktop** *(on Equibop/Vesktop, enable **arRPC / Rich Presence** in settings)*.
- **Python 3** on Linux/SteamOS *(preinstalled on almost all distros; Windows releases bundle a standalone `gta6_rpc.exe` so Windows users do **not** need Python)*.

> [!NOTE]
> **No-VISE fallback mode:** Don't want to install VISE? You can still run the bridge in fallback mode (just press **Enter** when the installer asks for your VISE `scripts/` folder). You'll still get auto-detection, live session timer, latest story mission &amp; `%` from Larp saves, and `Driving / Flying / Cutscene / On Foot` from `play.log` — just without live locations, character icons, or the in-game config menu.

---

## Quick Install

Grab the latest archive for your OS from the **[Releases](https://github.com/michaelpopi1/GTA-VI-Rich-Presence/releases/latest)** page:

### Linux / SteamOS / Steam Deck
1. Extract `gta6-discord-rpc-linux.tar.gz`.
2. Run the one-click installer:
   ```bash
   ./install.sh
   ```
   - Auto-detects your VISE `scripts/` folder (or press **Enter** for no-VISE fallback mode).
   - Copies the bridge to `~/.local/share/gta6-discord-rpc/` so you can safely delete your Downloads folder.
   - Automatically enables and starts the background `systemd --user` service (`gta6-discord-rpc.service`).
3. To uninstall anytime: `./uninstall.sh`

### Windows
1. Extract `gta6-discord-rpc-windows-x64.zip` *(ships with standalone `gta6_rpc.exe` — no Python needed)*.
2. Double-click **`install.cmd`**.
   - Auto-detects or lets you drag-and-drop your VISE `scripts` folder (or press **Enter** for no-VISE fallback mode).
   - Installs to `%LOCALAPPDATA%\GTA6-Discord-RPC\`, registers a silent Startup launcher, and starts running immediately in the background.
3. To uninstall anytime: double-click **`uninstall.cmd`**.

> [!TIP]
> **Equibop & Vesktop users:** make sure **Rich Presence / arRPC** is enabled in your Equibop/Vesktop settings (and restart the client once after enabling it).

<details>
<summary><b>Manual Installation (optional)</b></summary>

1. *(With VISE)* Copy `scripts/discord_rpc.luau` into your VISE `scripts/` folder (e.g. `Larp/bin/scripts/discord_rpc.luau`).
2. Keep `gta6_rpc.py` (or `gta6_rpc.exe`), `config.json`, and `places.json` in the same folder.
3. *(Optional)* Set `paths.vise_json` in `config.json` to your `.../scripts/.data/discord_rpc.json` path if not located beside `bin/`.
4. Test without launching the game:
   ```bash
   python3 gta6_rpc.py --test
   ```
5. Run manually (`python3 gta6_rpc.py --verbose`) or enable Linux background autostart (`python3 gta6_rpc.py --install-autostart`).

</details>

---

## How to Update

Updating keeps all of your settings in `config.json` and automatically remembers your VISE `scripts/` folder:

1. Download the latest archive for your OS from the **[Releases](https://github.com/michaelpopi1/GTA-VI-Rich-Presence/releases/latest)** page *(or run `--update` below to open it directly in your browser)*.
2. **Windows:** extract `gta6-discord-rpc-windows-x64.zip`, double-click **`install.cmd`**, and press **Enter** — it automatically stops the old `gta6_rpc.exe`, replaces the files + VISE script, keeps your `config.json`, and restarts in the background.
3. **Linux / SteamOS:** extract `gta6-discord-rpc-linux.tar.gz`, run **`./install.sh`**, and press **Enter** — it updates the files + VISE script, keeps your `config.json`, and restarts `gta6-discord-rpc.service`.

**Manual update check / open download page:**
```bash
# Linux / SteamOS
python3 ~/.local/share/gta6-discord-rpc/gta6_rpc.py --update
# Windows
"%LOCALAPPDATA%\GTA6-Discord-RPC\gta6_rpc.exe" --update
```

> [!TIP]
> **Want to turn off automatic update checks?** Toggle **Auto-Check for Updates** off inside the in-game **VISE menu** (`F4` → **Extensions → Discord Rich Presence**), press **`[W]`** in `--config`, or set `"check_updates": false` in `config.json`.

---

## Configuration

Everything can be toggled live in **three** ways:
1. **In-game with VISE:** Press `F4` → **Extensions → Discord Rich Presence** (or use VISE's ImGui overlay).
2. **Terminal menu:** `python3 gta6_rpc.py --config` *(or `gta6_rpc.exe --config` on Windows)*.
3. **Config file:** Edit `config.json` directly (hot-reloads automatically while running).

<details>
<summary><b>All Configurable Options &amp; Defaults</b></summary>

| Option | Default | Description |
| :--- | :---: | :--- |
| `enabled` | `true` | Master on/off switch for Rich Presence |
| `show_mission` | `true` | Active mission status &amp; latest story mission name |
| `show_progress` | `true` | Story completion percentage (e.g. `10.9%`) |
| `show_location` | `true` | Broad Leonida region (`Vice City`, `Vice Keys`, etc.) |
| `show_precise_location` | `true` | Exact nearby safehouses, shops, gyms &amp; landmarks |
| `show_character` | `true` | Character name in text (`Jason`, `Lucia`, `Jason & Lucia`) |
| `show_character_icon` | `true` | Dynamic small corner portrait badge (`jason` / `lucia` / `together`) |
| `icon_option` | `1` | Large icon style: `1` Full Logo, `2` VI Logo, `3` Cover Art |
| `show_activity` | `true` | `Exploring`, `Driving`, `Flying`, `Riding`, `In a Cutscene` |
| `show_menu_state` | `true` | `In Menu`, `Loading Screen`, `Main Menu / Loading` |
| `show_button_1` | `true` | Toggle clickable Profile Button 1 |
| `show_button_2` | `true` | Toggle clickable Profile Button 2 |
| `show_wanted` | `true` | Active police wanted stars (`★★★ Wanted`) |
| `show_elapsed` | `true` | Live play session elapsed timer |
| `show_clock` | `false` | Current in-game Leonida clock (`HH:MM`) |
| `show_speed` | `false` | Live vehicle speed (`use_mph`: `true` = MPH, `false` = KM/H) |
| `check_updates` | `true` | Quietly check GitHub Releases once every 12 hours for new versions |

*Note: Discord only allows other users viewing your profile to click your own RPC buttons.*

</details>

---

## Troubleshooting

<details>
<summary><b>Common fixes &amp; diagnostic commands</b></summary>

- **Nothing appears on Equibop / Vesktop:** Open Equibop/Vesktop Settings → enable **arRPC / Rich Presence**, then restart the client. Native Linux packages are more reliable than Flatpak for local IPC sockets.
- **Run a full diagnostic check (paths, VISE JSON, saves & IPC):**
  ```bash
  # Linux / SteamOS
  python3 ~/.local/share/gta6-discord-rpc/gta6_rpc.py --status
  # Windows
  "%LOCALAPPDATA%\GTA6-Discord-RPC\gta6_rpc.exe" --status
  ```
- **Stuck on `Main Menu / Loading` on Windows (v1.0.0–v1.0.3)?** Upgrade to **`v1.0.4+`** and re-run `install.cmd` — older Windows installers saved `config.json` with a UTF-8 BOM that caused the VISE path to be ignored.
- **Using OptiScaler (`dxgi.dll`) alongside VISE?** If OptiScaler's menu (`End`) conflicts with `vise-menu.asi`, moving `vise-menu.asi` to `plugins\disabled` lets **both OptiScaler and live Discord Rich Presence work together**! Since the in-game VISE menu is disabled in that setup, configure RPC via `gta6_rpc.exe --config` (toggle **`[M]` Prefer in-game VISE menu toggles** to **OFF**) or edit `config.json` directly.
- **Check for updates manually:**
  ```bash
  python3 ~/.local/share/gta6-discord-rpc/gta6_rpc.py --check-update
  ```
- **Test RPC without opening GTA VI:**
  ```bash
  python3 ~/.local/share/gta6-discord-rpc/gta6_rpc.py --test
  ```
- **Check Linux background service status / logs:**
  ```bash
  systemctl --user status gta6-discord-rpc.service
  journalctl --user -u gta6-discord-rpc.service -n 30
  ```
- **Missing or awkward location name?** Open a **[Location / Place Name Fix](https://github.com/michaelpopi1/GTA-VI-Rich-Presence/issues/new?template=location_suggestion.yml)** issue with the coordinates shown in VISE's overlay!

</details>

---

## Star History

<div align="center">
  <a href="https://www.star-history.com/#michaelpopi1/GTA-VI-Rich-Presence&Date"><picture><source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=michaelpopi1/GTA-VI-Rich-Presence&type=Date&theme=dark" /><source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/svg?repos=michaelpopi1/GTA-VI-Rich-Presence&type=Date" /><img alt="Star History Chart" src="https://api.star-history.com/svg?repos=michaelpopi1/GTA-VI-Rich-Presence&type=Date" width="680" /></picture></a>
</div>

---

## Support & Transparency

> [!NOTE]
> **AI-Assisted Development:** This project is **100% free and open-source** under GPL-3.0. Most of the code was written with AI assistance, while the features, live in-game testing, bug triage, assets, and ongoing maintenance are handled by me (`michaelpopi1`).

If you enjoy the mod and want to support ongoing updates and maintenance, optional tips are always appreciated (never expected):

<p>
  <a href="https://ko-fi.com/michaelpopi1"><img src="https://img.shields.io/badge/Support%20on%20Ko--fi-Optional%20Tip%20Jar-ff5e5b?style=flat&labelColor=1c1430&logo=ko-fi&logoColor=white" alt="Support on Ko-fi" /></a>
</p>

---

<div align="center">
  <sub>Released under the <a href="LICENSE">GNU General Public License v3.0 (GPL-3.0)</a> • AI-assisted &amp; maintained for the GTA VI PC / VISE community</sub>
</div>
