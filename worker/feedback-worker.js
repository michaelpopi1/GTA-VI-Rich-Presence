import { DurableObject } from "cloudflare:workers";

/**
 * GTA VI Discord Rich Presence — Open-Source Feedback Relay, Profile Preview & Live Visitor Counter
 * Cloudflare Worker (free tier: 100,000 requests/day + SQLite Durable Object)
 *
 * Privacy & Security Guarantees:
 * - POST /report strictly accepts ONLY fixed preset report categories + game telemetry
 *   (coords, region/place, vehicle/radio hashes, runner, mod/VISE version) and
 *   optional heavily sanitized short notes (<=280 chars, URLs/mentions stripped).
 * - GET /discord-user/<id> looks up ONLY public Discord profile display fields
 *   (display name, username, avatar, avatar decoration, banner, accent color, tag)
 *   using a read-only `DISCORD_BOT_TOKEN` Worker Secret, with 10-min edge caching.
 * - POST /visit & GET /visits track anonymous active visitor count ("Online Now") and
 *   total visits inside a SQLite Durable Object using an ephemeral random session ID
 *   (zero cookies, zero accounts, zero raw IPs stored).
 * - NEVER stores or forwards raw IP addresses (rate-limiting uses a salted
 *   rotating SHA-256 hash stored only in Cloudflare's ephemeral edge cache).
 * - Forces Discord `allowed_mentions: { parse: [] }` so pings are impossible.
 * - Keeps `DISCORD_WEBHOOK_URL` and `DISCORD_BOT_TOKEN` strictly in Worker Secrets.
 * - CORS strictly allowlists the official GitHub Pages site and local Web Dashboard.
 */

const MAX_BODY_BYTES = 2048;
const MAX_VISIT_BODY_BYTES = 256;
const MAX_REPORTS_PER_HOUR = 5;
const COOLDOWN_SECONDS = 30;
const MAX_LOOKUPS_PER_MINUTE = 20;
const MAX_VISIT_PINGS_PER_MINUTE = 24;
const MAX_NEW_VISITS_PER_10MIN = 5;
const ACTIVE_VISITOR_TTL_MS = 120_000;
const SEEN_VISIT_TTL_MS = 86_400_000;
const PROFILE_CACHE_TTL_SEC = 600;
const VISITOR_ID_RE = /^[a-f0-9-]{16,40}$/;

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
const SNOWFLAKE_RE = /^\d{17,20}$/;
const HEX_COLOR_RE = /^#[0-9a-fA-F]{6}$/;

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

function isAllowedReferer(request) {
  const ref = request.headers.get("Referer") || "";
  return (
    ref.startsWith("https://michaelpopi1.github.io/") ||
    /^http:\/\/(127\.0\.0\.1|localhost)(:\d{1,5})?\//.test(ref)
  );
}

