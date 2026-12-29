# Changelog

All notable changes to **GTA VI Rich Presence** are documented here.
GitHub Releases automatically publish the matching version section below as the release description.

## v2.0.3

### Fixed
- **Windows Fullscreen Freeze & In-Game Update Check Results:**
  - Removed the legacy Windows PowerShell / `System.Windows.Forms.NotifyIcon` tray balloon that could disrupt fullscreen DX12 displays (requiring `Win + Ctrl + Shift + B`) and get hidden by Windows Focus Assist.
  - Clicking **Check for Updates Now** inside the 3D Phone App or `F4` menu now delivers the live result directly inside GTA VI as a native GTA VI notice card (zero desktop popups).
- **Reliable Windows Web Dashboard Opening & Unified Live Port:**
  - Switched local Web Dashboard URLs from `&tab=...` query parameters to `#settings` / `#images` / `#status` / `#phone-wallpaper` hash fragments (eliminating `&` characters) and added STA COM initialization (`CoInitializeEx`) before Win32 `ShellExecuteW("open", ...)` on a dedicated thread so browsers reliably receive the full URL when launched from the 3D Phone App.
  - Bound the background daemon's local Web Dashboard listener on a consistent preferred port (`47619`, with automatic fallback) and shared its active session via `.dashboard_session.json` so opening the dashboard from the 3D Phone App, Start Menu, or `gta6_rpc.cmd --dashboard` always opens the exact same live dashboard port and live daemon state.

---

## v2.0.2

### Fixed
- **Web Dashboard Switches & Live Status:**
  - Fixed a `NameError` crash in `/api/status` that broke the **Status & Diagnostics** Live Status tab and caused live status polling to fail.
  - Fixed Web Dashboard toggle switches snapping back when VISE is installed by persisting explicit dashboard overrides (`web_overrides`) that smoothly yield whenever you later toggle a setting in-game, plus optimistic toggle updates, polling race guards, and clear error toasts.
  - Updated standalone `--dashboard` mode to report live Discord preview lines, detected runner/VISE/Discord/game status, and a 60-minute idle timeout, and made `save_config()` resilient against Windows file locks.
- **Faster Live Weather Updates & Clearer Labels:**
  - Sampled `GET_NEXT_WEATHER_TYPE_HASH_NAME`, `GET_CURR_WEATHER_STATE` blend progress, and live `GET_RAIN_LEVEL` alongside `GET_PREV_WEATHER_TYPE_HASH_NAME` so driving out of Heavy Rain or across weather fronts updates immediately instead of staying stuck on the old weather.
  - Replaced ambiguous `"Clear"` weather labels with **`"Clear Skies"`** (daytime) and **`"Clear Night"`** (nighttime), and added full hash coverage for VISE World Director weather presets (`Clear`, `Extra Sunny`, `Cloudy`, `Windy`, `Snowy`, etc.).
- **"Watching TV" Activity Detection:**
  - Fixed broken scenario hash resolution (replaced `TASK::_GET_SCENARIO_TYPE_OF_POINT_PED_IS_USING`, which returns an integer index rather than a hash, with `TASK::_GET_SCENARIO_POINT_PED_IS_USING` + `TASK::_GET_SCENARIO_TYPE_OF_POINT` / `_GET_SCENARIO_OVERRIDE_HASH` and `PED::IS_PED_USING_SCENARIO_HASH` probing — fixing Watching TV as well as Yoga, Meditating, Fishing, Golf, and Workout scenarios).
  - Added TV remote prop detection (`prop_am_tv_remote_01a`), all 18 `tv_remote` interaction animation dicts, player `watchtv` scenario animation dicts, safehouse couch TV-camera detection, and sticky seated-TV tracking that clears immediately when standing up or walking away.
- **Default & Alternate Portrait Alignment:**
  - Aligned Default (Preset 1) to request `jason`, `lucia`, and `together` and Alternate (Preset 2) to request `jason_alt`, `lucia_alt`, and `together_alt` to match the updated Discord assets.

---

## v2.0.1

### Fixed
- **3D Phone App Opening Reliability:**
  - Stopped `phone_rt_clean` closing cleanup from blocking `phone.app_poll` for up to 30 frames (~1.6s) — reopening the app right after closing now completes cleanup immediately and opens cleanly.
  - Added unconditional self-healing for `overlay_set` and disabled phone controls when idle, included the close-grace/overlay window in `PhoneAppRT.is_busy()`, and released controls immediately when the handset closes.
  - Handled transient invalid render-target IDs and handset entity swaps during warm-up without aborting app launch, and allowed pressing Back to escape cleanly during warm-up.
  - Removed replaced tile IDs when switching **Match App Icons** (`replace_phone_tile_icon`) so orphaned tiles never swallow clicks, and added VISE `gameui.generation()` reset detection for automatic tile re-registration.
  - Kept `live.online` updating in `sample_state()` even when Discord RPC is paused (`cfg.enabled = false`) so the 3D Phone App still registers and opens on game load.
  - Guarded on-open custom wallpaper reloads in `pcall` and added one-shot `vise.log` diagnostics if `phone.app_poll` ever reports an error (plus immediate re-registration on `not_found`).

