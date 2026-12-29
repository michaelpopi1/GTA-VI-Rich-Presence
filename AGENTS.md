---
description: Core engineering guardrails, UX principles, branch workflow, and platform invariants for GTA VI Discord Rich Presence.
---

# GTA VI Discord Rich Presence — Project Rules

## Branch & Release Workflow
- `main` is the live stable branch: it backs GitHub Pages (`docs/`), `hotfix.json`, and the Cloudflare Worker (`worker/`).
- Active feature development for the next minor release lives on its release branch (e.g. `v2.1.0`).
- Ship data-only fixes (`hotfix.json`), website (`docs/`), and Worker updates directly on `main`, then merge `main` into the active feature branch so both stay in sync.
- Avoid spamming tiny `v2.0.x` patch releases when a live `hotfix.json`, website, or Worker update handles it cleanly.

## Hard Technical Invariants
- **Web Studio Parity:** `custom_studio.html` and `docs/custom.html` MUST remain byte-for-byte identical (`cmp -s custom_studio.html docs/custom.html`).
- **VISE Luau Size Cap:** Every Luau script (`scripts/discord_rpc.luau`, `scripts/lib/*.luau`) MUST stay strictly under `250,000` bytes. Offload static data/helpers into `scripts/lib/` before adding new features when approaching the limit.
- **Hidden Attribute Safety:** Never rely solely on UA `[hidden]` for elements with author `display: flex` or `display: grid` — always declare an explicit `[hidden] { display: none; }` rule and populate preview/fallback UI on initial page load.
- **Cloudflare Worker Config:** Keep dashboard-enabled features declared in `worker/wrangler.toml` (e.g. `[observability.issues] enabled = true`) so `wrangler deploy` never silently disables them. Never commit, log, or echo `ADMIN_TOKEN`, webhook URLs, or API secrets. Never put Cloudflare Zero Trust Access in front of public mod endpoints (`/report`, `/report-status`, `/visit`, `/discord-user/*`).

## UX, Privacy & Performance Standards
- **Zero File-Digging / Zero CMD Goal:** Users should rarely need to dig into folders or open Command Prompt/terminal. Prefer automatic detection (VISE/runners), 1-click GUI actions in Web Studio and the 3D Phone App (updates, runner switching, gallery selection), and clear plain-language copy.
- **Lightweight First:** Keep GTA VI impact near zero. Never run blocking network or heavy I/O in `vise.on_tick`; keep polling infrequent, skip sampling disabled features, and run any network pings/updates on non-blocking background threads in `gta6_rpc.py`.
- **Zero PII & Transparency:** Never collect Discord usernames/IDs, OS usernames, local file paths, or raw IP addresses in reports or pings. Any optional active-player heartbeat must be transparent, anonymous (random ephemeral session token), off the game loop, and toggleable off in 1 click.
- **UI & Visual Consistency:**
  - Write natural, concise human copy (no robotic AI phrasing).
  - Match existing UI components (e.g., reuse the Playground's SVG chevron `.pg-chev` and rotation animation rather than raw Unicode arrows).
  - Always ensure light mode, dark mode, and mobile layouts stay aligned and readable, and verify default vs. alternate art asset mappings match their intended slots (`default` = Jason, Lucia, Together).

## Platform Gotchas (Do Not Regress)
- **Windows Fullscreen DX12:** Never trigger PowerShell or `System.Windows.Forms.NotifyIcon` desktop balloons from the bridge (causes DX12 fullscreen black screens requiring `Win+Ctrl+Shift+B`). Use native in-game GTA VI ack cards instead.
- **Windows Phone → Browser Launch:** Keep Web Dashboard deep links free of `&` (use `#settings`, `#images`, `#status`, `#phone-wallpaper`) and open URLs on Windows via STA COM `CoInitializeEx` + `ShellExecuteW("open", ...)` on a dedicated thread.
- **Unified Dashboard Port:** Keep local Web Dashboard sessions anchored to preferred port `47619` via `.dashboard_session.json` so Phone App, Start Menu, and CLI all open the same instance.
