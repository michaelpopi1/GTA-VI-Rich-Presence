# GTA VI Discord Rich Presence — PS5 Beta (Jailbroken PS5)

> [!WARNING]
> **Experimental Beta (`v0.1.0`) — Hardware Testers Wanted!**
> Built & verified against the official [`xS3Cx/Leonida-SDK-PS5`](https://github.com/xS3Cx/Leonida-SDK-PS5) `Symbols v1` profile (target: **GTA VI `1.0.2.1` (`PPSA38500`)** + **Leonida Menu v0.7.1 / Lua4u v13** + **etaHEN**), and tested end-to-end in the Leonida SDK desktop simulator. Real jailbroken PS5 hardware testing is still needed—whether it works or hits an error, please share your feedback and `--status` output using our **[PS5 Beta Feedback](https://github.com/michaelpopi1/GTA-VI-Rich-Presence/issues/new?template=ps5_beta_feedback.yml)** form!

---

## How PS5 Mode Works

Discord does not allow consoles to send custom Rich Presence directly—it requires the local **Discord desktop app** on a Windows or Linux PC/laptop on the same Wi-Fi/LAN.

This beta connects your jailbroken PS5 to `gta6_rpc.py` on your PC in two tiers:

| Mode | What You Need on PS5 | What Shows on Discord |
|---|---|---|
| **Mode 1 — Quick (etaHEN only)** | `discord_rpc=1` in `/data/etaHEN/config.ini` | `Playing Grand Theft Auto VI` (`Exploring Leonida` • `Playing on PS5`) + elapsed timer whenever `PPSA38500` or `PPSA01547` is running |
| **Mode 2 — Full PS5 Beta (Leonida Menu + FTP)** | **Leonida Menu v0.7.1 + Lua4u v13** + `GTA6RichPresence.lua` plugin + `etaHEN` FTP server enabled (`port 1337` or `2121`) | **All 70+ Leonida regions, neighborhoods & landmarks (`places.json` + `map_regions.json`), Dynamic Region Postcards, Driving / Passenger + live MPH/KM/H speed, Wanted Stars (★–★★★★★), Wasted state, In-Game Clock, and Pause detection** |

### Current `Leonida-SDK-PS5 v0.1.0` Limitations
Because `Leonida-SDK-PS5`'s current `Symbols v1` beta does not expose generic native calls or `Entity.model` / radio getters yet, the following PC/VISE features are **not yet available on PS5**:
- Jason vs. Lucia character portraits/names
- Exact vehicle names & types (aircraft/boats show as Driving/Passenger until `Entity.model` / `Vehicle.class` land in Leonida SDK)
- Radio stations, live songs, song cover art, and song buttons
- Live mission names, story chapters, cash balance, weather, and gym/shop/minigame animations

As `Leonida-SDK-PS5` adds more reads in future updates, this plugin will expand automatically.

---

## Setup Guide

### Step 1 — Install the PC Bridge (Windows or Linux)
Download and install the regular Windows (`gta6-discord-rpc-windows-x64.zip`) or Linux (`gta6-discord-rpc-linux.tar.gz`) package from the [Releases](https://github.com/michaelpopi1/GTA-VI-Rich-Presence/releases/latest) page on a PC/laptop running Discord on the same network as your PS5.

*(PC users who don't own a PS5 don't need to touch anything—PS5 mode is **OFF** by default.)*

---

### Step 2 (Option A) — Quick etaHEN-Only Mode (1 minute)
1. On your jailbroken PS5, enable etaHEN's Discord RPC server (`discord_rpc=1` in `/data/etaHEN/config.ini`, port `8000`).
2. Find your PS5's local IP address (PS5 **Settings → Network → Connection Status → View Connection Status**).
3. Test it from your PC:
   ```bat
   :: Windows
   "%LOCALAPPDATA%\GTA6-Discord-RPC\gta6_rpc.cmd" --ps5 192.168.1.50 --verbose
   ```
   ```bash
   # Linux / SteamOS
   python3 ~/.local/share/gta6-discord-rpc/gta6_rpc.py --ps5 192.168.1.50 --verbose
   ```
4. To save your PS5 IP permanently so it runs automatically in the background, run `--config` and press **`[Z]` (PS5 Beta LAN Bridge)**, then **`[S]`** to save!

---

### Step 2 (Option B) — Full PS5 Beta (Leonida Menu v0.7.1 + Lua4u v13)
1. On your PS5, make sure **etaHEN FTP Server** is enabled (`port 1337` or `2121`; our bridge auto-checks both).
2. Download **`gta6-discord-rpc-ps5-beta.zip`** from the latest **`PS5 Beta (ps5-v*)`** release on the [Releases](https://github.com/michaelpopi1/GTA-VI-Rich-Presence/releases) page *(PS5 plugin builds are published separately from PC `v*` releases so PS5 updates never interfere with PC update checks)* and extract **`GTA6RichPresence.lua`**.
3. Create your own personal `.grant` approval file using the **official offline Leonida SDK installer** *(per the Leonida SDK license, we never ship pre-signed `.grant` files—every player reviews and approves their own copy)*:
   - Download [`api/install.html`](https://github.com/xS3Cx/Leonida-SDK-PS5/raw/refs/heads/main/api/install.html) from [`xS3Cx/Leonida-SDK-PS5`](https://github.com/xS3Cx/Leonida-SDK-PS5) and open it in your browser.
   - Select **`GTA6RichPresence.lua`**, review the 5 minimal permissions (`player.read`, `vehicle.read`, `world.read`, `ped.read`, `storage.write`), and click **Download PS5 ZIP**.
4. Unzip your personal PS5 ZIP and copy **both** `GTA6RichPresence.lua` and `GTA6RichPresence.lua.grant` to:
   ```text
   /data/leonida/plugins/lua4u/
   ```
5. In GTA VI Story Mode on PS5:
   - Open **Leonida Menu → Plugin Loader Menu → Lua/Luau Plugins Menu → Refresh list**.
   - Select **`GTA6RichPresence.lua`** and choose **Start script**.
6. On your PC, run:
   ```bat
   :: Windows
   "%LOCALAPPDATA%\GTA6-Discord-RPC\gta6_rpc.cmd" --ps5 192.168.1.50 --verbose
   ```
   ```bash
   # Linux / SteamOS
   python3 ~/.local/share/gta6-discord-rpc/gta6_rpc.py --ps5 192.168.1.50 --verbose
   ```
   The bridge automatically connects to your PS5 over LAN, discovers the storage file under `/data/leonida/`, and begins streaming live Leonida zones, driving speed, wanted stars, and clock straight to Discord!

---

## Diagnostics & Beta Tester Feedback

Run the status diagnostic while GTA VI + `GTA6RichPresence.lua` are running on your PS5:
```bat
:: Windows
"%LOCALAPPDATA%\GTA6-Discord-RPC\gta6_rpc.cmd" --status --ps5 192.168.1.50
```
```bash
# Linux / SteamOS
python3 ~/.local/share/gta6-discord-rpc/gta6_rpc.py --status --ps5 192.168.1.50
```

Look at the **`PS5 Beta:`** section in the output:
- If **`FTP: path=...`** shows a real path and **`seq`** is greater than `0`, live PS5 telemetry is working!
- If **`FTP: path=auto`** didn't auto-discover the storage file, check where Lua4u v13 wrote storage for `io.github.michaelpopi1.gta6-rpc` over FTP and pass it explicitly with `--ps5-ftp-path /data/leonida/...` — then please submit that exact path via our **[PS5 Beta Feedback](https://github.com/michaelpopi1/GTA-VI-Rich-Presence/issues/new?template=ps5_beta_feedback.yml)** form so we can add it directly to auto-discovery!

---

## Credits & Licensing

- Our original plugin source ([`ps5/leonida-rpc/`](leonida-rpc/)) and PC bridge are licensed under **GPL-3.0-only**.
- The ready-to-install exported script [`GTA6RichPresence.lua`](GTA6RichPresence.lua) includes the embedded runtime added by [`xS3Cx/Leonida-SDK-PS5`](https://github.com/xS3Cx/Leonida-SDK-PS5) under the **Leonida SDK Community License 1.0** (free, noncommercial use; original notice preserved intact; `.grant` files are never distributed).