---

## v2.0.0

### Added
- **Official Website, Interactive Discord Playground & Local Web Dashboard (`gta6_rpc.py --dashboard`):**
  - Launched the official site at [michaelpopi1.github.io/GTA-VI-Rich-Presence](https://michaelpopi1.github.io/GTA-VI-Rich-Presence/) with an interactive Discord Rich Presence playground, live Discord User ID profile preview (avatar, decoration, banner, Nitro colors & display name styles), interactive 3D Phone Theme Switcher, searchable runner compatibility checker, and custom release banners.
  - Added a local 3-tab **Web Dashboard & Custom Studio** (`Custom Images`, `Live Settings & Presets`, `Status & Diagnostics`) reachable from Start Menu / App Menu, **Quick Controls → Open Web Controls** inside the 3D Phone App, or `--dashboard`.
  - **15-Second Test Presence & 1-Click Runner Switcher:** Send a live 15-second Discord test card straight from the Web Dashboard without launching GTA VI (safely skips if the game is already running), switch or install VISE scripts into any detected runner folder in 1 click, copy/apply shareable `GTA6RPC-v1:...` preset links, and get plain-English fix hints for common setup issues.
- **Custom Image Studio, Custom 3D Phone Wallpapers & Auto Accent Matching:**
  - Upload and crop custom square artwork for your Main Icon, Jason, Lucia, and Together portraits — automatically proxied for crisp display on Discord and live-mirrored into the 3D Phone App preview.
  - Upload and crop any custom 9:16 photo as your 3D Phone App wallpaper with instant ~0.5s live hot-reload (no game restart needed) and automatic **Material-You Accent Matching** that tunes highlights across the phone app to complement your wallpaper.
  - **Custom Button 2 Editor:** Customize the second Discord profile button's label and URL live from the Web Dashboard alongside the **Show 3D Phone App** and **Match App Icons** toggles (with instant VISE hot-reload via `scripts/lib/discord_rpc_web_prefs.luau`).
- **Community Mod Support (`GTA6 Custom Radio` & `Real Car Logos`):**
  - **GTA6 Custom Radio:** Detects active custom radio stations and tracks with a 4-tier live Discord Listening progress bar (Windows SMTC, Linux MPRIS/gdbus, track duration, and metadata fallback) plus optional album cover art.
  - **Real Car Logos:** Reads live GXT2 vehicle names with a 179-vehicle fallback table (`Auto`, `Always`, or `Off`) so real-world vehicle names appear on Discord automatically.
- **In-Game Phone Feedback & Issue Reporting:**
  - Report wrong locations, missing vehicles, missing songs, or bugs straight from the 3D Phone App (**System → Report Issue**) or the website via a spoiler-free Cloudflare relay, plus a 1-click **Copy Debug Snapshot** tool.
- **60+ Auto-Detected PC Runners, KytyPS5 & Expanded Logos:**
  - Added 22+ official runner logos (`Vodka Continued`, `Anachronic`, `Tequila`, `Coroq`, `Darner`, `VCRR`, `Kestrel-Next`, `Yotikz`, `Mandy`, `VILocity`, `X2Win`, `LarpSandwich`, `KytyPS5`, and more), title-gated `KytyPS5` + PS5 Title ID `PPSA01547` support, and automatic **Tequila & Coroq** built-in RPC conflict detection.
- **VISE v1.1.0 & v1.2.0 Integration:**
  - Added mod shop activity detection, `sprite_budget` live telemetry & diagnostics, and an optional **Solo Portrait Only** toggle to always show the active protagonist instead of Together.

### Improved & Changed
- **3D In-Game Smartphone App Redesign & Polish:**
  - Upgraded the Home screen with an authentic Discord Rich Presence preview card (`Playing` header, circular portrait cutout, green gamepad elapsed timer, and live enabled profile buttons), clean single-dot live status header, uniform `66px` rows across every menu, matching game app font, adaptive controller/keyboard bottom nav bar, and optional matching circular GTA VI phone icon (`Phone Settings → Match App Icons`).
  - Added live visual preview strips inside **Icons & Links** and **Phone Settings**, clean single-pass translucent rounded glass cards on Custom wallpapers, and decluttered the **System** menu.
  - Improved portrait crops for Jason, Lucia, and Together (swapped Default and Alternate sets for cleaner framing) and added **Open Web Controls** directly to **Quick Controls** — plus reliable Linux/Wayland/Proton browser launching.
- **Installers & Automated Publishing:**
  - Updated `install.sh` and `install.cmd` with a post-install Web Dashboard prompt (`--no-open` flag for silent installs), full `scripts/` bundle mirroring for 1-click runner installs, Darner `bin/scripts` auto-detection, and automated **VISE Mod Hub** package publishing in CI.

### Fixed
- **3D Phone App Custom Wallpaper Reload Stability:** Fixed a Luau variable-declaration-order crash when reloading custom wallpapers, guarded `PhoneAppRT.tick` in `pcall`, and added a permanent Luau local-declaration audit to the test suite.
- **Custom Image Discord Display (`?` Icon Fix):** Automatically normalizes `files.catbox.moe` URLs through Automattic Photon CDN (`i0.wp.com`) so Discord's media proxy always renders uploaded custom portraits and icons cleanly.
- **Runner & Radio Edge Cases:** Fixed `Coroq` launcher vs. engine detection and VISE hook discovery, `Vodka Continued` phone app support, Custom Radio index-255 gating, and `Preview Mode` button visibility in the Web Dashboard.

### Security & Privacy
- Hardened the local Web Dashboard and Cloudflare feedback worker with strict Content-Security-Policy & referrer headers, origin & DNS-rebinding checks, PNG dimension bounds, token URL stripping, and automatic PII filtering — zero telemetry, zero ads, and zero game file edits.

---

## v1.3.0

### Added
- **In-Game 3D Smartphone App (`Discord RPC` — Default On):**
  - Renders directly onto Jason & Lucia's 3D in-hand smartphone display via a `690×1206` script render target (aligns cleanly across 16:9, 21:9 ultrawide, and 4K while letting you keep walking and driving like a stock GTA VI app; toggleable anytime via VISE `F4` or `System → Danger Zone → Hide Phone App`).
  - **Live Discord Rich Presence Preview Card:** Displays your live artwork (all 46 Discord assets including GTA VI icons, Leonida postcards, runner logos, JoySystem cover art, and all 25 radio stations), circular character portrait badge, green elapsed session timer (`MM:SS` / `H:MM:SS`), and full 2,051-place + 323-vehicle preview parity via the companion `scripts/lib/discord_rpc_data.luau` module.
  - **5 Built-In Phone App Themes:** **Raindrops** *(default, with custom dark wet-glass wallpaper and screen-aligned frosted card blur)*, **Dark**, **Light**, **Vice Sunset**, and **Discord**, with spaced native GTA VI focus borders and smooth scrolling.
  - **Custom XAudio2 UI Sounds & Controller Haptics:** 4 custom warm UI sound cues played via XAudio2 (`vise.audio.play_at`, zero Wine/Proton stalls) paired with subtle controller micro-pulses — both toggleable in **Phone Settings** on the main screen.
  - **Clean Menu Organization & Safety:** Combined `Runner / VISE` 3-way Button 2 selector, **Test Presence** and **Test Update Popup** in `System`, and **Danger Zone** with 5-second two-tap confirmations for **Reset Defaults** and **Hide Phone App**.
- **5 Unified Character Portrait Presets (`Default`, `Alternate`, `Cutesie`, `Mog`, `Aesthetic`):**
  - Switch Jason, Lucia, and Together portrait badges as one unified set from the 3D Phone App (**Icons & Links → Character Portrait**), VISE `F4`, `Insert` overlay, or `--config` (`[E]`), with live circular preview updates on the phone app (editable even on Minimal / Max / Streamer presets).
- **Live Race Detection:**
  - Detects active street/vehicle races (`0x3B87E6A5`) and drone races (`0x77F08DCA`) with richer Line 1 phrasing (e.g., `Racing a Banshee in Bayside`).
- **Native GTA VI Update Notification Cards & In-Game Check for Updates:**
  - Shows a crisp native GTA VI card with the circular PortWatch icon mentioning **GitHub, PortWatch & VISE** when a new release is available, plus **Check for Updates** and **Test Update Popup** buttons (never opens a browser automatically).
- **VISE `v1.0.0` Mod Package Support & Mod-to-Mod Rich Presence API:**
  - Ships `vise.mod.json` (`vise.mod.v1`) and `@/assets/` + `@/discord_rpc_data` package paths alongside full flat `scripts/` backward compatibility.
  - Exposes `vise.exports` (`discord_rpc.set_activity`, `discord_rpc.clear_activity`, `discord_rpc.get_state`) and `vise.events` so other Luau/C++ VISE mods (such as custom radio/music mods) can push live Rich Presence or Listening overrides safely.
- **Expanded Runner Support (20+ Runners) & Richer Activity Detection:**
  - Added detection for `minixs`, `larpsandwich`, `darner`, `hustler`, `coroq`, `cointosser`, `kestrel`, `bandaid`, `ravana`, and `sandbar`, plus real VISE version detection from `vise-bundle.json`.
  - Added incoming phone call (`Incoming Call`), active phone call, custom VISE phone app, passenger, cutscene, and custom VISE add-on vehicle name/category detection, and froze activity grace timers while paused.
- **Automated CI & Test Suite:**
  - Added GitHub Actions CI (`.github/workflows/ci.yml`), 18 Python unit tests (`tests/test_rpc.py`), and Luau strict validation (`tests/discord_rpc.test.luau`).

### Improved & Changed
- **Major Performance & Frame-Pacing Overhaul (Special thanks to [Yorik06](https://github.com/Yorik06) for [#8](https://github.com/michaelpopi1/GTA-VI-Rich-Presence/issues/8)):**
  - Consolidated 34 separate `vise.storage.set()` writes into a single atomic `cfg` table write, eliminated redundant JSON disk writes, scaled pause-detection timing from `heartbeat_s`, and coarsened coordinate signatures while driving.
  - Staggered startup/reload Story Flow + texture init to eliminate first-frame hitches, skipped ~101 animation-dict native checks while moving fast or holding the phone, cached Phone App rows & Home preview state to cut per-frame GC churn by ~80%, and used 1-sprite pre-baked card & focus-ring masks (~65+ sprites/frame saved).
  - Upgraded `gta6_rpc.py` with a `(mtime_ns, size)` stat cache for `discord_rpc.json` & `.update_state.json` plus an O(1) 64 m spatial hash grid for all 2,051 precise places.
- **Story Chapter Enabled by Default (`show_chapter: true`):**
  - Spoiler-free Story Chapter (`Chapter 1`–`5`) is now enabled out of the box alongside the 3D In-Game Phone App (`show_phone_app: true`).
- **Smart Cash Balance Placement:**
  - Cash always stays last on the Discord status line and remains visible while paused (`In Menu`).
- **Removed Standalone `LB + D-Pad Up` Overlay:**
  - Replaced the old standalone native overlay with the full 3D In-Game Smartphone App alongside VISE `F4` and `Insert` menus.

### Fixed
- **Windows Installer Relative Path Bug ([#7](https://github.com/michaelpopi1/GTA-VI-Rich-Presence/issues/7)):**
  - Fixed `install.cmd` creating bogus relative `Larp\bin\scripts` folders inside the download directory when users typed the example path; now validates absolute paths, warns if `vise_core.dll` is misplaced, and `gta6_rpc.py` ignores saved relative paths.
- **Phone App Close/Reopen & Hot-Reload Reliability:**
  - Fixed closing the phone app accidentally putting away the 3D smartphone, and fixed the app tile failing to reopen after a VISE script hot-reload.

---

## v1.2.1

### Fixed
- **Late-Game Story Chapter & Mission Detection:**
  - Raised the active Story Flow node scan limit in `scripts/discord_rpc.luau` from `64` to `2048` (with a hoisted single-`pcall` scan loop, 30-second steady-state rescan interval, and throttled `flow_refresh()` on mission transitions) so late-game saves with hundreds of active Story Flow nodes (such as Chapter 4 saves with 900+ active nodes) accurately report the current Story Chapter and active mission instead of stopping on older Chapter 1–2 entries.
- **Linux / Steam Proton Runner Detection (`larp-more-better` & Custom Folders):**
  - Fixed `find_running_game()` on Linux to translate Wine/Proton `Z:\...` command-line paths and inspect `/proc/<pid>/cwd`, recognize CamelCase `LarpMoreBetter` folders and `lmb.toml`, pick the freshest live `discord_rpc.json` from the active runner first, and prefer the active runner's `play.log` over `~/.local/share/larp/play.log` — fixing installs that showed `"Exploring Leonida"` with no character icon after switching runners under Steam/Proton.
- **VODKA Runner Link & Live Hotfix Revision Upgrades:**
  - Updated the default VODKA Runner link to `https://git.vodka.build/skuza/vodka` (with automatic migration for existing configs) and fixed in-memory hotfix revision tracking so live `hotfix.json` link updates apply without restarting while preserving custom user URLs.

### Improved & Changed
- **Moved Official Discord GTA VI Entry Toggle to the Top:**
  - Placed **Official Discord GTA VI Entry (Recent Activity)** (`use_official_app_id`) directly beneath **Enable Discord RPC** in the in-game VISE `F4` menu, `Insert` ImGui overlay, and `--config`, and kept it toggleable and preserved across preset switches.
- **Separate PS5 Beta Releases (`ps5-v*`):**
  - Split the experimental jailbroken PS5 plugin (`gta6-discord-rpc-ps5-beta.zip`) into its own dedicated `ps5-v*` GitHub Releases workflow (`ps5/CHANGELOG.md`, `make_latest: false`, `prerelease: true`) so PC releases stay clean and PS5 updates never interfere with PC update checks.
- **Automated VirusTotal Scans & Transparency:**
  - Release builds now automatically scan packaged archives with VirusTotal and append verified scan links + SHA-256 checksums + GitHub Build Provenance Attestations, alongside an expanded Security FAQ documenting every local/optional network connection and a dedicated **PS5 Beta Feedback** issue template.

---

## v1.2.0

### Added
- **Live VISE Story Flow Mission Names & Optional Story Chapter (`show_chapter`, default off):**
  - Reads the active mission name live straight from GTA VI's Story Flow via `vise.story.list_missions()` / `flow_active_node()` (zero mission titles hardcoded in the repo — 100% spoiler-free), updating immediately when you start or leave a mission without waiting for an autosave, with clean save-file fallback when Story Flow isn't bound.
  - Added optional **Story Chapter (`Chapter 1`–`5`)** toggle (`show_chapter`, default off) in both the in-game VISE overlay (`F4` / `Insert`) and `--config`.
  - Added instant autosave detection via `VISE::_STORY_SAVE_WRITE_COUNT` so Story Progress `%` refreshes right when the game saves instead of waiting for the 15-second save timer.
- **Experimental PS5 Beta Support (Jailbroken PS5 · `etaHEN` + `Leonida-SDK-PS5`):**
  - Built an optional **PS5 LAN Bridge** into `gta6_rpc.py` (**OFF** by default — zero overhead for PC users; enable via `--ps5 <PS5_IP>` or `--config` → `[Z]`).
  - **Mode 1 (`etaHEN` port `8000`):** Auto-detects GTA VI (`PPSA38500`) over LAN and shows `Exploring Leonida` • `Playing on PS5` + session timer without needing any extra PS5 game mod.
  - **Mode 2 (`Leonida Menu v0.7.1` + `Lua4u v13` + `etaHEN` FTP):** Ships a dedicated **`gta6-discord-rpc-ps5-beta.zip`** download containing `GTA6RichPresence.lua` (verified against `xS3Cx/Leonida-SDK-PS5` `Symbols v1`, minimal 5 permissions, no `.grant` file included — players approve locally via official `install.html`) that streams live Leonida zones/landmarks, Dynamic Region Postcards, Driving/Passenger + MPH/KM/H speed, Wanted stars, Wasted state, and in-game clock over a persistent FTP connection. See `ps5/README.md` for full PS5 Beta setup & testing steps.
- **Data-Only Hotfix Channel (`hotfix.json` + `HOTFIXES.md`):**
  - Adds optional, strictly passive JSON data sync (`auto_hotfixes`, default on, 12-hour ETag-cached background check + offline `.hotfix_cache.json`, opt-out via `--config` → `[H]`, manual sync via `--sync-hotfix`).
  - Allows instant updates to runner links/icons, new runner `.exe` names, PS5 Title IDs, location aliases/landmarks, vehicles, and radio metadata without requiring a reinstall — strictly passive validated JSON only (`https://` URLs, bounded size, zero code execution, never overwrites custom user links).
- **Animated VODKA Runner Logo + Static Fallback:**
  - Added an optimized animated `assets/runner_vodka.gif` for **VODKA** & **vodka-rdna** (with `runner_vodka` static fallback and full support on Discord's official GTA VI entry).
- **New Custom GTA VI × Discord Branding:**
  - Replaced banners, README header, and the PortWatch icon with custom vector GTA VI × Discord Clyde logos and an upgraded glossy wet-droplet Justice-style PortWatch icon, and removed obsolete `v1.0.0` preview images.

### Fixed & Security
- **Eliminated Windows Defender False Positives Permanently (Replaced PyInstaller with Official Signed Embeddable Python 3.12.10):**
  - Windows releases (`gta6-discord-rpc-windows-x64.zip`) no longer ship any unsigned PyInstaller `.exe` (`gta6_rpc.exe`). Instead, GitHub Actions bundles plain-text `gta6_rpc.py` + `gta6_rpc.cmd` with the **official Windows Embeddable Python 3.12.10 runtime from `python.org`**, verifying both its SHA-256 checksum and **Python Software Foundation Authenticode signatures** on `python.exe`, `pythonw.exe`, and `python312.dll` during CI.
  - `install.cmd` automatically cleans up legacy `gta6_rpc.exe` and `_internal\` folders on upgrade while preserving your `config.json` and VISE scripts path.
  - Hardened fallback system-Python detection in `install.cmd`, `uninstall.cmd`, and `gta6_rpc.cmd` so Windows 10/11's Microsoft Store `python.exe` stub never falsely matches.
- **Updated Runner URLs (with automatic config migration):**
  - Updated **LarpCity** link → `https://git.larpcity.xyz/larpcity/larp`
  - Updated **larp-more-better** link → `https://github.com/larp-more-better/larp-more-better`

### Performance
- **Reduced In-Game Story Flow Native Calls:** cached Story Flow node scans in `discord_rpc.luau` so when `flow_active_count` and mission state haven't changed, up to 64 `VISE::_FLOW_ACTIVE_NODE` calls per 2s tick are skipped (refreshing immediately on any change or every 10s).
- **Cached Bridge VISE Path Lookups:** cached `detect_vise_json()` for 10s in `gta6_rpc.py` to avoid repeated runner-directory scans on every 2.5s poll.

---

## v1.1.1

### Added
- **Song Cover Art Toggle (`show_song_cover_art`, default off):**
  - Looks up and displays the playing radio song's 600×600 album cover art as your big Discord icon (non-blocking background lookup via iTunes Search API + Deezer fallback, cached locally in `.song_covers.json`, falling back seamlessly to the radio station logo when offline or unmatched).
- **Song Link Button (`show_song_button`, default off):**
  - Separate toggle that shows a clickable search link button on your profile while a radio song is playing (works with or without Radio Listening Mode).
  - Switchable platform selector (`song_button_service`): **Spotify**, **YouTube Music**, **Apple Music**, **YouTube**, and **SoundCloud**.
- **Official Discord GTA VI Game Entry Toggle (`use_official_app_id`, default off):**
  - Hot-switches Discord IPC live to Discord's official verified **Grand Theft Auto VI** entry (`1445160676522856458`) so sessions appear in Discord's **Recent Activity** and official game library while keeping all live text, activities, vehicles, timers, radio listening mode, buttons, and external Song Cover Art (custom uploaded app icons/portraits are skipped automatically when enabled).
- **Optional Cash / Money Display (`show_money`, default off):**
  - Displays your live total cash balance (wallet + BuckMe bank, e.g. `$12,450`) on Line 2 using read-only `ViseHelpers.get_currency_balance` & `VISE::_GET_BANK_BALANCE` (zero overhead when off).
- **New Activities, Grooming, Shops & Garages:**
  - Added live detection for **Getting a Tattoo**, **Getting a Haircut**, **Getting Nails Done**, **Shopping for Clothes**, **Changing Clothes**, **Buying Guns**, **In the Gun Locker**, **At the Stash**, **In a Garage**, **Customizing a Vehicle** (Pay 'n' Spray / mod shops when stopped in a vehicle), **Refueling**, and **Punching Bags** (counts as **Working Out**).
- **4 Newly Supported Runners + PengVIn Logo:**
  - **[PengVIn](https://radicle.network/nodes/iris.radicle.network/rad:z2K8fticzSEZb5PF9YDFk2GHY3V3b)** (native Linux): detects `pengvin title` (ignoring the GUI launcher & `pengvin-kernel`), reads native PengVIn `SARC` saves + VISE mod paths, and includes a fixed 1024×1024 `runner_pengvin` logo & runner link.
  - **[larp-more-better](https://git.gtahub.st/larp-more-better/larp-more-better)**: explicit `larp-znver5.exe` support + runner branding/link.
  - **[Kelvaroq](https://github.com/fablinoo/kelvaroq)**: `kelvaroq-engine.exe` detection, `%LOCALAPPDATA%\Kelvaroq\mods\` auto-discovery, and runner link.
  - **[Clancy](https://github.com/ka1qux/clancy-larp)**: `clancy.exe` detection, `CLANCY_HOME` paths, `bin\scripts\` auto-routing in installers (with warning if `vise_core.dll` is missing), and runner link.
  - Added wildcard runner matching + **VISE-active fallback detection** so future/custom runner `.exe` names still show up automatically whenever VISE telemetry is fresh.
- **Release Security, Checksums & Build Attestations:**
  - Every release now publishes **`SHA256SUMS.txt`** and a cryptographic **GitHub Build Provenance Attestation** (`actions/attest-build-provenance`), plus a new **Security & Antivirus FAQ** and **Help Improve Locations & RPC Data** guide in `README.md`.

### Fixed
- **Windows Defender & Behavioral AV False Positives (#3, #4, #5 — thanks to @mkssette & @quincyqqe):**
  - Switched Windows release builds from PyInstaller `--onefile` (2-process self-extracting stub) to **`--onedir`** (single clean `gta6_rpc.exe` process).
  - Replaced Startup `.vbs` / `wscript.exe`, `powershell -ExecutionPolicy Bypass`, and `taskkill` in `install.cmd` / `uninstall.cmd` with native Windows `.lnk` creation (`IShellLinkW`), `FreeConsole()` silent detach, cooperative `.stop` shutdown, and Store-stub-safe Python detection — with zero Administrator/UAC elevation required.
- **Stuck `"On a Phone Call"` After Cancelling a Call (#2 — thanks to @ArZeroNero):**
  - Added stale-call recovery via `MOBILE::_GET_MOBILE_PHONE_STATE_FOR_PED`, `MOBILE::_IS_PED_MOBILE_PHONE_ACTIVE`, and `AUDIO::_IS_PED_IN_ANY_CONVERSATION` so hanging up or cancelling a call clears immediately.
- **Pause Menu Reverting to `"Exploring Leonida"` & Dropping Character Icon:**
  - Preserved the active session's last live VISE snapshot as `paused=True` when VISE `v0.6.2+` suspends script ticks inside the Pause Menu instead of dropping back to No-VISE fallback.
- **Working Out & Safe Window:**
  - Fixed squats, deadlifts, bench press, kettlebell swings, and home workouts via complete binary-verified animation tables, bumped the workout safe window to **20 seconds**, and froze all grace timers while paused/alt-tabbed.
- **Picked-Up Portable Radios:**
  - Fixed `AUDIO::_GET_ENTITY_RADIO_IS_ON` (`h,b->b`) and added on-foot scanning for carried/hand-attached entities so picked-up boomboxes/radios trigger live song info.
- **Car Repair Showing `"Switching Characters"`:**
  - Filtered `STREAMING::IS_PLAYER_SWITCH_IN_PROGRESS` by `STREAMING::GET_PLAYER_SWITCH_TYPE` + `ANIMSCENE::_IS_CUTSCENE_PLAYING`, and suppressed character-switch overrides while inside a vehicle at mod shops, garages, or car washes.
- **Vehicle Grammar (`an '90 Elegy` → `a '90 Elegy`):**
  - Replaced first-letter vowel matching with `_indefinite_article()`, handling apostrophe model years (`a '90 Elegy`, `an '80 Impaler`, `an '07 Buffalo`), numbers (`an 8F Drafter`, `a 300-H`), and acronyms (`an FCR 1000`, `a FAN-E`) across all 323 vehicles.
- **Removed Unreliable Shop Robbery Detection:** cleanly removed open-world robbery detection to prevent false positives and cut unnecessary polling overhead.

### Improved & Performance
- **Updated Recommended VISE to `v0.9.1+`** (open-world/indoor FPS stall elimination, dedicated Kelvaroq bundle, VODKA `mods/*.asi` auto-migration, and Kerosene `v0.13.5-alpha` / `v0.14.0-alpha` compatibility).
- **Reduced Polling Overhead:** bounded Kelvaroq/PengVIn mod folder lookups (no recursive `**` tree walks every 2.5s) and skipped on-foot interaction animation checks while swimming, diving, skydiving, or in combat.

### Credits
- **@mkssette** (PR #4) — Windows `--onedir`, native `.lnk` Startup shortcut, `FreeConsole()`, and cooperative `.stop` AV false-positive fixes.
- **@ArZeroNero** (Issue #2) — reporting & diagnosing the cancelled phone call bug and OptiScaler insights.
- **@quincyqqe** (Issue #3) — detailed Windows Defender quarantine report.

---

## v1.1.0

### Added
- **Discord "Listening to..." Radio Mode + 25 Transparent Radio Station Logos:**
  - Automatically switches your Discord status to **`Listening to Grand Theft Auto VI`** with the live **song title**, **artist**, **station name**, **song progress bar**, and the active **radio station logo** as the big icon when music plays on your car radio or personal headphones (ignores background/ambient world radios and stops cleanly when you turn the radio off).
  - Includes a bundled `radio_tracks.json` catalog and all **25 Leonida radio station logos** (`AfroBank FM`, `Flash FM`, `V-Rock`, `Vice City FM`, `Emotion 98.3`, `WKTT`, and more).
- **160 Official Polygon Map Regions (`map_regions.json`) + Dynamic Region Postcards:**
  - Exact point-in-polygon neighborhood & waterway matching across Leonida (`Key Lento`, `Bayside`, `Ocean Beach`, `Downtown Vice City`, `Leonida Straits`, `Port Gellhorn`, `Ambrosia`, `Grassrivers`, `Mount Kalaga`, and 150+ more).
  - Added **Icon Option 4 (`Mono VI`)** and **Icon Option 5 (`Dynamic Region Postcards`)**, automatically swapping between 6 Leonida postcards (`Vice City`, `Leonida Keys`, `Grassrivers`, `Port Gellhorn`, `Ambrosia`, `Mount Kalaga`) as you travel.
- **323 Exact Vehicle Names (`vehicles.json`):**
  - Displays the exact vehicle you're driving, riding, boating, or flying using GTA VI's 64-bit `mm3_64` model hashes (e.g. `Driving a Banshee`, `Boating in an Airboat 09`, `Flying a Maverick`).
- **JoySystem Games (with Cover Art!), Minigames, Sports, Workouts & Watching TV:**
  - Detects **JoySystem** console games (`Playing Tenebrae Lux (JoySystem)` with automatic game cover art!), **Playing Basketball** (with 15-second rebound grace window), **Working Out** (27 gym & backyard workout scenarios), **Fishing**, **Golf**, **Tennis**, **Volleyball**, **Football**, **Frisbee**, **Yoga**, **Meditation**, and **Watching TV** (only when seated watching TV).
- **Live Activities, Combat & Weather:**
  - Added live detection for **On the Phone / On a Phone Call**, **In a Shootout** (excluding sports equipment!), **In a Fight** (melee combat), **Wasted**, **Busted**, **Switching Characters**, **Diving / Swimming**, **Skydiving / Parachuting**, and optional **Live Leonida Weather** (167 weather types, off by default).
- **Auto-Detected Runner Branding & Dynamic Button 2:**
  - Added support & runner logos for **LarpCity** (`runner_larp`), **VODKA** (`runner_vodka`), **vodka-rdna** (`vodka-rdna.exe`), and **Project ReVIve** (`runner_revive`, `victory-runtime.exe` / `victory.exe`).
  - Independent **`Use Runner Logo as Big Icon (If Available)`** toggle and **`Button 2: Link to Runner`** toggle (cleanly falling back to your GTA VI icon and VISE link when unavailable).
- **4 Settings Presets + Accident-Proof Factory Reset:**
  - Switch between **`Default`** (editable), **`Minimal`**, **`Max`**, and **`Streamer`** without ever overwriting your custom Default settings.
  - Locked presets hide individual display toggles in both `F4` (`vise-menu`) and the `Insert` overlay; **`Restore Factory Defaults...`** sits at the bottom with a 2-step confirmation.
- **11 Curated Demo / Screenshot Presets** showcasing every icon style, postcard, radio listening card, LarpCity runner branding, JoySystem cover art, sports, weather, and wanted stars.
- **New GitHub Issue Templates:** added **Location / Place Name Fix** and **Mod / Runner Compatibility Request**.

### Improved & Changed
- **Refreshed Factory Defaults:** Radio station, Listening Mode, Radio Station Icon, Precise Location, Vehicle Names, and **MPH** are now enabled by default; Story Progress `%`, Character Text, and Button 2 default to off for a cleaner card out of the box.
- **Organized In-Game Menus:** grouped both **`F4` → Extensions → Discord Rich Presence** and the **`Insert` overlay** into clean sections (`Core Display`, `Icons & Buttons`, `Radio & Extras`, `Demo & Reset`).
- **Smarter Precise Location Phrasing & Anti-Truncation:**
  - On-foot activities (`On the Phone`, `Working Out`, `Playing Basketball`, `In a Shootout`, `Wasted`, `Busted`) now show exact nearby venues (e.g. `Playing Basketball at Jason's House`).
  - Automatically shifts region names to Line 2 when vehicle speed or character text would truncate Line 1 on Discord's compact profile card.
  - Cleaned **373** non-venue markers out of `places.json` (`2,424` → `2,051`: removed pool-table markers, mission blips, EV chargers, drive-thru speakers, car-mod labels, and placeholder coordinate dumps) and restricted precise buildings to on-foot only.
- **12-Hour / 24-Hour Clock Toggle:** added `use_12h_clock` (defaults to 12-hour format, e.g. `6:45 PM`).
- **Exact Live Downloads Badge** on GitHub updated hourly via automated workflow.

### Fixed
- **Stuck Discord / Equibop RPC Updates:** replaced rapid-fire retries with a strict **15-second client-side rate-limit queue** matching Discord's official SDK, preventing Discord rate-limit drops and Equibop/arRPC duplicate suppression when switching activities quickly.
- **Duplicate RPC Cards on Pause & Duplicate Station Name:** added explicit `type: 0` on Playing cards, clean `set_activity(None)` transitions between Playing (`type: 0`) and Listening (`type: 2`), and removed redundant station text from Line 2 of Listening cards.
- **Radio-Off Still Showing Songs:** gated in-vehicle radio detection on `AUDIO::DOES_PLAYER_VEH_HAVE_RADIO`, `AUDIO::_GET_ENTITY_RADIO_IS_ON`, and `AUDIO::_GET_ENTITY_RADIO_STATION`.
- **64-bit Entity Model Hash Mismatch:** switched `ENTITY::GET_ENTITY_MODEL` calls from `"h->u32"` to `"h->u64"` + `vise.mm3_64(...)`, fixing all 323 vehicle names and carried sports prop detection.
- **Luau Forward-Reference Bug:** fixed `pending_save_cfg` / `reset_confirm_s` declaration order so in-game menu toggles always persist immediately to `discord_rpc.json`.
- **Basketball Triggering `"In a Shootout"`:** excluded sports equipment (`WEAPON_SPORTS_BASKETBALL`, etc.) from `PED::IS_PED_SHOOTING`.
- **Tenebrae Lux Exit Fade-Out Glitch:** prevented the brief 1–2s off-map fade-out from flashing `On a Mission in Gulf of Leonida`.
- **Installer & Service Fixes:** bundled `vehicles.json`, `map_regions.json`, and `radio_tracks.json` in all release packages and installers; fixed `install.sh` (`systemctl --user restart`), `install.cmd` (`no` handling & safe JSON paths), and `uninstall.sh` (`utf-8-sig`).

### Performance
- **Zero Startup & Loading Screen Interference:** skipped all gameplay, ped, vehicle, and audio native calls while `initial_loading` / `loading` screens are active, eliminated the 28-write startup config burst, and ensured 100% pure read-only native calls (no global script iterator mutations).
- **Zero-Overhead Disabled Toggles:** disabled features (`show_weather`, `show_clock`, `show_wanted`, `show_vehicle`, `show_radio`) skip their native queries completely; save directory scanning is cached for 15 seconds (~0.01% CPU usage).

---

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
