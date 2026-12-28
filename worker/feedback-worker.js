/**
 * GTA VI Discord Rich Presence — Open-Source Structured Feedback Relay
 * Cloudflare Worker (free tier: 100,000 requests/day, zero external KV required)
 *
 * Privacy & Security Guarantees:
 * - Strictly accepts ONLY fixed preset report categories + game telemetry
 *   (coords, region/place, vehicle/radio hashes, runner, mod/VISE version) and
 *   optional heavily sanitized short notes (<=280 chars, URLs/mentions stripped).
 * - NEVER stores or forwards raw IP addresses (rate-limiting uses a salted
 *   hourly SHA-256 hash stored only in Cloudflare's ephemeral edge cache).
 * - Forces Discord `allowed_mentions: { parse: [] }` so pings are impossible.
 * - Keeps `DISCORD_WEBHOOK_URL` strictly inside Cloudflare Worker Secrets.
 * - CORS strictly allowlists the official GitHub Pages site and local Web Dashboard.
 */

const MAX_BODY_BYTES = 2048;
const MAX_REPORTS_PER_HOUR = 5;
const COOLDOWN_SECONDS = 30;

const CATEGORIES = {
  wrong_location: {
    title: "Wrong / Missing Location",
    color: 0xff6b9d, // Vice pink
  },
  missing_vehicle: {
    title: "Missing / Wrong Vehicle",
    color: 0x3ce4ff, // Vice cyan
  },
  missing_song: {
    title: "Missing / Wrong Radio Track",
    color: 0xb075ff, // Vice purple
  },
  wrong_activity: {
    title: "Wrong / Stuck Activity",
    color: 0xffa857, // Vice sunset orange
  },
  bug_report: {
    title: "Bug Report",
    color: 0xf87171, // Coral red
  },
  suggestion: {
    title: "Feature / Mod Suggestion",
    color: 0x34d399, // Vice mint
  },
};

const VERSION_RE = /^\d+\.\d+\.\d+(?:-[A-Za-z0-9.]{1,20})?$/;
const HEX_HASH_RE = /^0[xX][0-9a-fA-F]{1,16}$/;
const SLUG_RE = /^[a-z0-9_-]{1,32}$/;
const DIGITS_RE = /^-?\d{1,20}$/;

function resolveAllowedOrigin(request) {
  const origin = request.headers.get("Origin") || "";
  if (
    origin === "https://michaelpopi1.github.io" ||
    /^http:\/\/(127\.0\.0\.1|localhost)(:\d{1,5})?$/.test(origin)
  ) {
    return origin;
  }
  return "";
}

function corsHeaders(request) {
  const allowed = resolveAllowedOrigin(request);
  if (!allowed) return {};
  return {
    "Access-Control-Allow-Origin": allowed,
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, Accept",
    "Access-Control-Max-Age": "86400",
    Vary: "Origin",
  };
}

function jsonResponse(obj, status = 200, request = null) {
  return new Response(JSON.stringify(obj), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": "no-store",
      ...(request ? corsHeaders(request) : {}),
    },
  });
}

