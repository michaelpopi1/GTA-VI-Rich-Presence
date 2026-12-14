# GTA VI Discord Rich Presence (VISE + Multi-Runner)

<p align="center">
  <a href="https://github.com/michaelpopi1/GTA-VI-Rich-Presence/releases">
    <img src="https://img.shields.io/github/downloads/michaelpopi1/GTA-VI-Rich-Presence/total?style=for-the-badge&color=ff66aa&label=Downloads" alt="Total Downloads" />
  </a>
  <a href="https://github.com/michaelpopi1/GTA-VI-Rich-Presence/releases/latest">
    <img src="https://img.shields.io/github/v/release/michaelpopi1/GTA-VI-Rich-Presence?style=for-the-badge&color=9966ff&label=Latest%20Release" alt="Latest Release" />
  </a>
  <a href="LICENSE">
    <img src="https://img.shields.io/github/license/michaelpopi1/GTA-VI-Rich-Presence?style=for-the-badge&color=55cc88" alt="MIT License" />
  </a>
</p>

Live, spoiler-free Discord Rich Presence for *Grand Theft Auto VI* (`1.0.2.1`) running on PC — works with **Discord**, **Equibop**, and **Vesktop** on **Windows**, **Linux**, and **SteamOS / Steam Deck**.

<p align="center">
  <img src="assets/preview-jason.png" alt="At Jason's House as Jason" width="268" />
  &nbsp;&nbsp;
  <img src="assets/preview-mission.png" alt="On a Mission as Jason & Lucia" width="268" />
  &nbsp;&nbsp;
  <img src="assets/preview-menu.png" alt="In Menu" width="268" />
</p>
<p align="center">
  <img src="assets/preview-lucia.png" alt="Driving in Vice City as Lucia (No Buttons)" width="268" />
  &nbsp;&nbsp;
  <img src="assets/preview-loading.png" alt="Loading Screen" width="268" />
</p>

- **Zero game file modifications** — strictly read-only.
- **Zero external Python dependencies** (pure Python 3 stdlib on Linux; standalone `gta6_rpc.exe` built automatically on Windows Releases).
- **Multi-runner compatible:** auto-detects **LarpCity**, **CNF-Larp**, **VIctory**, **VODKA**, and native Linux **`xmem` / Vesper**.

---

## Features

- **Natural live presence:**
  - `Exploring Vice Keys as Jason` / `Feng Shui (10.9%)`
  - `At Jason's House in Vice Keys as Jason` *(Precise Location — 2,407 spoiler-free Leonida safehouses, shops, gyms, bars & landmarks)*
  - `Driving in Vice Beach as Jason & Lucia` *(auto-detects when Jason & Lucia are riding or walking together!)*
  - `On a Mission in Vice City as Lucia`
  - `In Menu` / `Loading Screen` / `Main Menu / Loading`
