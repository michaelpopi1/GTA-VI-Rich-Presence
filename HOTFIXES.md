# Data Hotfix Changelog

This log tracks **data-only hotfixes** pushed to [`hotfix.json`](hotfix.json). Existing installations (`v1.2.0+`) pick these up automatically in the background every 12 hours (or immediately via `--sync-hotfix`) with **no reinstall required**.

> Data hotfixes only update passive JSON data (runner links/icons, new runner `.exe` names, PS5 Title IDs, landmark/location fixes, vehicle names, and radio track metadata). Code changes always ship through full verified GitHub Releases in [`CHANGELOG.md`](CHANGELOG.md).

---

## Revision 14 — 2026-12-28
- Updated the default Cloudflare Worker feedback relay endpoint to `gta6-rpc-feedback.michaelpopi1.workers.dev`.

## Revision 13 (2026-12-28)
- Removed external runner repository links while keeping all 60+ runner auto-detections, official runner logos, and VISE Button 2 fallback.

## Revision 12 — 2026-12-27
- Added **PS5 Title ID `PPSA01547`** (`v01.003.001`) alongside `PPSA38500` so existing installations immediately detect both PS5 regional builds over etaHEN.
- Added **KytyPS5** official logo (`assets/runners/runner_kyty_ps5.png`) and runner branding.

## Revision 11 — 2026-12-27
- Added **6 more official runner logos** and links hosted in `assets/runners/` (**VCRR**, **Kestrel-Next**, **Yotikz**, **Mandy**, **VILocity**, and **X2Win**).

## Revision 10 — 2026-12-27
- Added **7 new official runner logos** hosted in `assets/runners/` (**Polka**, **Warp**, **Suspect**, **Hustler AMD**, **Beer**, **larc Linux**, and **VIctory Bogdy**), plus upgraded **LarpSandwich** to its official `v0.2.0` illustrated sandwich icon.

## Revision 9 — 2026-12-27
- Added **Vodka Continued** (`vodka-continued.exe`) and the new wave of native builds (**Polka**, **Warp**, **Suspect Native**, **Hustler AMD**, **Beer**, **Nerr**, and **larc Linux**) to runner auto-detection and branding.
- Removed root GUI launcher executables (`anachronic.exe`, `nerr.exe`) from `process_names_add` so launchers never trigger Rich Presence before the game starts.

## Revision 8 — 2026-12-27
- Removed dead **VODKA** (`git.vodka.build`) and **vodka-rdna** (GitHub `451`) links while keeping full runner detection, artwork, and **Vodka Continued** intact.

## Revision 7 — 2026-12-26
- Added **Coroq** game engine binaries (`coroq-engine.exe`, `coroq-engine-znver4.exe`, `coroq-engine-znver5.exe`) to runner auto-detection.

## Revision 6 — 2026-12-26
- Added **VISE v1.1.0** runner support, official logos (`assets/runners/runner_tequila.png`, `runner_anachronic.png`), and links for **Tequila** (`tequila.exe`) and **Anachronic** (`anachronic.exe`).

## Revision 5 — 2026-12-26
- Configured the open-source Cloudflare Worker feedback relay endpoint (`feedback_url`) for the in-game Phone App's manual **System → Report Issue & Debug** flow.

## Revision 4 — 2026-12-26
- Added **9 official runner logos** hosted in `assets/runners/` (**Kelvaroq**, **Clancy**, **Coroq**, **Darner**, **Vodka Continued**, **Jaxe**, **LarpSandwich**, **PS5 Leonida SDK**, and **PS5 etaHEN**) plus official runner links for **CNF-Larp**, **CoinTosser**, and **Fidelity**.
- Added **53 GTA VI runner executables** synced with **VISE v1.0.1** (`lmb.exe`, `larpmorebetter.exe`, `fidelity-hustler.exe`, Windows `pengvin.exe` / `xmem.exe` / `xmem-win.exe` / `vesper.exe`, `revive-runtime.exe`, `nvictory.exe`, `revictory.exe`, `victory-amd.exe`, plus newer community runners) so existing `v1.2.0`–`v1.3.0` installations auto-detect them immediately with no reinstall required.

## Revision 3 — 2026-12-22
- Updated **VODKA Runner** link.

## Revision 2 — 2026-12-22
- Temporarily updated **VODKA Runner** link.

## Revision 1 — 2026-12-22
- Initial data-only hotfix channel initialized for `v1.2.0`.
