---
name: gta6-rpc-release-verify
description: >-
  Use this skill when verifying changes, polishing website or Web Studio UI,
  deploying Cloudflare Worker updates, or syncing commits across main and the
  active feature branch in GTA-VI-Rich-Presence.
---

# Verification, Visual QA & Branch Sync Runbook

## 1. Pre-Commit Verification
Run the unified check script from the repository root:
```bash
python3 scripts/dev_check.py
```
It verifies:
1. **HTML Parity:** `custom_studio.html` and `docs/custom.html` are byte-for-byte identical.
2. **Embedded JS & JSON-LD Syntax:** Every `<script>` block in `custom_studio.html` and `docs/index.html` parses cleanly (`json.loads` for `application/ld+json`, `node --check` for JS).
3. **Luau Size Cap:** `scripts/discord_rpc.luau` and every `scripts/lib/*.luau` file is strictly `< 250,000` bytes.
4. **Python & Shell Syntax + Unit Tests:** `py_compile`, `bash -n`, and `unittest discover -s tests`.
5. **Cloudflare Worker Dry Run (if `worker/` changed):** Run `WRANGLER_HIDE_BANNER=true npx wrangler deploy --dry-run` inside `worker/`.

## 2. Visual QA for UI Changes
After editing `docs/index.html`, `custom_studio.html`, or web assets:
- Inspect desktop and mobile viewports in both dark and light themes (using a lightweight `flash` browser pass) before reporting completion, checking navbar crispness, alignment, chevron transitions, drawer states, and horizontal overflow.

## 3. Branch Sync
- Commit website (`docs/`), `custom_studio.html`, `hotfix.json`, or `worker/` updates on `main` first.
- Switch to the active feature branch (e.g. `v2.1.0`), merge `main --no-edit`, and re-run `python3 scripts/dev_check.py`.
- Push both branches (`git push origin main v2.1.0`).
