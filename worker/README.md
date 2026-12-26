# In-Game Structured Feedback Worker (Cloudflare Workers)

This directory contains the **full open-source code** for the optional Cloudflare Worker relay used when a player manually triggers **System → Report Issue & Debug** from the 3D in-game phone app.

## Privacy & Security Design
- **Strictly manual:** Only runs when a player explicitly taps **Report** and confirms on the in-game phone.
- **Zero personal data:** Rejects freeform text, usernames, Discord IDs, and file paths. Only accepts one of 4 preset categories (`wrong_location`, `missing_vehicle`, `missing_song`, `wrong_activity`) plus bounded game telemetry (coords, region/place, vehicle/radio hashes, runner, and mod/VISE version).
- **Spam-proof:** Rate-limited to 1 report / 30 seconds and 5 reports / hour via an hourly salted SHA-256 IP hash (raw IPs are never stored or forwarded), and forces `allowed_mentions: { parse: [] }`.

## 2-Minute Deploy Guide (Cloudflare Dashboard — Free Tier)
1. Create a private `#rpc-reports` channel in your Discord server → **Edit Channel → Integrations → Webhooks → New Webhook → Copy Webhook URL**.
2. Open [Cloudflare Dashboard](https://dash.cloudflare.com/) → **Workers & Pages → Create → Start with Hello World!** → name it `gta6-rpc-feedback` → **Deploy**.
3. Click **Edit code**, replace the template with the full contents of [`feedback-worker.js`](feedback-worker.js), and click **Deploy**.
4. Go to your Worker's **Settings → Variables and Secrets → Add**:
   - **Type:** `Secret`
   - **Variable name:** `DISCORD_WEBHOOK_URL`
   - **Value:** paste your Discord Webhook URL → **Save & Deploy**.
   - *(Optional)* Add a second secret `RATE_LIMIT_SALT` with any random string.
5. Verify by visiting `https://gta6-rpc-feedback.<your-subdomain>.workers.dev/health` — it should return `{"ok":true,"service":"gta6-rpc-feedback"}`.
6. Set `feedback_url` in `config.json` / `hotfix.json` to `https://gta6-rpc-feedback.<your-subdomain>.workers.dev/report`.
