# In-Game Feedback, Profile Preview & Live Visitor Worker (Cloudflare Workers)

This directory contains the **full open-source code** for the Cloudflare Worker powering:
1. **`POST /report`** — In-game 3D Phone App, Web Dashboard & Website issue/location reporting to Discord **and** persistent storage in a free-tier SQLite Durable Object (`ReportInbox`), returning an anonymous `RPC-XXXXX` tracking ID.
2. **`GET /report-status?ids=...`** — Public, zero-PII status tracker so reporters can see whether their `RPC-XXXXX` report is **Received**, **Seen**, **Investigating**, or **Fixed** (with optional version tag & developer reply — never exposing raw notes or coords).
3. **`GET /admin` & `/admin/reports`** — Token-protected Admin Inbox Web UI & JSON API (verified with constant-time Web Crypto SHA-256 comparison against `ADMIN_TOKEN`) for reviewing reports and posting fix updates.
4. **`GET /discord-user/<id>`** — Public Discord profile display preview in the Interactive Playground.
5. **`POST /visit` & `GET /visits`** — Privacy-friendly live **"Online Now"** + **Total Visits** counter backed by a free-tier SQLite Durable Object (`VisitorCounter`).

## Privacy & Security Design
- **Zero cookies & zero IP storage:** Live visitor presence uses an ephemeral random `sessionStorage` ID per browser tab (automatically expires after 2 minutes of inactivity). Rate limiting uses a rotating salted SHA-256 hash stored only in Cloudflare's ephemeral edge cache.
- **Strictly allowlisted origins:** Browser requests are locked to `https://michaelpopi1.github.io` and `http://127.0.0.1` / `localhost`.
- **Spam-proof & mention-safe:** Bounded payloads, strict regex validation, and Discord `allowed_mentions: { parse: [] }`.
- **Constant-time admin auth:** `/admin/reports` checks `ADMIN_TOKEN` via Web Crypto `SHA-256` + `timingSafeEqual` with brute-force rate limiting.

## Deploying with Wrangler
From the `worker/` directory:

```bash
npx wrangler login
npx wrangler secret put ADMIN_TOKEN
npx wrangler deploy
```

Your existing Worker secrets (`DISCORD_WEBHOOK_URL`, `DISCORD_BOT_TOKEN`, `RATE_LIMIT_SALT`) stay intact on deploy. To set them on a fresh Worker:

```bash
npx wrangler secret put DISCORD_WEBHOOK_URL
npx wrangler secret put DISCORD_BOT_TOKEN
npx wrangler secret put RATE_LIMIT_SALT
npx wrangler secret put ADMIN_TOKEN
```

Verify after deploying by visiting:
`https://gta6-rpc-feedback.<your-subdomain>.workers.dev/health`
— it should return `{"ok":true,"service":"gta6-rpc-feedback","discord_lookup":true,"visitor_counter":true,"report_inbox":true,"admin_configured":true}`.

Open your private Report Inbox UI anytime at:
`https://gta6-rpc-feedback.<your-subdomain>.workers.dev/admin`
