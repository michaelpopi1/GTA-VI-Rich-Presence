# PS5 Beta Changelog

Separate release history for the **jailbroken PS5 (`etaHEN` + `Leonida-SDK-PS5`)** plugin (`ps5-v*` tags).
PC bridge updates (Windows & Linux / SteamOS) are tracked separately in [`../CHANGELOG.md`](../CHANGELOG.md) (`v*` tags).

> **Note:** To use PS5 mode, you also need the regular PC companion bridge (`v1.2.0+` for Windows or Linux) running on a PC/laptop on the same LAN as your PS5.

---

## ps5-v0.1.0

### Added
- **Initial Experimental PS5 Beta (`GTA6RichPresence.lua`):**
  - Built & verified against [`xS3Cx/Leonida-SDK-PS5`](https://github.com/xS3Cx/Leonida-SDK-PS5) `Symbols v1` for **GTA VI `1.0.2.1` (`PPSA38500`)** + **Leonida Menu v0.7.1 / Lua4u v13** + **etaHEN**.
  - Minimal 5 read/storage permissions only (`ped.read`, `player.read`, `storage.write`, `vehicle.read`, `world.read`); **no `.grant` file bundled** — every player reviews & approves locally via Leonida SDK's official offline `install.html`.
  - Streams live Leonida coordinates & regions/landmarks (70+ zones + Dynamic Region Postcards), Driving / Passenger + live MPH/KM/H speed, Wanted Stars, Wasted state, Pause detection, and In-Game Clock over a persistent `etaHEN` FTP connection to `gta6_rpc.py` (`v1.2.0+`).
- **Hardware Testers & Feedback Wanted!**
  - Verified in the official `Leonida-SDK-PS5` desktop simulator, but real jailbroken PS5 hardware feedback is still needed — please report what worked, any errors, or your `--status --ps5 <IP>` output using our **[PS5 Beta Feedback](https://github.com/michaelpopi1/GTA-VI-Rich-Presence/issues/new?template=ps5_beta_feedback.yml)** form!
  - Full setup instructions: [`ps5/README.md`](README.md).
