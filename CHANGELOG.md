# Changelog

All notable changes to **GTA VI Rich Presence** are documented here.
GitHub Releases automatically publish the matching version section below as the release description.

## v1.0.6

### Added
- **In-game VISE toggle for Auto-Check for Updates:** toggle `Auto-Check for Updates` directly inside VISE's `vise-menu` (`F4` → Extensions → Discord Rich Presence) or ImGui overlay (in addition to `[W]` in `--config` and `check_updates` in `config.json`).
- **`--update` CLI command:** checks GitHub Releases and opens the latest release download page in your browser if a newer version is available.
- **Seamless one-press upgrades:** `install.cmd` and `install.sh` now remember your previously configured VISE `scripts/` folder from `config.json` so upgrading is just *extract → run installer → press Enter*.
- Added a dedicated **How to Update** section to `README.md`.

### Fixed
- **Instant Windows Discord/Equibop crash recovery:** added Windows `PeekNamedPipe` monitoring in `DiscordIPC.check_connection()` so closed/crashed Discord pipes are detected immediately (instead of waiting for the 30s heartbeat).
- **Eliminated 1-poll Windows flicker on VISE saves:** `read_vise_state()` now retries once after 50ms if Windows hits a momentary file-write lock while VISE saves `discord_rpc.json`.
- **Late-appearing `play.log`:** the bridge now lazily attaches to `play.log` if the runner creates it after initial game launch.

---

## v1.0.5

### Fixed
- **Vodka save detection (`%APPDATA%\app.skuza.vodka\data`):** automatically discovers Vodka saves (and picks the newest `ASAV` save across all detected Larp / Vodka / runner save folders so mission name & completion `%` show up properly on Vodka and dual-runner setups).
- **Presence drop / timer reset protection:** transient process-scan failures no longer count as "game closed", and the bridge now requires 3 consecutive missed polls (~7.5s grace period) before clearing Rich Presence or resetting the elapsed timer.
- **Exact process-name matching:** switched from substring matching to exact executable basename matching (so `larp.exe` no longer loosely matches `cnf-larp.exe` or unrelated processes).
- **Single-instance guard:** prevents two bridge processes from running simultaneously and fighting over Discord Rich Presence (Kernel32 named mutex on Windows, `flock` lock on Linux).

### Changed
- **License updated to GNU General Public License v3.0 (GPL-3.0)** across the repository and release packages.

---

## v1.0.4

### Fixed
- **Windows "stuck on Main Menu / Loading" & ignored VISE path bug:** `install.cmd` previously wrote `config.json` using Windows PowerShell 5.1's `Set-Content -Encoding UTF8`, which prepends a UTF-8 BOM that caused `gta6_rpc.exe` to fail parsing `config.json` and fall back to defaults (`paths.vise_json = "auto"`).
  - `install.cmd` now writes BOM-less UTF-8 via `[IO.File]::WriteAllText(..., New-Object Text.UTF8Encoding $false)` and safely passes paths through environment variables.
  - `gta6_rpc.py` now reads all JSON files with `utf-8-sig`, so even existing BOM-encoded configs work immediately.
  - Fixed fallback logic so no-VISE / initializing sessions no longer get stuck displaying `Main Menu / Loading`.
- **Windows reinstall/upgrade file lock bug:** `install.cmd` and `uninstall.cmd` now stop any running `gta6_rpc.exe` / `gta6_rpc.py` process before copying or removing files (and verify `copy` succeeded).
- **Windows smart folder detection & zero-subprocess process polling:**
  - `install.cmd` automatically resolves `\bin\scripts` or `\scripts` if you drag your runner root folder instead of `scripts\`.
  - Replaced repeated `tasklist` polling on Windows with direct Kernel32 Toolhelp32 API calls (`ctypes`), eliminating background subprocess overhead and auto-discovering your running runner's VISE `scripts\.data\discord_rpc.json` folder even when `paths.vise_json` is set to `"auto"`.

### Added
- **`--status` diagnostic command** (`gta6_rpc.exe --status` / `python3 gta6_rpc.py --status`) to inspect config health, detected runner paths, VISE JSON state, saves, Discord IPC connection, and live RPC preview in one shot.
- Documented the **OptiScaler + `vise-menu.asi`** workaround in Troubleshooting.

---

## v1.0.3

### Added
- **Automatic Update Checker:** checks GitHub Releases quietly in the background (at most once every 12 hours, zero startup delay, opt-outable via `check_updates` in `config.json` or `[W]` in `--config`).
  - Sends a one-time quiet desktop notification on Linux/SteamOS (`notify-send`) when a new version drops, and shows an update banner inside `--config`.
  - Added `--check-update` and `--version` CLI flags for manual update checks.

### Improved
- Refreshed GitHub page with a new official GTA VI / Vice Beach hero banner and 16:9 showcase gallery slides.
- Made **VISE** prerequisites crystal clear in `README.md` and fixed badge link spacing.

---

## v1.0.2

### Added
- **Per-preset GTA VI logo showcase in Demo / Screenshot mode:** clicking the in-game demo presets now automatically switches between **Full Logo** (`Jason`, `Menu`), **VI Logo** (`Lucia`, no buttons), and **Cover Art** (`Duo`, `Load`) while keeping your saved icon preference intact when returning to `[Live]`.
- **Automatic Release Changelogs:** GitHub Actions now pulls the matching version notes from `CHANGELOG.md` straight into the GitHub Releases page.

### Improved
- Polished `README.md` with a centered hero header, labeled 5-card rounded preview gallery, compatibility table, and collapsible reference sections.

---

## v1.0.1

### Added
- **In-game Demo / Screenshot Presets** (`Live`, `Jason`, `Lucia (No Buttons)`, `Duo`, `Menu`, `Load`) right inside VISE's overlay and `vise-menu` → Extensions → Discord Rich Presence.
- **Independent toggles** for Profile Button 1 and Profile Button 2 (`show_button_1` / `show_button_2`).

### Improved
- **Anti-truncation compact Line 1 formatting:** automatically keeps Line 1 within ~33 characters so Discord's compact profile card never cuts off `as Ja...`.
- **Cleaner Precise Location phrasing:** formats safehouses & shops naturally (e.g. `At Jason's House as Jason`, `At 247 in Ocean Beach`).

---

## v1.0.0

### Initial Release
- Live, spoiler-free Discord Rich Presence for GTA VI (`1.0.2.1`) working with **Discord**, **Equibop**, and **Vesktop** on **Windows**, **Linux**, and **SteamOS / Steam Deck**.
- **Multi-runner auto-detection:** LarpCity, CNF-Larp, VIctory, VODKA, and native Linux `xmem` / Vesper (works both with **VISE** and in **no-VISE fallback mode**).
- **2,407 spoiler-free Leonida safehouses, shops, gyms, bars, marinas & landmarks** (`places.json`) with live `Precise Location` toggle.
- Dynamic **Jason**, **Lucia**, and **Jason & Lucia together** detection + matching small portrait badges.
- **3 switchable GTA VI large icons** live in-game (`Full Logo`, `VI Logo`, `Cover Art`).
- Live **`In Menu`**, **`Loading Screen`**, and **`Main Menu / Loading`** detection.
- **Crash-proof session timer** that recovers your original play session elapsed time if Discord/Equibop closes or restarts.
- **One-click installers** for Linux/SteamOS (`install.sh` / `uninstall.sh`) and Windows (`install.cmd` / `uninstall.cmd`, with standalone `gta6_rpc.exe`).