function cleanText(val, maxLen) {
  if (typeof val !== "string") return "";
  return val
    .replace(/[\x00-\x1f\x7f]/g, " ")
    .replace(/https?:\/\/\S+/gi, "[url]")
    .replace(/@(everyone|here)/gi, "@ $1")
    .replace(/<[@#][!&]?\d+>/g, "")
    .replace(/[`*_~|>]/g, "")
    .replace(/\s+/g, " ")
    .trim()
    .slice(0, maxLen);
}

function cleanCoords(raw) {
  if (!Array.isArray(raw) || raw.length !== 3) return null;
  const nums = raw.map((v) => Number(v));
  if (!nums.every((n) => Number.isFinite(n) && n >= -25000 && n <= 25000)) {
    return null;
  }
  return nums.map((n) => Math.round(n * 10) / 10);
}

async function sha256Hex(text) {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text));
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

/**
 * Lightweight edge-cache rate limiter (no KV/DO required).
 * Uses a rotating hourly salted SHA-256 hash of CF-Connecting-IP; raw IP is never logged.
 */
async function checkRateLimit(request, env) {
  const ip = request.headers.get("CF-Connecting-IP") || "unknown";
  const nowSec = Math.floor(Date.now() / 1000);
  const hourBucket = Math.floor(nowSec / 3600);
  const salt = env.RATE_LIMIT_SALT || "gta6-rpc-feedback-v1";
  const keyHash = await sha256Hex(`${salt}:${hourBucket}:${ip}`);
  const cache = caches.default;
  const cacheKey = new Request(`https://ratelimit.internal/gta6-rpc/${keyHash}`);

  let count = 0;
  let lastTs = 0;
  const cached = await cache.match(cacheKey);
  if (cached) {
    try {
      const prev = await cached.json();
      count = Number(prev.count) || 0;
      lastTs = Number(prev.lastTs) || 0;
    } catch {
      count = 0;
      lastTs = 0;
    }
  }

  if (lastTs > 0 && nowSec - lastTs < COOLDOWN_SECONDS) {
    return { allowed: false, retryAfter: COOLDOWN_SECONDS - (nowSec - lastTs) };
  }
  if (count >= MAX_REPORTS_PER_HOUR) {
    return { allowed: false, retryAfter: 3600 - (nowSec % 3600) };
  }

  const next = new Response(JSON.stringify({ count: count + 1, lastTs: nowSec }), {
    headers: {
      "Content-Type": "application/json",
      "Cache-Control": "public, max-age=3600",
    },
  });
  await cache.put(cacheKey, next);
  return { allowed: true, retryAfter: 0 };
}

function buildHotfixHint(category, data) {
  if (category === "wrong_location" && data.coords) {
    const [x, y, z] = data.coords;
    const guess = data.place || data.region || "New Place Name";
    return `places_add: ["${guess}", 2, ${x}, ${y}, ${z}]`;
  }
  if (category === "missing_vehicle" && data.vehicle_model) {
    return `vehicles_patch: "${data.vehicle_model.toUpperCase()}": ["Vehicle Name", "Driving"]`;
  }
  if (category === "missing_song" && data.radio_song_hash) {
    return `radio_tracks_patch: "${data.radio_song_hash}": ["Song Title", "Artist", 0]`;
  }
  return "";
}

function buildDiscordEmbed(categoryKey, catMeta, data) {
  const fields = [];
  if (data.region || data.place) {
    const loc = data.place && data.region
      ? `${data.place} (${data.region})`
      : (data.place || data.region);
    fields.push({ name: "Location", value: loc, inline: true });
  }
  if (data.coords) {
    const [x, y, z] = data.coords;
    fields.push({ name: "Coords (X, Y, Z)", value: `\`${x}, ${y}, ${z}\``, inline: true });
  }
  if (data.vehicle_model || data.vehicle_name) {
    const veh = [data.vehicle_name, data.vehicle_model ? `\`${data.vehicle_model}\`` : ""]
      .filter(Boolean)
      .join(" ");
    fields.push({ name: "Vehicle", value: veh, inline: true });
  }
  if (data.radio_station || data.radio_song || data.radio_song_hash) {
    const radioParts = [];
    if (data.radio_station) radioParts.push(data.radio_station);
    if (data.radio_song) radioParts.push(data.radio_song);
    if (data.radio_song_hash) radioParts.push(`hash \`${data.radio_song_hash}\``);
    fields.push({ name: "Radio", value: radioParts.join(" • "), inline: false });
  }
  if (data.activity) {
    fields.push({ name: "Detected Activity", value: data.activity, inline: true });
  }
  if (data.note) {
    fields.push({ name: "Details", value: data.note, inline: false });
  }
  if (data.rpc_line1 || data.rpc_line2) {
    const lines = [data.rpc_line1, data.rpc_line2].filter(Boolean).join("\n");
    fields.push({ name: "Discord Card Shown", value: `\`\`\`\n${lines}\n\`\`\``, inline: false });
  }
  const hint = buildHotfixHint(categoryKey, data);
  if (hint) {
    fields.push({ name: "hotfix.json Template", value: `\`\`\`json\n${hint}\n\`\`\``, inline: false });
  }

  const sourceLabel =
    data.source === "website" ? "Website Report"
      : data.source === "dashboard" ? "Web Dashboard Report"
      : "In-Game Report";

  const metaBits = [`Mod v${data.mod_version}`];
  if (data.vise_version) metaBits.push(`VISE ${data.vise_version}`);
  if (data.runner) metaBits.push(`Runner: ${data.runner}`);

  return {
    allowed_mentions: { parse: [] },
    embeds: [
      {
        title: `${sourceLabel}: ${catMeta.title}`,
        color: catMeta.color,
        fields,
        footer: { text: metaBits.join("  •  ") },
        timestamp: new Date().toISOString(),
      },
    ],
  };
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);

    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: corsHeaders(request) });
    }

    if (request.method === "GET" && (url.pathname === "/" || url.pathname === "/health")) {
      return jsonResponse({ ok: true, service: "gta6-rpc-feedback" }, 200, request);
    }

    if (request.method !== "POST" || url.pathname !== "/report") {
      return jsonResponse({ ok: false, error: "not_found" }, 404, request);
    }

    if (!env.DISCORD_WEBHOOK_URL) {
      return jsonResponse({ ok: false, error: "server_not_configured" }, 503, request);
    }

    const contentLength = Number(request.headers.get("content-length") || 0);
    if (contentLength > MAX_BODY_BYTES) {
      return jsonResponse({ ok: false, error: "payload_too_large" }, 413, request);
    }

    const rawText = await request.text();
    if (rawText.length > MAX_BODY_BYTES) {
      return jsonResponse({ ok: false, error: "payload_too_large" }, 413, request);
    }

    let body;
    try {
      body = JSON.parse(rawText);
    } catch {
      return jsonResponse({ ok: false, error: "invalid_json" }, 400, request);
    }
    if (!body || typeof body !== "object" || Array.isArray(body)) {
      return jsonResponse({ ok: false, error: "invalid_payload" }, 400, request);
    }

    const category = typeof body.category === "string" ? body.category.trim() : "";
    const catMeta = CATEGORIES[category];
    if (!catMeta) {
      return jsonResponse({ ok: false, error: "invalid_category" }, 400, request);
    }

    const modVersion = typeof body.mod_version === "string" ? body.mod_version.trim() : "";
    if (!VERSION_RE.test(modVersion)) {
      return jsonResponse({ ok: false, error: "invalid_version" }, 400, request);
    }

    const rl = await checkRateLimit(request, env);
    if (!rl.allowed) {
      return jsonResponse({ ok: false, error: "rate_limited", retry_after: rl.retryAfter }, 429, request);
    }

    const rawVeh = typeof body.vehicle_model === "string" ? body.vehicle_model.trim() : "";
    const rawRunner = typeof body.runner === "string" ? body.runner.trim().toLowerCase() : "";
    const rawSongHash = body.radio_song_hash != null ? String(body.radio_song_hash).trim() : "";
    const rawSource = typeof body.source === "string" ? body.source.trim().toLowerCase() : "phone";
    const source = (rawSource === "website" || rawSource === "dashboard") ? rawSource : "phone";

    const data = {
      source,
      mod_version: modVersion,
      vise_version: cleanText(body.vise_version, 32),
      runner: SLUG_RE.test(rawRunner) ? rawRunner : "",
      coords: cleanCoords(body.coords),
      region: cleanText(body.region, 64),
      place: cleanText(body.place, 64),
      vehicle_model: HEX_HASH_RE.test(rawVeh) ? rawVeh : "",
      vehicle_name: cleanText(body.vehicle_name, 64),
      radio_station: cleanText(body.radio_station, 64),
      radio_song_hash: DIGITS_RE.test(rawSongHash) && rawSongHash !== "0" ? rawSongHash : "",
      radio_song: cleanText(body.radio_song, 96),
      activity: cleanText(body.activity, 64),
      note: cleanText(body.note, 280),
      rpc_line1: cleanText(body.rpc_line1, 128),
      rpc_line2: cleanText(body.rpc_line2, 128),
    };

    const discordPayload = buildDiscordEmbed(category, catMeta, data);
    const resp = await fetch(env.DISCORD_WEBHOOK_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(discordPayload),
    });

    if (!resp.ok) {
      return jsonResponse({ ok: false, error: "upstream_error" }, 502, request);
    }

    return jsonResponse({ ok: true }, 200, request);
  },
};
