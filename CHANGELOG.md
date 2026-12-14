# Changelog

All notable changes to **GTA VI Rich Presence** are documented here.
GitHub Releases automatically publish the matching version section below as the release description.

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
