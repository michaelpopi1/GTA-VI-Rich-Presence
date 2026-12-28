# In-Game Feedback, Profile Preview & Live Visitor Worker (Cloudflare Workers)

This directory contains the **full open-source code** for the Cloudflare Worker powering:
1. **`POST /report`** — In-game 3D Phone App & Website issue/location reporting to Discord.
2. **`GET /discord-user/<id>`** — Public Discord profile display preview in the Interactive Playground.
3. **`POST /visit` & `GET /visits`** — Privacy-friendly live **"Online Now"** + **Total Visits** counter backed by a free-tier SQLite Durable Object (`VisitorCounter`).

## Privacy & Security Design
- **Zero cookies & zero IP storage:** Live visitor presence uses an ephemeral random `sessionStorage` ID per browser tab (automatically expires after 2 minutes of inactivity). Rate limiting uses a rotating salted SHA-256 hash stored only in Cloudflare's ephemeral edge cache.
- **Strictly allowlisted origins:** Browser requests are locked to `https://michaelpopi1.github.io` and `http://127.0.0.1` / `localhost`.
- **Spam-proof & mention-safe:** Bounded payloads, strict regex validation, and Discord `allowed_mentions: { parse: [] }`.

## Deploying with Wrangler (Required for the Live Visitor Durable Object)
From the `worker/` directory:

```bash
npx wrangler login
npx wrangler deploy
```

Your existing Worker secrets (`DISCORD_WEBHOOK_URL`, `DISCORD_BOT_TOKEN`, `RATE_LIMIT_SALT`) stay intact on deploy. To set them on a fresh Worker:

```bash
npx wrangler secret put DISCORD_WEBHOOK_URL
npx wrangler secret put DISCORD_BOT_TOKEN
npx wrangler secret put RATE_LIMIT_SALT
```

Verify after deploying by visiting:
`https://gta6-rpc-feedback.<your-subdomain>.workers.dev/health`
— it should return `{"ok":true,"service":"gta6-rpc-feedback","discord_lookup":true,"visitor_counter":true}`.