function jsonResponse(obj, status = 200, request = null, cacheControl = "no-store") {
  return new Response(JSON.stringify(obj), {
    status,
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": cacheControl,
      "X-Content-Type-Options": "nosniff",
      "Referrer-Policy": "no-referrer",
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

async function checkLookupRateLimit(request, env, ctx) {
  const ip = request.headers.get("CF-Connecting-IP") || "unknown";
  const nowSec = Math.floor(Date.now() / 1000);
  const minBucket = Math.floor(nowSec / 60);
  const salt = env.RATE_LIMIT_SALT || "gta6-rpc-lookup-v1";
  const keyHash = await sha256Hex(`${salt}:${minBucket}:${ip}`);
  const cache = caches.default;
  const cacheKey = new Request(`https://ratelimit.internal/gta6-rpc-lookup/${keyHash}`);

  let count = 0;
  const cached = await cache.match(cacheKey);
  if (cached) {
    try {
      count = Number((await cached.json()).count) || 0;
    } catch {
      count = 0;
    }
  }
  if (count >= MAX_LOOKUPS_PER_MINUTE) {
    return { allowed: false, retryAfter: 60 - (nowSec % 60) };
  }
  const next = new Response(JSON.stringify({ count: count + 1 }), {
    headers: {
      "Content-Type": "application/json",
      "Cache-Control": "public, max-age=60",
    },
  });
  ctx.waitUntil(cache.put(cacheKey, next));
  return { allowed: true, retryAfter: 0 };
}

async function checkVisitorRateLimit(request, env, ctx, wantNewVisit) {
  const ip = request.headers.get("CF-Connecting-IP") || "unknown";
  const nowSec = Math.floor(Date.now() / 1000);
  const salt = env.RATE_LIMIT_SALT || "gta6-rpc-visit-v1";
  const cache = caches.default;

  const minBucket = Math.floor(nowSec / 60);
  const pingHash = await sha256Hex(`${salt}:ping:${minBucket}:${ip}`);
  const pingKey = new Request(`https://ratelimit.internal/gta6-rpc-visit-ping/${pingHash}`);
  let pings = 0;
  const cachedPing = await cache.match(pingKey);
  if (cachedPing) {
    try {
      pings = Number((await cachedPing.json()).count) || 0;
    } catch {
      pings = 0;
    }
  }
  if (pings >= MAX_VISIT_PINGS_PER_MINUTE) {
    return { allowed: false, allowNewVisit: false };
  }
  ctx.waitUntil(
    cache.put(
      pingKey,
      new Response(JSON.stringify({ count: pings + 1 }), {
        headers: { "Content-Type": "application/json", "Cache-Control": "public, max-age=60" },
      })
    )
  );

  let allowNewVisit = false;
  if (wantNewVisit) {
    const tenMinBucket = Math.floor(nowSec / 600);
    const nvHash = await sha256Hex(`${salt}:nv:${tenMinBucket}:${ip}`);
    const nvKey = new Request(`https://ratelimit.internal/gta6-rpc-visit-nv/${nvHash}`);
    let nvCount = 0;
    const cachedNv = await cache.match(nvKey);
    if (cachedNv) {
      try {
        nvCount = Number((await cachedNv.json()).count) || 0;
      } catch {
        nvCount = 0;
      }
    }
    if (nvCount < MAX_NEW_VISITS_PER_10MIN) {
      allowNewVisit = true;
      ctx.waitUntil(
        cache.put(
          nvKey,
          new Response(JSON.stringify({ count: nvCount + 1 }), {
            headers: { "Content-Type": "application/json", "Cache-Control": "public, max-age=600" },
          })
        )
      );
    }
  }

  return { allowed: true, allowNewVisit };
}

/**
 * Privacy-first SQLite Durable Object tracking live active visitors ("Online Now")
 * and persistent total visits using ephemeral random session IDs (zero PII/cookies).
 */
export class VisitorCounter extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    ctx.blockConcurrencyWhile(async () => {
      this.ctx.storage.sql.exec(`
        CREATE TABLE IF NOT EXISTS meta (
          k TEXT PRIMARY KEY,
          v INTEGER NOT NULL
        );
        INSERT OR IGNORE INTO meta (k, v) VALUES ('total_visits', 0);
        CREATE TABLE IF NOT EXISTS active_sessions (
          vid TEXT PRIMARY KEY,
          expires_at INTEGER NOT NULL
        );
        CREATE TABLE IF NOT EXISTS seen_visits (
          vid TEXT PRIMARY KEY,
          expires_at INTEGER NOT NULL
        );
      `);
    });
  }

  async recordVisit(vid, countNewVisit) {
    const now = Date.now();
    this.ctx.storage.sql.exec("DELETE FROM active_sessions WHERE expires_at <= ?", now);
    this.ctx.storage.sql.exec("DELETE FROM seen_visits WHERE expires_at <= ?", now);
    this.ctx.storage.sql.exec(
      "INSERT INTO active_sessions (vid, expires_at) VALUES (?, ?) ON CONFLICT(vid) DO UPDATE SET expires_at = excluded.expires_at",
      vid,
      now + ACTIVE_VISITOR_TTL_MS
    );

    if (countNewVisit) {
      const seen = this.ctx.storage.sql
        .exec("SELECT 1 AS ok FROM seen_visits WHERE vid = ?", vid)
        .toArray();
      if (seen.length === 0) {
        this.ctx.storage.sql.exec(
          "INSERT INTO seen_visits (vid, expires_at) VALUES (?, ?)",
          vid,
          now + SEEN_VISIT_TTL_MS
        );
        this.ctx.storage.sql.exec("UPDATE meta SET v = v + 1 WHERE k = 'total_visits'");
      }
    }

    const activeRow = this.ctx.storage.sql
      .exec("SELECT COUNT(*) AS c FROM active_sessions WHERE expires_at > ?", now)
      .one();
    const totalRow = this.ctx.storage.sql
      .exec("SELECT v FROM meta WHERE k = 'total_visits'")
      .one();
    return {
      online: Math.max(1, Number(activeRow.c) || 1),
      total: Math.max(1, Number(totalRow.v) || 1),
    };
  }

  async getStats() {
    const now = Date.now();
    this.ctx.storage.sql.exec("DELETE FROM active_sessions WHERE expires_at <= ?", now);
    const activeRow = this.ctx.storage.sql
      .exec("SELECT COUNT(*) AS c FROM active_sessions WHERE expires_at > ?", now)
      .one();
    const totalRow = this.ctx.storage.sql
      .exec("SELECT v FROM meta WHERE k = 'total_visits'")
      .one();
    return {
      online: Math.max(0, Number(activeRow.c) || 0),
      total: Math.max(0, Number(totalRow.v) || 0),
    };
  }
}

async function handleVisitorRoute(request, env, ctx, isPost) {
  const reqOrigin = request.headers.get("Origin") || "";
  if (reqOrigin && !resolveAllowedOrigin(request)) {
    return jsonResponse({ ok: false, error: "forbidden_origin" }, 403, request);
  }
  if (!reqOrigin && isPost && !isAllowedReferer(request)) {
    return jsonResponse({ ok: false, error: "forbidden_origin" }, 403, request);
  }
  if (!env.VISITOR_COUNTER) {
    return jsonResponse({ ok: true, configured: false }, 200, request);
  }

  try {
    const stub = env.VISITOR_COUNTER.getByName("site-visitors");
    if (!isPost) {
      const stats = await stub.getStats();
      return jsonResponse({ ok: true, configured: true, online: stats.online, total: stats.total }, 200, request);
    }

    const cl = Number(request.headers.get("content-length") || 0);
    if (cl > MAX_VISIT_BODY_BYTES) {
      return jsonResponse({ ok: false, error: "payload_too_large" }, 413, request);
    }
    const raw = await request.text();
    if (raw.length > MAX_VISIT_BODY_BYTES) {
      return jsonResponse({ ok: false, error: "payload_too_large" }, 413, request);
    }
    let body = {};
    try {
      body = raw ? JSON.parse(raw) : {};
    } catch {
      return jsonResponse({ ok: false, error: "invalid_json" }, 400, request);
    }
    const vid = typeof body.vid === "string" ? body.vid.trim().toLowerCase() : "";
    if (!VISITOR_ID_RE.test(vid)) {
      return jsonResponse({ ok: false, error: "invalid_visitor_id" }, 400, request);
    }
    const wantNew = body.new_visit === true;
    const rl = await checkVisitorRateLimit(request, env, ctx, wantNew);
    if (!rl.allowed) {
      return jsonResponse({ ok: false, error: "rate_limited" }, 429, request);
    }

    const stats = await stub.recordVisit(vid, rl.allowNewVisit);
    return jsonResponse({ ok: true, configured: true, online: stats.online, total: stats.total }, 200, request);
  } catch (err) {
    console.error(JSON.stringify({ message: "visitor_counter_error", error: err instanceof Error ? err.message : String(err) }));
    return jsonResponse({ ok: false, error: "counter_unavailable" }, 503, request);
  }
}

function buildPublicDiscordProfile(u) {
  const id = String(u.id || "");
  const username = cleanText(u.username || "", 40);
  const displayName = cleanText(u.global_name || u.username || "", 40) || username;

  let avatarUrl = "";
  if (typeof u.avatar === "string" && /^[a-zA-Z0-9_]+$/.test(u.avatar)) {
    const ext = u.avatar.startsWith("a_") ? "gif" : "png";
    avatarUrl = `https://cdn.discordapp.com/avatars/${id}/${u.avatar}.${ext}?size=256`;
  } else {
    let idx = 0;
    try {
      if (u.discriminator && u.discriminator !== "0") {
        idx = Number(u.discriminator) % 5;
      } else {
        idx = Number((BigInt(id) >> 22n) % 6n);
      }
    } catch {
      idx = 0;
    }
    avatarUrl = `https://cdn.discordapp.com/embed/avatars/${idx}.png`;
  }

  let bannerUrl = "";
  if (typeof u.banner === "string" && /^[a-zA-Z0-9_]+$/.test(u.banner)) {
    const ext = u.banner.startsWith("a_") ? "gif" : "png";
    bannerUrl = `https://cdn.discordapp.com/banners/${id}/${u.banner}.${ext}?size=600`;
  }

  let bannerColor = "";
  if (typeof u.banner_color === "string" && HEX_COLOR_RE.test(u.banner_color)) {
    bannerColor = u.banner_color;
  } else if (typeof u.accent_color === "number" && Number.isFinite(u.accent_color)) {
    bannerColor = "#" + Math.max(0, Math.min(0xffffff, u.accent_color)).toString(16).padStart(6, "0");
  }

  let decorationUrl = "";
  const decoAsset = u.avatar_decoration_data && typeof u.avatar_decoration_data.asset === "string"
    ? u.avatar_decoration_data.asset
    : "";
  if (decoAsset && /^[a-zA-Z0-9_]+$/.test(decoAsset)) {
    decorationUrl = `https://cdn.discordapp.com/avatar-decoration-presets/${decoAsset}.png?size=240&passthrough=true`;
  }

  let displayNameStyle = null;
  if (u.display_name_styles && typeof u.display_name_styles === "object") {
    const dns = u.display_name_styles;
    const fontId = Number.isInteger(dns.font_id) ? dns.font_id : null;
    const effectId = Number.isInteger(dns.effect_id) ? dns.effect_id : null;
    const rawColors = Array.isArray(dns.colors) ? dns.colors : [];
    const hexColors = rawColors
      .filter((c) => typeof c === "number" && Number.isFinite(c) && c >= 0 && c <= 0xffffff)
      .slice(0, 5)
      .map((c) => "#" + Math.round(c).toString(16).padStart(6, "0"));
    if (fontId !== null || effectId !== null || hexColors.length > 0) {
      displayNameStyle = {
        font_id: fontId,
        effect_id: effectId,
        colors: hexColors,
      };
    }
  }

  let nameplatePalette = "";
  if (
    u.collectibles &&
    typeof u.collectibles === "object" &&
    u.collectibles.nameplate &&
    typeof u.collectibles.nameplate.palette === "string"
  ) {
    nameplatePalette = cleanText(u.collectibles.nameplate.palette, 24).toLowerCase();
  }

  const guildObj = (u.primary_guild && typeof u.primary_guild === "object")
    ? u.primary_guild
    : (u.clan && typeof u.clan === "object" ? u.clan : null);
  const clanTag = guildObj && typeof guildObj.tag === "string" ? cleanText(guildObj.tag, 6) : "";
  let clanBadgeUrl = "";
  const clanGuildId = guildObj && typeof guildObj.identity_guild_id === "string" ? guildObj.identity_guild_id : "";
  const clanBadge = guildObj && typeof guildObj.badge === "string" ? guildObj.badge : "";
  if (clanTag && SNOWFLAKE_RE.test(clanGuildId) && /^[a-zA-Z0-9_]+$/.test(clanBadge)) {
    clanBadgeUrl = `https://cdn.discordapp.com/clan-badges/${clanGuildId}/${clanBadge}.png?size=32`;
  }

  return {
    id,
    username,
    display_name: displayName,
    avatar_url: avatarUrl,
    banner_url: bannerUrl,
    banner_color: bannerColor,
    decoration_url: decorationUrl,
    display_name_style: displayNameStyle,
    nameplate_palette: nameplatePalette,
    clan_tag: clanTag,
    clan_badge_url: clanBadgeUrl,
  };
}

async function handleDiscordUserLookup(userId, request, env, ctx) {
  // Restrict bot-token profile lookups strictly to our website & local Web Dashboard
  if (!resolveAllowedOrigin(request) && !isAllowedReferer(request)) {
    return jsonResponse({ ok: false, error: "forbidden_origin" }, 403, request);
  }
  if (!SNOWFLAKE_RE.test(userId)) {
    return jsonResponse({ ok: false, error: "invalid_user_id" }, 400, request);
  }
  if (!env.DISCORD_BOT_TOKEN) {
    return jsonResponse({ ok: false, error: "discord_lookup_not_configured" }, 503, request);
  }

  const cache = caches.default;
  const cacheKey = new Request(`https://discord-profile.internal/v2/${userId}`);
  const cached = await cache.match(cacheKey);
  if (cached) {
    try {
      const payload = await cached.json();
      return jsonResponse(payload, 200, request, `public, max-age=${PROFILE_CACHE_TTL_SEC}`);
    } catch {
      // fall through to fresh fetch
    }
  }

  const rl = await checkLookupRateLimit(request, env, ctx);
  if (!rl.allowed) {
    return jsonResponse({ ok: false, error: "rate_limited", retry_after: rl.retryAfter }, 429, request);
  }

  const resp = await fetch(`https://discord.com/api/v10/users/${userId}`, {
    method: "GET",
    headers: {
      Authorization: `Bot ${env.DISCORD_BOT_TOKEN}`,
      Accept: "application/json",
      "User-Agent": "GTA-VI-Rich-Presence-Profile-Preview (https://michaelpopi1.github.io/GTA-VI-Rich-Presence/, 1.0)",
    },
  });

  if (resp.status === 404) {
    return jsonResponse({ ok: false, error: "user_not_found" }, 404, request);
  }
  if (resp.status === 429) {
    return jsonResponse({ ok: false, error: "discord_rate_limited" }, 429, request);
  }
  if (!resp.ok) {
    return jsonResponse({ ok: false, error: "upstream_error" }, 502, request);
  }

  let rawUser;
  try {
    rawUser = await resp.json();
  } catch {
    return jsonResponse({ ok: false, error: "upstream_error" }, 502, request);
  }

  const payload = { ok: true, user: buildPublicDiscordProfile(rawUser) };
  const toCache = new Response(JSON.stringify(payload), {
    headers: {
      "Content-Type": "application/json; charset=utf-8",
      "Cache-Control": `public, max-age=${PROFILE_CACHE_TTL_SEC}`,
    },
  });
  ctx.waitUntil(cache.put(cacheKey, toCache));
  return jsonResponse(payload, 200, request, `public, max-age=${PROFILE_CACHE_TTL_SEC}`);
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
  async fetch(request, env, ctx) {
    const url = new URL(request.url);

    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: corsHeaders(request) });
    }

    if (request.method === "GET" && (url.pathname === "/" || url.pathname === "/health")) {
      return jsonResponse(
        {
          ok: true,
          service: "gta6-rpc-feedback",
          discord_lookup: Boolean(env.DISCORD_BOT_TOKEN),
          visitor_counter: Boolean(env.VISITOR_COUNTER),
        },
        200,
        request
      );
    }

    if (request.method === "POST" && url.pathname === "/visit") {
      return handleVisitorRoute(request, env, ctx, true);
    }

    if (request.method === "GET" && url.pathname === "/visits") {
      return handleVisitorRoute(request, env, ctx, false);
    }

    if (request.method === "GET" && url.pathname.startsWith("/discord-user/")) {
      const userId = url.pathname.slice("/discord-user/".length).replace(/\/+$/, "");
      return handleDiscordUserLookup(userId, request, env, ctx);
    }

    if (request.method !== "POST" || url.pathname !== "/report") {
      return jsonResponse({ ok: false, error: "not_found" }, 404, request);
    }

    // Reject browser requests coming from unauthorized origins while keeping Python bridge calls (no Origin) allowed
    const reqOrigin = request.headers.get("Origin") || "";
    if (reqOrigin && !resolveAllowedOrigin(request)) {
      return jsonResponse({ ok: false, error: "forbidden_origin" }, 403, request);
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