- **Dynamic small character icon badge:** automatically swaps between **Jason**, **Lucia**, and **Jason & Lucia together**.
- **3 switchable GTA VI large icons** live in-game: **Full Logo**, **VI Logo**, and **Cover Art**.
- **Live in-game config menu:** toggle every single field (location, precise location, character text/icon, icons 1/2/3, activity, paused/loading state, wanted stars, speed, in-game clock, elapsed timer, profile buttons) live inside **VISE** (`F4` → **Extensions → Discord Rich Presence**, or VISE's ImGui overlay) or via `--config` / `config.json`.
- **Crash-proof session timer:** if Discord / Equibop crashes or closes while you're playing, the bridge automatically reconnects when you reopen it and **recovers your original play session elapsed time**.
- **Optional clickable profile buttons** (enabled by default, toggleable in-game or in `config.json`).

---

## Works With or Without VISE

- **With [VISE](https://github.com/letilav0/VISE) (Recommended):** unlocks live location & precise safehouses/shops, Jason/Lucia/together detection, live mission flag, wanted stars, pause/loading detection, speed, in-game clock, and the **in-game config menu**.
- **Without VISE (Fallback Mode):** still works automatically! Even if you don't use VISE, the bridge detects when GTA VI opens/closes, tracks your live session timer, reads your latest story mission & completion `%` from Larp save headers, and reads live `Driving` / `Flying` / `Riding as Passenger` / `In a Cutscene` / `On Foot` states from `play.log`.

---

## Quick Install (One-Click)

### Linux / SteamOS / Steam Deck
1. Download and extract `gta6-discord-rpc-linux.tar.gz` from Releases (or clone this repo).
2. Run the one-click installer:
   ```bash
   ./install.sh
   ```
   - Auto-detects your VISE `scripts/` folder (or press Enter for **no-VISE fallback mode**).
   - Copies the bridge to `~/.local/share/gta6-discord-rpc/` so you can safely delete your Downloads folder.
   - Automatically installs and starts a lightweight `systemd --user` background service (`gta6-discord-rpc.service`).
3. **Equibop / Vesktop users:** make sure **Rich Presence / arRPC** is enabled in Equibop/Vesktop Settings.

To uninstall anytime:
```bash
./uninstall.sh
```

### Windows
1. Download and extract `gta6-discord-rpc-windows-x64.zip` from Releases *(includes standalone `gta6_rpc.exe` — no Python needed!)*.
2. Double-click **`install.cmd`**.
   - Auto-detects or asks you to drag-and-drop your VISE `scripts` folder (or press Enter for **no-VISE fallback mode**).
   - Installs to `%LOCALAPPDATA%\GTA6-Discord-RPC\`, adds a silent Windows Startup launcher, and starts running immediately in the background.

To uninstall anytime, double-click **`uninstall.cmd`**.

---

## Manual Installation (Optional)

If you prefer not to use the one-click installers:

1. *(With VISE)* Copy `scripts/discord_rpc.luau` into your VISE `scripts/` folder (e.g. `Larp/bin/scripts/discord_rpc.luau`).
2. Keep `gta6_rpc.py` (or `gta6_rpc.exe`), `config.json`, and `places.json` in the same folder.
3. *(Optional)* Set `paths.vise_json` in `config.json` to your `.../scripts/.data/discord_rpc.json` path (if not placed beside `bin/`).
4. Test with Discord / Equibop open (no need to launch the game):
   ```bash
   python3 gta6_rpc.py --test
   ```
5. Run manually (`python3 gta6_rpc.py --verbose`) or install Linux autostart (`python3 gta6_rpc.py --install-autostart`).

---

## Configuration

You can configure everything in **three** ways:
1. **In-game (with VISE):** Press `F4` → **Extensions → Discord Rich Presence** (or use VISE's ImGui overlay). Changes apply live within ~2 seconds.
2. **Interactive terminal menu:**
   ```bash
   python3 gta6_rpc.py --config
   ```
3. **Edit `config.json` directly:**
   - **Custom icons:** uses the bundled Discord Application ID + all 6 art assets (`gtavi_1`, `gtavi_2`, `gtavi_3`, `jason`, `lucia`, `together`) out of the box, or you can point `application_id` to your own Discord Developer Portal app / direct `https://` image URLs.
   - **Profile buttons:** up to 2 clickable buttons under `"buttons"`, each with its own toggle (`show_button_1` / `show_button_2` in `config.json`, `--config`, or VISE's in-game menu). *(Note: Discord only allows other people viewing your profile to click your own RPC buttons.)*

---

## Troubleshooting

- **Equibop / Vesktop doesn't show anything:** Open Equibop/Vesktop Settings → enable **arRPC / Rich Presence** and restart the client. On Flatpak Equibop/Vesktop, the bridge auto-checks Flatpak socket paths, though native packages are most reliable.
- **Test without launching GTA VI:** run `python3 gta6_rpc.py --test` (or `gta6_rpc.exe --test`).
- **Linux service status / logs:**
  ```bash
  systemctl --user status gta6-discord-rpc.service
  journalctl --user -u gta6-discord-rpc.service -n 30
  ```

## License

MIT — see [LICENSE](LICENSE).
