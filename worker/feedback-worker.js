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

const MAX_BODY_BYTES = 524_288;
const MAX_SCREENSHOT_BYTES = 350_000;
const MAX_SCREENSHOT_B64 = 480_000;
const MAX_STORED_SCREENSHOTS = 100;
const MAX_VISIT_BODY_BYTES = 256;
const MAX_ADMIN_BODY_BYTES = 1024;
const MAX_REPORTS_PER_HOUR = 5;
const COOLDOWN_SECONDS = 30;
const MAX_LOOKUPS_PER_MINUTE = 20;
const MAX_STATUS_LOOKUPS_PER_MINUTE = 30;
const MAX_ADMIN_AUTH_FAILS_PER_5MIN = 10;
const MAX_VISIT_PINGS_PER_MINUTE = 24;
const MAX_NEW_VISITS_PER_10MIN = 5;
const MAX_STORED_REPORTS = 1000;
const ACTIVE_VISITOR_TTL_MS = 120_000;
const ACTIVE_PLAYER_TTL_MS = 600_000;
const SEEN_VISIT_TTL_MS = 86_400_000;
const PROFILE_CACHE_TTL_SEC = 600;
const VISITOR_ID_RE = /^[a-f0-9-]{16,40}$/;
const REPORT_ID_RE = /^RPC-[23456789ABCDEFGHJKLMNPQRSTUVWXYZ]{4,8}$/;
const REPORT_ID_ALPHABET = "23456789ABCDEFGHJKLMNPQRSTUVWXYZ";
const VALID_REPORT_STATUSES = new Set(["open", "seen", "investigating", "fixed", "wontfix"]);

const CATEGORIES = {
  rpc_not_showing: {
    title: "RPC Not Showing on Discord",
    color: 0xf43f5e, // Rose red
  },
  wrong_location: {
    title: "Wrong / Missing Location",
    color: 0xff6b9d, // Vice pink
  },
  wrong_mission: {
    title: "Wrong Mission / Save Progress",
    color: 0x60a5fa, // Vice sky blue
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

function parseValidatedScreenshot(rawVal) {
  if (typeof rawVal !== "string" || !rawVal.trim()) return { present: false, ok: true, value: null };
  let b64 = rawVal.trim();
  const dataUrlMatch = b64.match(/^data:image\/(?:jpeg|jpg|png|webp);base64,([A-Za-z0-9+/=\s]+)$/i);
  if (dataUrlMatch) {
    b64 = dataUrlMatch[1];
  }
  b64 = b64.replace(/\s+/g, "");
  if (!b64 || b64.length > MAX_SCREENSHOT_B64 || !/^[A-Za-z0-9+/]+={0,2}$/.test(b64)) {
    return { present: true, ok: false, value: null };
  }
  let binStr;
  try {
    binStr = atob(b64);
  } catch {
    return { present: true, ok: false, value: null };
  }
  if (binStr.length < 16 || binStr.length > MAX_SCREENSHOT_BYTES) {
    return { present: true, ok: false, value: null };
  }
  const bytes = new Uint8Array(binStr.length);
  for (let i = 0; i < binStr.length; i++) {
    bytes[i] = binStr.charCodeAt(i);
  }
  let mime = "";
  let ext = "";
  if (bytes[0] === 0xff && bytes[1] === 0xd8 && bytes[2] === 0xff) {
    mime = "image/jpeg";
    ext = "jpg";
  } else if (
    bytes[0] === 0x89 && bytes[1] === 0x50 && bytes[2] === 0x4e && bytes[3] === 0x47 &&
    bytes[4] === 0x0d && bytes[5] === 0x0a && bytes[6] === 0x1a && bytes[7] === 0x0a
  ) {
    mime = "image/png";
    ext = "png";
  } else if (
    bytes[0] === 0x52 && bytes[1] === 0x49 && bytes[2] === 0x46 && bytes[3] === 0x46 &&
    bytes[8] === 0x57 && bytes[9] === 0x45 && bytes[10] === 0x42 && bytes[11] === 0x50
  ) {
    mime = "image/webp";
    ext = "webp";
  } else {
    return { present: true, ok: false, value: null };
  }
  return { present: true, ok: true, value: { bytes, b64, mime, ext } };
}

function generateReportId() {
  const bytes = new Uint8Array(5);
  crypto.getRandomValues(bytes);
  let out = "RPC-";
  for (let i = 0; i < bytes.length; i++) {
    out += REPORT_ID_ALPHABET[bytes[i] % REPORT_ID_ALPHABET.length];
  }
  return out;
}

async function verifyAdminToken(request, env) {
  const expected = typeof env.ADMIN_TOKEN === "string" ? env.ADMIN_TOKEN.trim() : "";
  if (!expected) return { configured: false, ok: false };
  const authHeader = request.headers.get("Authorization") || "";
  let provided = "";
  if (authHeader.startsWith("Bearer ")) {
    provided = authHeader.slice(7).trim();
  } else {
    provided = (request.headers.get("X-Admin-Token") || "").trim();
  }
  if (!provided) return { configured: true, ok: false };
  const enc = new TextEncoder();
  const [providedHash, expectedHash] = await Promise.all([
    crypto.subtle.digest("SHA-256", enc.encode(provided)),
    crypto.subtle.digest("SHA-256", enc.encode(expected)),
  ]);
  return {
    configured: true,
    ok: crypto.subtle.timingSafeEqual(providedHash, expectedHash),
  };
}

async function checkAdminFailRateLimit(request, env, ctx, recordFailure) {
  const ip = request.headers.get("CF-Connecting-IP") || "unknown";
  const nowSec = Math.floor(Date.now() / 1000);
  const bucket = Math.floor(nowSec / 300);
  const salt = env.RATE_LIMIT_SALT || "gta6-rpc-admin-v1";
  const keyHash = await sha256Hex(`${salt}:admin:${bucket}:${ip}`);
  const cache = caches.default;
  const cacheKey = new Request(`https://ratelimit.internal/gta6-rpc-admin/${keyHash}`);
  let fails = 0;
  const cached = await cache.match(cacheKey);
  if (cached) {
    try {
      fails = Number((await cached.json()).fails) || 0;
    } catch {
      fails = 0;
    }
  }
  if (fails >= MAX_ADMIN_AUTH_FAILS_PER_5MIN) {
    return { allowed: false, retryAfter: 300 - (nowSec % 300) };
  }
  if (recordFailure) {
    ctx.waitUntil(
      cache.put(
        cacheKey,
        new Response(JSON.stringify({ fails: fails + 1 }), {
          headers: { "Content-Type": "application/json", "Cache-Control": "public, max-age=300" },
        })
      )
    );
  }
  return { allowed: true, retryAfter: 0 };
}

async function checkStatusLookupRateLimit(request, env, ctx) {
  const ip = request.headers.get("CF-Connecting-IP") || "unknown";
  const nowSec = Math.floor(Date.now() / 1000);
  const minBucket = Math.floor(nowSec / 60);
  const salt = env.RATE_LIMIT_SALT || "gta6-rpc-status-v1";
  const keyHash = await sha256Hex(`${salt}:status:${minBucket}:${ip}`);
  const cache = caches.default;
  const cacheKey = new Request(`https://ratelimit.internal/gta6-rpc-status/${keyHash}`);
  let count = 0;
  const cached = await cache.match(cacheKey);
  if (cached) {
    try {
      count = Number((await cached.json()).count) || 0;
    } catch {
      count = 0;
    }
  }
  if (count >= MAX_STATUS_LOOKUPS_PER_MINUTE) {
    return { allowed: false, retryAfter: 60 - (nowSec % 60) };
  }
  ctx.waitUntil(
    cache.put(
      cacheKey,
      new Response(JSON.stringify({ count: count + 1 }), {
        headers: { "Content-Type": "application/json", "Cache-Control": "public, max-age=60" },
      })
    )
  );
  return { allowed: true, retryAfter: 0 };
}

/**
 * Privacy-first SQLite Durable Object storing spoiler-free RPC reports so the developer
 * can triage them in /admin (or via authenticated API) and reporters can check live fix
 * status using their anonymous RPC-XXXXX tracking ID.
 */
export class ReportInbox extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    ctx.blockConcurrencyWhile(async () => {
      this.ctx.storage.sql.exec(`
        CREATE TABLE IF NOT EXISTS reports (
          id TEXT PRIMARY KEY,
          created_at INTEGER NOT NULL,
          updated_at INTEGER NOT NULL,
          status TEXT NOT NULL DEFAULT 'open',
          fixed_in TEXT NOT NULL DEFAULT '',
          reply TEXT NOT NULL DEFAULT '',
          category TEXT NOT NULL,
          source TEXT NOT NULL,
          mod_version TEXT NOT NULL,
          vise_version TEXT NOT NULL DEFAULT '',
          runner TEXT NOT NULL DEFAULT '',
          region TEXT NOT NULL DEFAULT '',
          place TEXT NOT NULL DEFAULT '',
          coords TEXT NOT NULL DEFAULT '',
          vehicle_model TEXT NOT NULL DEFAULT '',
          vehicle_name TEXT NOT NULL DEFAULT '',
          radio_station TEXT NOT NULL DEFAULT '',
          radio_song TEXT NOT NULL DEFAULT '',
          radio_song_hash TEXT NOT NULL DEFAULT '',
          activity TEXT NOT NULL DEFAULT '',
          note TEXT NOT NULL DEFAULT '',
          rpc_line1 TEXT NOT NULL DEFAULT '',
          rpc_line2 TEXT NOT NULL DEFAULT '',
          diag TEXT NOT NULL DEFAULT '',
          screenshot TEXT NOT NULL DEFAULT '',
          screenshot_mime TEXT NOT NULL DEFAULT ''
        );
        CREATE INDEX IF NOT EXISTS idx_reports_created ON reports (created_at DESC);
        CREATE INDEX IF NOT EXISTS idx_reports_status ON reports (status, created_at DESC);
      `);
      const cols = this.ctx.storage.sql.exec("PRAGMA table_info(reports)").toArray();
      if (!cols.some((c) => c.name === "diag")) {
        this.ctx.storage.sql.exec("ALTER TABLE reports ADD COLUMN diag TEXT NOT NULL DEFAULT ''");
      }
      if (!cols.some((c) => c.name === "screenshot")) {
        this.ctx.storage.sql.exec("ALTER TABLE reports ADD COLUMN screenshot TEXT NOT NULL DEFAULT ''");
      }
      if (!cols.some((c) => c.name === "screenshot_mime")) {
        this.ctx.storage.sql.exec("ALTER TABLE reports ADD COLUMN screenshot_mime TEXT NOT NULL DEFAULT ''");
      }
    });
  }

  _serializeRow(row) {
    let coords = null;
    if (typeof row.coords === "string" && row.coords) {
      try {
        const parsed = JSON.parse(row.coords);
        if (Array.isArray(parsed) && parsed.length === 3) coords = parsed;
      } catch {
        coords = null;
      }
    }
    return {
      id: row.id,
      created_at: Number(row.created_at) || 0,
      updated_at: Number(row.updated_at) || 0,
      status: row.status || "open",
      fixed_in: row.fixed_in || "",
      reply: row.reply || "",
      category: row.category || "",
      source: row.source || "phone",
      mod_version: row.mod_version || "",
      vise_version: row.vise_version || "",
      runner: row.runner || "",
      region: row.region || "",
      place: row.place || "",
      coords,
      vehicle_model: row.vehicle_model || "",
      vehicle_name: row.vehicle_name || "",
      radio_station: row.radio_station || "",
      radio_song: row.radio_song || "",
      radio_song_hash: row.radio_song_hash || "",
      activity: row.activity || "",
      note: row.note || "",
      rpc_line1: row.rpc_line1 || "",
      rpc_line2: row.rpc_line2 || "",
      diag: row.diag || "",
      has_screenshot: Boolean(Number(row.has_screenshot) || (typeof row.screenshot === "string" && row.screenshot.length > 0)),
    };
  }

  async addReport(entry) {
    const now = Date.now();
    const id = typeof entry.id === "string" && REPORT_ID_RE.test(entry.id)
      ? entry.id
      : generateReportId();
    const coordsStr = Array.isArray(entry.coords) && entry.coords.length === 3
      ? JSON.stringify(entry.coords)
      : "";
    this.ctx.storage.sql.exec(
      `INSERT INTO reports (
        id, created_at, updated_at, status, fixed_in, reply,
        category, source, mod_version, vise_version, runner,
        region, place, coords, vehicle_model, vehicle_name,
        radio_station, radio_song, radio_song_hash, activity,
        note, rpc_line1, rpc_line2, diag, screenshot, screenshot_mime
      ) VALUES (?, ?, ?, 'open', '', '', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`,
      id,
      now,
      now,
      String(entry.category || ""),
      String(entry.source || "phone"),
      String(entry.mod_version || ""),
      String(entry.vise_version || ""),
      String(entry.runner || ""),
      String(entry.region || ""),
      String(entry.place || ""),
      coordsStr,
      String(entry.vehicle_model || ""),
      String(entry.vehicle_name || ""),
      String(entry.radio_station || ""),
      String(entry.radio_song || ""),
      String(entry.radio_song_hash || ""),
      String(entry.activity || ""),
      String(entry.note || ""),
      String(entry.rpc_line1 || ""),
      String(entry.rpc_line2 || ""),
      String(entry.diag || ""),
      String(entry.screenshot_b64 || ""),
      String(entry.screenshot_mime || "")
    );
    // Keep SQLite storage bounded to the newest MAX_STORED_REPORTS entries & MAX_STORED_SCREENSHOTS images
    this.ctx.storage.sql.exec(
      `DELETE FROM reports WHERE id IN (
        SELECT id FROM reports ORDER BY created_at DESC LIMIT -1 OFFSET ?
      )`,
      MAX_STORED_REPORTS
    );
    if (entry.screenshot_b64) {
      this.ctx.storage.sql.exec(
        `UPDATE reports SET screenshot = '', screenshot_mime = '' WHERE id IN (
          SELECT id FROM reports WHERE screenshot != '' ORDER BY created_at DESC LIMIT -1 OFFSET ?
        )`,
        MAX_STORED_SCREENSHOTS
      );
    }
    return { id, status: "open", created_at: now };
  }

  async listReports(opts = {}) {
    const statusFilter = typeof opts.status === "string" && VALID_REPORT_STATUSES.has(opts.status)
      ? opts.status
      : "";
    const catFilter = typeof opts.category === "string" && Object.prototype.hasOwnProperty.call(CATEGORIES, opts.category)
      ? opts.category
      : "";
    const limit = Math.max(1, Math.min(200, Number(opts.limit) || 100));
    const offset = Math.max(0, Number(opts.offset) || 0);

    const where = [];
    const params = [];
    if (statusFilter) {
      where.push("status = ?");
      params.push(statusFilter);
    }
    if (catFilter) {
      where.push("category = ?");
      params.push(catFilter);
    }
    const whereSql = where.length ? `WHERE ${where.join(" AND ")}` : "";
    const rows = this.ctx.storage.sql
      .exec(
        `SELECT id, created_at, updated_at, status, fixed_in, reply,
                category, source, mod_version, vise_version, runner,
                region, place, coords, vehicle_model, vehicle_name,
                radio_station, radio_song, radio_song_hash, activity,
                note, rpc_line1, rpc_line2, diag,
                CASE WHEN screenshot != '' THEN 1 ELSE 0 END AS has_screenshot
         FROM reports ${whereSql} ORDER BY created_at DESC LIMIT ? OFFSET ?`,
        ...params,
        limit,
        offset
      )
      .toArray();

    const countRows = this.ctx.storage.sql
      .exec("SELECT status, COUNT(*) AS c FROM reports GROUP BY status")
      .toArray();
    const counts = { total: 0, open: 0, seen: 0, investigating: 0, fixed: 0, wontfix: 0 };
    for (const r of countRows) {
      const n = Number(r.c) || 0;
      counts.total += n;
      if (Object.prototype.hasOwnProperty.call(counts, r.status)) {
        counts[r.status] = n;
      }
    }
    return {
      reports: rows.map((r) => this._serializeRow(r)),
      counts,
    };
  }

  async updateReport(id, patch = {}) {
    if (typeof id !== "string" || !REPORT_ID_RE.test(id)) return null;
    const existing = this.ctx.storage.sql
      .exec("SELECT * FROM reports WHERE id = ?", id)
      .toArray();
    if (existing.length === 0) return null;
    const cur = existing[0];
    const nextStatus = typeof patch.status === "string" && VALID_REPORT_STATUSES.has(patch.status)
      ? patch.status
      : cur.status;
    const nextFixedIn = typeof patch.fixed_in === "string"
      ? cleanText(patch.fixed_in, 48)
      : cur.fixed_in;
    const nextReply = typeof patch.reply === "string"
      ? cleanText(patch.reply, 280)
      : cur.reply;
    const now = Date.now();
    this.ctx.storage.sql.exec(
      "UPDATE reports SET status = ?, fixed_in = ?, reply = ?, updated_at = ? WHERE id = ?",
      nextStatus,
      nextFixedIn,
      nextReply,
      now,
      id
    );
    const updated = this.ctx.storage.sql
      .exec("SELECT * FROM reports WHERE id = ?", id)
      .one();
    return this._serializeRow(updated);
  }

  async deleteReport(id) {
    if (typeof id !== "string" || !REPORT_ID_RE.test(id)) return false;
    const existing = this.ctx.storage.sql
      .exec("SELECT id FROM reports WHERE id = ?", id)
      .toArray();
    if (existing.length === 0) return false;
    this.ctx.storage.sql.exec("DELETE FROM reports WHERE id = ?", id);
    return true;
  }

  async getScreenshot(id) {
    if (typeof id !== "string" || !REPORT_ID_RE.test(id)) return null;
    const rows = this.ctx.storage.sql
      .exec("SELECT screenshot, screenshot_mime FROM reports WHERE id = ?", id)
      .toArray();
    if (rows.length === 0 || !rows[0].screenshot) return null;
    return {
      b64: String(rows[0].screenshot),
      mime: String(rows[0].screenshot_mime || "image/jpeg"),
    };
  }

  async getPublicStatuses(ids) {
    const cleanIds = Array.isArray(ids)
      ? [...new Set(ids.map((s) => String(s || "").trim().toUpperCase()).filter((s) => REPORT_ID_RE.test(s)))].slice(0, 25)
      : [];
    const out = {};
    if (cleanIds.length === 0) return out;
    const placeholders = cleanIds.map(() => "?").join(",");
    const rows = this.ctx.storage.sql
      .exec(
        `SELECT id, category, status, fixed_in, reply, created_at, updated_at FROM reports WHERE id IN (${placeholders})`,
        ...cleanIds
      )
      .toArray();
    for (const r of rows) {
      out[r.id] = {
        id: r.id,
        category: r.category || "",
        status: r.status || "open",
        fixed_in: r.fixed_in || "",
        reply: r.reply || "",
        created_at: Number(r.created_at) || 0,
        updated_at: Number(r.updated_at) || 0,
      };
    }
    return out;
  }
}

function renderAdminHtml() {
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>GTA VI RPC — Report Inbox</title>
<style>
  :root{--bg:#0d0918;--card:#17102a;--card2:#1f1637;--line:rgba(255,255,255,.11);--txt:#f6f1ff;--muted:#b4a5d6;--pink:#ff5ea8;--cyan:#3ce4ff;--mint:#34d399;--amber:#fbbf24;--red:#f87171;--purple:#b075ff;}
  *{box-sizing:border-box}
  body{margin:0;font-family:system-ui,-apple-system,Segoe UI,Roboto,sans-serif;background:radial-gradient(circle at 12% 0%,rgba(255,94,168,.16),transparent 42%),radial-gradient(circle at 88% 10%,rgba(60,228,255,.13),transparent 45%),var(--bg);color:var(--txt);min-height:100vh}
  .wrap{max-width:1060px;margin:0 auto;padding:24px 16px 64px}
  .top{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-bottom:20px}
  h1{margin:0;font-size:1.35rem;background:linear-gradient(90deg,var(--pink),var(--cyan));-webkit-background-clip:text;color:transparent}
  .sub{margin:3px 0 0;color:var(--muted);font-size:.86rem}
  .card{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:18px;box-shadow:0 10px 30px rgba(0,0,0,.35)}
  .auth-box{max-width:440px;margin:48px auto}
  .auth-box h2{margin:0 0 8px;font-size:1.1rem}
  .row{display:flex;gap:10px;flex-wrap:wrap;align-items:center}
  input,select,textarea{background:#100b20;color:var(--txt);border:1px solid var(--line);border-radius:10px;padding:9px 12px;font:inherit;font-size:.88rem;outline:none}
  input:focus,select:focus,textarea:focus{border-color:var(--cyan)}
  button{cursor:pointer;font:inherit;font-size:.84rem;font-weight:600;border-radius:10px;padding:8px 13px;border:1px solid var(--line);background:var(--card2);color:var(--txt);transition:.15s}
  button:hover{border-color:rgba(255,255,255,.28);transform:translateY(-1px)}
  button.primary{background:linear-gradient(135deg,var(--pink),#a855f7);border-color:transparent;color:#fff}
  button.mint{background:rgba(52,211,153,.16);border-color:rgba(52,211,153,.45);color:#86efac}
  button.danger{background:rgba(248,113,113,.13);border-color:rgba(248,113,113,.38);color:#fca5a5}
  .pills{display:flex;gap:8px;flex-wrap:wrap;margin:14px 0}
  .pill{padding:6px 12px;border-radius:999px;font-size:.8rem;background:var(--card2);border:1px solid var(--line);color:var(--muted);cursor:pointer}
  .pill.active{background:rgba(60,228,255,.15);border-color:var(--cyan);color:#fff}
  .rep-list{display:flex;flex-direction:column;gap:14px;margin-top:16px}
  .rep{background:var(--card);border:1px solid var(--line);border-radius:15px;padding:16px}
  .rep-head{display:flex;justify-content:space-between;align-items:flex-start;gap:10px;flex-wrap:wrap;margin-bottom:10px}
  .badge{display:inline-flex;align-items:center;gap:5px;padding:3px 9px;border-radius:999px;font-size:.74rem;font-weight:700;letter-spacing:.02em;text-transform:uppercase}
  .st-open{background:rgba(251,191,36,.15);color:#fde68a;border:1px solid rgba(251,191,36,.4)}
  .st-seen{background:rgba(176,117,255,.16);color:#d8b4fe;border:1px solid rgba(176,117,255,.4)}
  .st-investigating{background:rgba(60,228,255,.16);color:#7dd3fc;border:1px solid rgba(60,228,255,.4)}
  .st-fixed{background:rgba(52,211,153,.16);color:#6ee7b7;border:1px solid rgba(52,211,153,.45)}
  .st-wontfix{background:rgba(148,163,184,.16);color:#cbd5e1;border:1px solid rgba(148,163,184,.35)}
  .rid{font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-weight:700;color:var(--cyan);font-size:.86rem}
  .meta{color:var(--muted);font-size:.8rem}
  .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:8px;margin:10px 0}
  .kv{background:rgba(255,255,255,.03);border:1px solid rgba(255,255,255,.06);border-radius:10px;padding:8px 10px}
  .kv b{display:block;font-size:.72rem;color:var(--muted);text-transform:uppercase;margin-bottom:2px}
  .kv span{font-size:.86rem;word-break:break-word}
  pre{margin:8px 0;padding:10px 12px;border-radius:10px;background:#090612;border:1px solid rgba(255,255,255,.08);overflow:auto;font-size:.8rem;color:#e2d9ff;white-space:pre-wrap}
  .triage{margin-top:12px;padding-top:12px;border-top:1px solid var(--line);display:grid;grid-template-columns:150px 170px 1fr auto;gap:8px;align-items:center}
  @media(max-width:760px){.triage{grid-template-columns:1fr}}
  .msg{font-size:.84rem;color:var(--mint);min-height:1.2em;margin-top:6px}
  .msg.err{color:var(--red)}
  .shot-box{margin:8px 0;display:flex;flex-direction:column;gap:8px;align-items:flex-start}
  .shot-img{max-width:100%;max-height:360px;border-radius:10px;border:1px solid var(--line);cursor:zoom-in;background:#090612}
  .shot-modal{position:fixed;inset:0;background:rgba(6,4,14,.9);display:flex;align-items:center;justify-content:center;padding:20px;z-index:99;cursor:zoom-out}
  .shot-modal img{max-width:96vw;max-height:92vh;border-radius:12px;border:1px solid var(--line);box-shadow:0 20px 60px rgba(0,0,0,.6)}
  .hidden{display:none!important}
</style>
</head>
<body>
<div class="wrap">
  <div class="top">
    <div>
      <h1>GTA VI RPC — Report Inbox</h1>
      <p class="sub">Review incoming reports, update status, and send anonymous fix updates back to reporters.</p>
    </div>
    <div id="topActions" class="row hidden">
      <button id="copyTriageBtn" type="button" class="mint">Copy Triage Bundle</button>
      <button id="refreshBtn" type="button">Refresh</button>
      <button id="logoutBtn" type="button" class="danger">Sign Out</button>
    </div>
  </div>

  <div id="authCard" class="card auth-box">
    <h2>Admin Sign In</h2>
    <p class="sub" style="margin-bottom:14px">Enter your Cloudflare Worker <code>ADMIN_TOKEN</code> secret.</p>
    <form id="authForm">
      <input id="tokenInput" type="password" placeholder="Paste ADMIN_TOKEN..." style="width:100%;margin-bottom:10px" autocomplete="current-password" required />
      <div class="row" style="justify-content:space-between">
        <label class="meta" style="display:flex;align-items:center;gap:6px"><input id="rememberChk" type="checkbox" /> Remember on this device</label>
        <button class="primary" type="submit">Unlock Inbox</button>
      </div>
      <div id="authMsg" class="msg err"></div>
    </form>
  </div>

  <div id="inboxApp" class="hidden">
    <div class="card">
      <div class="row" style="justify-content:space-between">
        <div id="statusPills" class="pills" style="margin:0"></div>
        <div class="row">
          <select id="catFilter">
            <option value="">All Categories</option>
            <option value="rpc_not_showing">RPC Not Showing on Discord</option>
            <option value="wrong_location">Wrong / Missing Location</option>
            <option value="wrong_mission">Wrong Mission / Save Progress</option>
            <option value="missing_vehicle">Missing / Wrong Vehicle</option>
            <option value="missing_song">Missing / Wrong Radio Track</option>
            <option value="wrong_activity">Wrong / Stuck Activity</option>
            <option value="bug_report">Bug Report</option>
            <option value="suggestion">Feature / Mod Suggestion</option>
          </select>
          <input id="searchInput" type="search" placeholder="Filter by ID, runner, note..." style="width:210px" />
        </div>
      </div>
    </div>
    <div id="listMsg" class="msg"></div>
    <div id="repList" class="rep-list"></div>
  </div>
</div>
<script>
(function(){
  const CAT_LABELS={rpc_not_showing:"RPC Not Showing on Discord",wrong_location:"Wrong / Missing Location",wrong_mission:"Wrong Mission / Save Progress",missing_vehicle:"Missing / Wrong Vehicle",missing_song:"Missing / Wrong Radio Track",wrong_activity:"Wrong / Stuck Activity",bug_report:"Bug Report",suggestion:"Feature / Mod Suggestion"};
  const ST_LABELS={open:"Open",seen:"Seen",investigating:"Investigating",fixed:"Fixed",wontfix:"Closed"};
  const QUICK_REPLIES=[
    {lbl:"Quick reply preset...",st:"",fx:"",rp:""},
    {lbl:"Fixed in latest hotfix",st:"fixed",fx:"Hotfix",rp:"Fixed in the latest live hotfix! Click Check for Updates in-game or in Web Dashboard to pull it now."},
    {lbl:"Fixed for v2.1.0",st:"fixed",fx:"v2.1.0",rp:"Thanks for reporting! This is fixed for the upcoming v2.1.0 release."},
    {lbl:"Check Discord Activity Privacy / non-admin",st:"seen",fx:"",rp:"Your game & VISE are detected fine! Check Discord Settings -> Activity Privacy -> Share your detected activity, and restart Discord non-admin."},
    {lbl:"Enable arRPC (Equibop / Vesktop)",st:"seen",fx:"",rp:"On Equibop or Vesktop, enable Rich Presence (arRPC) in Settings and click Test Presence in the Web Dashboard."},
    {lbl:"Update to latest version",st:"fixed",fx:"Latest",rp:"This was fixed in the latest release — grab the update from GitHub, PortWatch, or VISE!"},
    {lbl:"Seen — investigating now",st:"investigating",fx:"",rp:"Seen! Looking into this right now."}
  ];
  let adminToken=sessionStorage.getItem("gta6_rpc_admin_tok")||localStorage.getItem("gta6_rpc_admin_tok")||"";
  let activeStatus="open";
  let allReports=[];
  let visibleReports=[];

  const authCard=document.getElementById("authCard");
  const inboxApp=document.getElementById("inboxApp");
  const topActions=document.getElementById("topActions");
  const authMsg=document.getElementById("authMsg");
  const listMsg=document.getElementById("listMsg");
  const repList=document.getElementById("repList");
  const statusPills=document.getElementById("statusPills");
  const catFilter=document.getElementById("catFilter");
  const searchInput=document.getElementById("searchInput");

  function esc(s){return String(s==null?"":s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;").replace(/'/g,"&#39;");}
  function fmtDate(ms){if(!ms)return"";try{return new Date(ms).toLocaleString();}catch{return"";}}
  function hotfixHint(r){
    if(r.category==="wrong_location"&&Array.isArray(r.coords)&&r.coords.length===3){
      return 'places_add: ["'+(r.place||r.region||"New Place Name")+'", 2, '+r.coords.join(", ")+']';
    }
    if(r.category==="missing_vehicle"&&r.vehicle_model){
      return 'vehicles_patch: "'+r.vehicle_model.toUpperCase()+'": ["Vehicle Name", "Driving"]';
    }
    if(r.category==="missing_song"&&r.radio_song_hash){
      return 'radio_tracks_patch: "'+r.radio_song_hash+'": ["Song Title", "Artist", 0]';
    }
    return "";
  }

  async function api(path,opts){
    const o=Object.assign({headers:{}},opts||{});
    o.headers["Authorization"]="Bearer "+adminToken;
    if(o.body&&!o.headers["Content-Type"])o.headers["Content-Type"]="application/json";
    const r=await fetch(path,o);
    const d=await r.json().catch(()=>({}));
    return {ok:r.ok,status:r.status,data:d};
  }

  function renderPills(counts){
    const items=[["open","Open"],["seen","Seen"],["investigating","Investigating"],["fixed","Fixed"],["wontfix","Closed"],["","All"]];
    statusPills.innerHTML=items.map(([k,lbl])=>{
      const c=k===""?(counts.total||0):(counts[k]||0);
      return '<button type="button" class="pill'+(activeStatus===k?" active":"")+'" data-st="'+k+'">'+lbl+' ('+c+')</button>';
    }).join("");
    statusPills.querySelectorAll(".pill").forEach(b=>b.addEventListener("click",()=>{activeStatus=b.dataset.st;loadReports();}));
  }

  function renderList(){
    const q=searchInput.value.trim().toLowerCase();
    const filtered=allReports.filter(r=>{
      if(!q)return true;
      const hay=[r.id,r.category,r.runner,r.region,r.place,r.vehicle_name,r.vehicle_model,r.radio_station,r.radio_song,r.activity,r.note,r.rpc_line1,r.rpc_line2,r.diag,r.reply,r.fixed_in].join(" ").toLowerCase();
      return hay.includes(q);
    });
    visibleReports=filtered;
    if(!filtered.length){
      repList.innerHTML='<div class="card meta" style="text-align:center;padding:28px">No reports match this filter.</div>';
      return;
    }
    repList.innerHTML=filtered.map(r=>{
      const loc=[r.place,r.region&&r.region!==r.place?"("+r.region+")":""].filter(Boolean).join(" ");
      const veh=[r.vehicle_name,r.vehicle_model].filter(Boolean).join(" ");
      const rad=[r.radio_station,r.radio_song,r.radio_song_hash?"#"+r.radio_song_hash:""].filter(Boolean).join(" • ");
      const cardTxt=[r.rpc_line1,r.rpc_line2].filter(Boolean).join("\\n");
      const hint=hotfixHint(r);
      const srcLbl=r.source==="website"?"Website":r.source==="dashboard"?"Web Dashboard":"In-Game Phone";
      return '<article class="rep" data-id="'+esc(r.id)+'">'+
        '<div class="rep-head">'+
          '<div class="row">'+
            '<span class="rid">'+esc(r.id)+'</span>'+
            '<span class="badge st-'+esc(r.status)+'">'+esc(ST_LABELS[r.status]||r.status)+'</span>'+
            '<strong>'+esc(CAT_LABELS[r.category]||r.category)+'</strong>'+
            (r.fixed_in?'<span class="badge st-fixed">'+esc(r.fixed_in)+'</span>':"")+
          '</div>'+
          '<div class="meta">'+esc(srcLbl)+' • Mod v'+esc(r.mod_version)+(r.vise_version?' • VISE '+esc(r.vise_version):"")+(r.runner?' • '+esc(r.runner):"")+' • '+esc(fmtDate(r.created_at))+'</div>'+
        '</div>'+
        '<div class="grid">'+
          (loc?'<div class="kv"><b>Location</b><span>'+esc(loc)+'</span></div>':"")+
          (r.coords?'<div class="kv"><b>Coords (X,Y,Z)</b><span>'+esc(r.coords.join(", "))+'</span></div>':"")+
          (r.activity?'<div class="kv"><b>Activity</b><span>'+esc(r.activity)+'</span></div>':"")+
          (veh?'<div class="kv"><b>Vehicle</b><span>'+esc(veh)+'</span></div>':"")+
          (rad?'<div class="kv"><b>Radio</b><span>'+esc(rad)+'</span></div>':"")+
        '</div>'+
        (r.diag?'<div class="kv" style="margin:6px 0"><b>Anonymous Diagnostics</b><span style="font-family:ui-monospace,monospace;font-size:.8rem">'+esc(r.diag)+'</span></div>':"")+
        (r.note?'<div class="kv" style="margin:6px 0"><b>User Details</b><span>'+esc(r.note)+'</span></div>':"")+
        (r.has_screenshot?'<div class="shot-box"><button type="button" class="b-shot">View Attached Screenshot</button><div class="shot-wrap"></div></div>':"")+
        (cardTxt?'<pre>'+esc(cardTxt)+'</pre>':"")+
        (hint?'<pre>'+esc(hint)+'</pre>':"")+
        '<div class="row" style="margin-top:10px">'+
          '<select class="f-preset" style="max-width:100%">'+
            QUICK_REPLIES.map((p,idx)=>'<option value="'+idx+'">'+esc(p.lbl)+'</option>').join("")+
          '</select>'+
        '</div>'+
        '<div class="triage">'+
          '<select class="f-st">'+
            ["open","seen","investigating","fixed","wontfix"].map(s=>'<option value="'+s+'"'+(r.status===s?" selected":"")+'>'+ST_LABELS[s]+'</option>').join("")+
          '</select>'+
          '<input class="f-fix" type="text" maxlength="48" placeholder="Fixed in (e.g. v2.1.0)" value="'+esc(r.fixed_in)+'" />'+
          '<input class="f-rep" type="text" maxlength="280" placeholder="Public reply shown to reporter..." value="'+esc(r.reply)+'" />'+
          '<div class="row">'+
            '<button type="button" class="mint b-save">Save</button>'+
            '<button type="button" class="danger b-del">Delete</button>'+
          '</div>'+
        '</div>'+
      '</article>';
    }).join("");

    repList.querySelectorAll(".rep").forEach(el=>{
      const id=el.dataset.id;
      const presetSel=el.querySelector(".f-preset");
      if(presetSel){
        presetSel.addEventListener("change",()=>{
          const p=QUICK_REPLIES[Number(presetSel.value)||0];
          if(!p||!p.st)return;
          el.querySelector(".f-st").value=p.st;
          if(p.fx)el.querySelector(".f-fix").value=p.fx;
          if(p.rp)el.querySelector(".f-rep").value=p.rp;
        });
      }
      const shotBtn=el.querySelector(".b-shot");
      if(shotBtn){
        shotBtn.addEventListener("click",async()=>{
          shotBtn.disabled=true;shotBtn.textContent="Loading screenshot...";
          try{
            const r=await fetch("/admin/reports/"+encodeURIComponent(id)+"/screenshot",{headers:{"Authorization":"Bearer "+adminToken}});
            if(!r.ok){shotBtn.textContent="Screenshot unavailable";return;}
            const blob=await r.blob();
            const objUrl=URL.createObjectURL(blob);
            const wrap=el.querySelector(".shot-wrap");
            wrap.innerHTML="";
            const img=document.createElement("img");
            img.src=objUrl;img.alt="Attached screenshot";img.className="shot-img";
            img.addEventListener("click",()=>{
              const m=document.createElement("div");m.className="shot-modal";
              const big=document.createElement("img");big.src=objUrl;big.alt="Attached screenshot";
              m.appendChild(big);
              m.addEventListener("click",()=>m.remove());
              document.body.appendChild(m);
            });
            wrap.appendChild(img);
            shotBtn.remove();
          }catch{
            shotBtn.disabled=false;shotBtn.textContent="Retry Screenshot";
          }
        });
      }
      el.querySelector(".b-save").addEventListener("click",async()=>{
        const st=el.querySelector(".f-st").value;
        const fx=el.querySelector(".f-fix").value.trim();
        const rp=el.querySelector(".f-rep").value.trim();
        listMsg.className="msg";listMsg.textContent="Saving "+id+"...";
        const res=await api("/admin/reports/"+encodeURIComponent(id),{method:"POST",body:JSON.stringify({status:st,fixed_in:fx,reply:rp})});
        if(res.ok){listMsg.textContent="Saved "+id+" ("+(ST_LABELS[st]||st)+").";loadReports();}
        else{listMsg.className="msg err";listMsg.textContent="Failed to save "+id+": "+(res.data.error||res.status);}
      });
      el.querySelector(".b-del").addEventListener("click",async()=>{
        if(!confirm("Delete report "+id+"?"))return;
        const res=await api("/admin/reports/"+encodeURIComponent(id),{method:"DELETE"});
        if(res.ok){listMsg.className="msg";listMsg.textContent="Deleted "+id+".";loadReports();}
      });
    });
  }

  async function loadReports(){
    const qs=new URLSearchParams();
    if(activeStatus)qs.set("status",activeStatus);
    if(catFilter.value)qs.set("category",catFilter.value);
    const res=await api("/admin/reports?"+qs.toString());
    if(!res.ok){
      if(res.status===401||res.status===403){
        sessionStorage.removeItem("gta6_rpc_admin_tok");
        localStorage.removeItem("gta6_rpc_admin_tok");
        adminToken="";
        showAuth("Invalid ADMIN_TOKEN. Please try again.");
      }else{
        listMsg.className="msg err";
        listMsg.textContent="Error loading reports ("+(res.data.error||res.status)+").";
      }
      return;
    }
    authCard.classList.add("hidden");
    inboxApp.classList.remove("hidden");
    topActions.classList.remove("hidden");
    allReports=res.data.reports||[];
    renderPills(res.data.counts||{});
    renderList();
  }

  function showAuth(err){
    authCard.classList.remove("hidden");
    inboxApp.classList.add("hidden");
    topActions.classList.add("hidden");
    authMsg.textContent=err||"";
  }

  document.getElementById("authForm").addEventListener("submit",async(e)=>{
    e.preventDefault();
    const tok=document.getElementById("tokenInput").value.trim();
    if(!tok)return;
    adminToken=tok;
    authMsg.textContent="Checking...";
    const res=await api("/admin/reports?limit=1");
    if(!res.ok){
      adminToken="";
      authMsg.textContent=res.status===503?"ADMIN_TOKEN secret is not set on this Worker yet.":res.status===429?"Too many failed attempts — wait 5 minutes.":"Invalid ADMIN_TOKEN.";
      return;
    }
    if(document.getElementById("rememberChk").checked){localStorage.setItem("gta6_rpc_admin_tok",tok);}
    else{sessionStorage.setItem("gta6_rpc_admin_tok",tok);}
    document.getElementById("tokenInput").value="";
    authMsg.textContent="";
    loadReports();
  });

  document.getElementById("copyTriageBtn").addEventListener("click",async()=>{
    if(!visibleReports.length){listMsg.className="msg err";listMsg.textContent="No visible reports to copy.";return;}
    const lines=visibleReports.map(r=>{
      const bits=["["+r.id+"] "+(CAT_LABELS[r.category]||r.category)+" ("+r.status+") | Mod v"+r.mod_version+(r.vise_version?" | VISE "+r.vise_version:"")+(r.runner?" | "+r.runner:"")];
      if(r.place||r.region)bits.push("  Loc: "+[r.place,r.region].filter(Boolean).join(" / ")+(r.coords?" @ "+r.coords.join(", "):""));
      if(r.vehicle_name||r.vehicle_model)bits.push("  Veh: "+[r.vehicle_name,r.vehicle_model].filter(Boolean).join(" "));
      if(r.radio_station||r.radio_song||r.radio_song_hash)bits.push("  Radio: "+[r.radio_station,r.radio_song,r.radio_song_hash].filter(Boolean).join(" | "));
      if(r.activity)bits.push("  Activity: "+r.activity);
      if(r.diag)bits.push("  Diag: "+r.diag);
      if(r.note)bits.push("  Note: "+r.note);
      if(r.rpc_line1||r.rpc_line2)bits.push("  Card: "+[r.rpc_line1,r.rpc_line2].filter(Boolean).join(" || "));
      return bits.join("\\n");
    }).join("\\n\\n");
    try{
      await navigator.clipboard.writeText(lines);
      listMsg.className="msg";listMsg.textContent="Copied "+visibleReports.length+" report(s) to clipboard — paste into chat for triage!";
    }catch{
      listMsg.className="msg err";listMsg.textContent="Could not copy automatically (clipboard permission blocked).";
    }
  });
  document.getElementById("refreshBtn").addEventListener("click",loadReports);
  document.getElementById("logoutBtn").addEventListener("click",()=>{
    sessionStorage.removeItem("gta6_rpc_admin_tok");
    localStorage.removeItem("gta6_rpc_admin_tok");
    adminToken="";
    showAuth("");
  });
  catFilter.addEventListener("change",loadReports);
  searchInput.addEventListener("input",renderList);

  if(adminToken){loadReports();}
})();
</script>
</body>
</html>`;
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
        CREATE TABLE IF NOT EXISTS active_players (
          pid TEXT PRIMARY KEY,
          expires_at INTEGER NOT NULL
        );
      `);
    });
  }

  async recordPlayer(pid, playing) {
    const now = Date.now();
    this.ctx.storage.sql.exec("DELETE FROM active_players WHERE expires_at <= ?", now);
    if (playing) {
      this.ctx.storage.sql.exec(
        "INSERT INTO active_players (pid, expires_at) VALUES (?, ?) ON CONFLICT(pid) DO UPDATE SET expires_at = excluded.expires_at",
        pid,
        now + ACTIVE_PLAYER_TTL_MS
      );
    } else {
      this.ctx.storage.sql.exec("DELETE FROM active_players WHERE pid = ?", pid);
    }
    const row = this.ctx.storage.sql
      .exec("SELECT COUNT(*) AS c FROM active_players WHERE expires_at > ?", now)
      .one();
    return { playing_now: Math.max(0, Number(row.c) || 0) };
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
    this.ctx.storage.sql.exec("DELETE FROM active_players WHERE expires_at <= ?", now);
    const playRow = this.ctx.storage.sql
      .exec("SELECT COUNT(*) AS c FROM active_players WHERE expires_at > ?", now)
      .one();
    return {
      online: Math.max(1, Number(activeRow.c) || 1),
      total: Math.max(1, Number(totalRow.v) || 1),
      playing_now: Math.max(0, Number(playRow.c) || 0),
    };
  }

  async getStats() {
    const now = Date.now();
    this.ctx.storage.sql.exec("DELETE FROM active_sessions WHERE expires_at <= ?", now);
    this.ctx.storage.sql.exec("DELETE FROM active_players WHERE expires_at <= ?", now);
    const activeRow = this.ctx.storage.sql
      .exec("SELECT COUNT(*) AS c FROM active_sessions WHERE expires_at > ?", now)
      .one();
    const totalRow = this.ctx.storage.sql
      .exec("SELECT v FROM meta WHERE k = 'total_visits'")
      .one();
    const playRow = this.ctx.storage.sql
      .exec("SELECT COUNT(*) AS c FROM active_players WHERE expires_at > ?", now)
      .one();
    return {
      online: Math.max(0, Number(activeRow.c) || 0),
      total: Math.max(0, Number(totalRow.v) || 0),
      playing_now: Math.max(0, Number(playRow.c) || 0),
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
      return jsonResponse({ ok: true, configured: true, online: stats.online, total: stats.total, playing_now: stats.playing_now }, 200, request);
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
    return jsonResponse({ ok: true, configured: true, online: stats.online, total: stats.total, playing_now: stats.playing_now }, 200, request);
  } catch (err) {
    console.error(JSON.stringify({ message: "visitor_counter_error", error: err instanceof Error ? err.message : String(err) }));
    return jsonResponse({ ok: false, error: "counter_unavailable" }, 503, request);
  }
}

async function handlePlayingRoute(request, env, ctx, isPost) {
  const reqOrigin = request.headers.get("Origin") || "";
  if (reqOrigin && !resolveAllowedOrigin(request)) {
    return jsonResponse({ ok: false, error: "forbidden_origin" }, 403, request);
  }
  if (!env.VISITOR_COUNTER) {
    return jsonResponse({ ok: true, configured: false, playing_now: 0 }, 200, request);
  }
  try {
    const stub = env.VISITOR_COUNTER.getByName("site-visitors");
    if (!isPost) {
      const stats = await stub.getStats();
      return jsonResponse({ ok: true, configured: true, playing_now: stats.playing_now }, 200, request);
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
    const pid = typeof body.pid === "string" ? body.pid.trim().toLowerCase() : "";
    if (!VISITOR_ID_RE.test(pid)) {
      return jsonResponse({ ok: false, error: "invalid_session_id" }, 400, request);
    }
    const rl = await checkVisitorRateLimit(request, env, ctx, false);
    if (!rl.allowed) {
      return jsonResponse({ ok: false, error: "rate_limited" }, 429, request);
    }
    const playing = body.playing !== false;
    const res = await stub.recordPlayer(pid, playing);
    return jsonResponse({ ok: true, configured: true, playing_now: res.playing_now }, 200, request);
  } catch (err) {
    console.error(JSON.stringify({ message: "playing_counter_error", error: err instanceof Error ? err.message : String(err) }));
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

function buildDiscordEmbed(categoryKey, catMeta, data, reportId = "", screenshotName = "") {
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
  if (data.diag) {
    fields.push({ name: "Diagnostics", value: `\`${data.diag}\``, inline: false });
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

  const metaBits = [];
  if (reportId) metaBits.push(`ID: ${reportId}`);
  metaBits.push(`Mod v${data.mod_version}`);
  if (data.vise_version) metaBits.push(`VISE ${data.vise_version}`);
  if (data.runner) metaBits.push(`Runner: ${data.runner}`);

  const embed = {
    title: `${sourceLabel}: ${catMeta.title}`,
    color: catMeta.color,
    fields,
    footer: { text: metaBits.join("  •  ") },
    timestamp: new Date().toISOString(),
  };
  if (screenshotName) {
    embed.image = { url: `attachment://${screenshotName}` };
  }

  return {
    allowed_mentions: { parse: [] },
    embeds: [embed],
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
          report_inbox: Boolean(env.REPORT_INBOX),
          admin_configured: Boolean(env.ADMIN_TOKEN),
        },
        200,
        request
      );
    }

    if (request.method === "GET" && (url.pathname === "/admin" || url.pathname === "/admin/")) {
      return new Response(renderAdminHtml(), {
        status: 200,
        headers: {
          "Content-Type": "text/html; charset=utf-8",
          "Cache-Control": "no-store",
          "X-Content-Type-Options": "nosniff",
          "X-Frame-Options": "DENY",
          "Referrer-Policy": "no-referrer",
          "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'; img-src 'self' blob:",
        },
      });
    }

    if (request.method === "GET" && url.pathname === "/report-status") {
      const reqOrigin = request.headers.get("Origin") || "";
      if (reqOrigin && !resolveAllowedOrigin(request)) {
        return jsonResponse({ ok: false, error: "forbidden_origin" }, 403, request);
      }
      if (!env.REPORT_INBOX) {
        return jsonResponse({ ok: true, configured: false, reports: {} }, 200, request);
      }
      const rl = await checkStatusLookupRateLimit(request, env, ctx);
      if (!rl.allowed) {
        return jsonResponse({ ok: false, error: "rate_limited", retry_after: rl.retryAfter }, 429, request);
      }
      const rawIds = (url.searchParams.get("ids") || "").split(",").map((s) => s.trim().toUpperCase()).filter(Boolean);
      const validIds = [...new Set(rawIds.filter((s) => REPORT_ID_RE.test(s)))].slice(0, 25);
      if (validIds.length === 0) {
        return jsonResponse({ ok: true, configured: true, reports: {} }, 200, request);
      }
      try {
        const stub = env.REPORT_INBOX.getByName("rpc-reports");
        const reports = await stub.getPublicStatuses(validIds);
        return jsonResponse({ ok: true, configured: true, reports }, 200, request);
      } catch (err) {
        console.error(JSON.stringify({ message: "report_status_error", error: err instanceof Error ? err.message : String(err) }));
        return jsonResponse({ ok: false, error: "inbox_unavailable" }, 503, request);
      }
    }

    if (url.pathname === "/admin/reports" || url.pathname.startsWith("/admin/reports/")) {
      const preRl = await checkAdminFailRateLimit(request, env, ctx, false);
      if (!preRl.allowed) {
        return jsonResponse({ ok: false, error: "rate_limited", retry_after: preRl.retryAfter }, 429);
      }
      const auth = await verifyAdminToken(request, env);
      if (!auth.configured) {
        return jsonResponse({ ok: false, error: "admin_not_configured" }, 503);
      }
      if (!auth.ok) {
        await checkAdminFailRateLimit(request, env, ctx, true);
        return jsonResponse({ ok: false, error: "unauthorized" }, 401);
      }
      if (!env.REPORT_INBOX) {
        return jsonResponse({ ok: false, error: "inbox_not_configured" }, 503);
      }
      const stub = env.REPORT_INBOX.getByName("rpc-reports");
      if (request.method === "GET" && url.pathname === "/admin/reports") {
        const result = await stub.listReports({
          status: url.searchParams.get("status") || "",
          category: url.searchParams.get("category") || "",
          limit: Number(url.searchParams.get("limit") || 100),
          offset: Number(url.searchParams.get("offset") || 0),
        });
        return jsonResponse({ ok: true, ...result }, 200);
      }
      const tailPath = url.pathname.slice("/admin/reports/".length);
      if (request.method === "GET" && tailPath.endsWith("/screenshot")) {
        const shotId = decodeURIComponent(tailPath.slice(0, -"/screenshot".length)).trim().toUpperCase();
        if (!REPORT_ID_RE.test(shotId)) {
          return jsonResponse({ ok: false, error: "invalid_report_id" }, 400);
        }
        const shot = await stub.getScreenshot(shotId);
        if (!shot) {
          return jsonResponse({ ok: false, error: "not_found" }, 404);
        }
        const binStr = atob(shot.b64);
        const bytes = new Uint8Array(binStr.length);
        for (let i = 0; i < binStr.length; i++) bytes[i] = binStr.charCodeAt(i);
        return new Response(bytes, {
          status: 200,
          headers: {
            "Content-Type": shot.mime,
            "Cache-Control": "private, max-age=300",
            "X-Content-Type-Options": "nosniff",
            "Referrer-Policy": "no-referrer",
          },
        });
      }
      const targetId = decodeURIComponent(tailPath).trim().toUpperCase();
      if (!REPORT_ID_RE.test(targetId)) {
        return jsonResponse({ ok: false, error: "invalid_report_id" }, 400);
      }
      if (request.method === "POST") {
        const cl = Number(request.headers.get("content-length") || 0);
        if (cl > MAX_ADMIN_BODY_BYTES) {
          return jsonResponse({ ok: false, error: "payload_too_large" }, 413);
        }
        const rawAdmin = await request.text();
        if (rawAdmin.length > MAX_ADMIN_BODY_BYTES) {
          return jsonResponse({ ok: false, error: "payload_too_large" }, 413);
        }
        let patch = {};
        try {
          patch = rawAdmin ? JSON.parse(rawAdmin) : {};
        } catch {
          return jsonResponse({ ok: false, error: "invalid_json" }, 400);
        }
        const updated = await stub.updateReport(targetId, patch);
        if (!updated) {
          return jsonResponse({ ok: false, error: "not_found" }, 404);
        }
        return jsonResponse({ ok: true, report: updated }, 200);
      }
      if (request.method === "DELETE") {
        const deleted = await stub.deleteReport(targetId);
        if (!deleted) {
          return jsonResponse({ ok: false, error: "not_found" }, 404);
        }
        return jsonResponse({ ok: true, deleted: targetId }, 200);
      }
      return jsonResponse({ ok: false, error: "method_not_allowed" }, 405);
    }

    if (request.method === "POST" && url.pathname === "/visit") {
      return handleVisitorRoute(request, env, ctx, true);
    }

    if (request.method === "GET" && url.pathname === "/visits") {
      return handleVisitorRoute(request, env, ctx, false);
    }

    if (request.method === "POST" && url.pathname === "/playing") {
      return handlePlayingRoute(request, env, ctx, true);
    }

    if (request.method === "GET" && url.pathname === "/playing") {
      return handlePlayingRoute(request, env, ctx, false);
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

    const shotCheck = parseValidatedScreenshot(body.screenshot_b64);
    if (!shotCheck.ok) {
      return jsonResponse({ ok: false, error: "invalid_screenshot" }, 400, request);
    }
    const shot = shotCheck.value;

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
      diag: cleanText(body.diag, 220),
    };

    const reportId = generateReportId();
    if (env.REPORT_INBOX) {
      try {
        const inboxStub = env.REPORT_INBOX.getByName("rpc-reports");
        await inboxStub.addReport({
          id: reportId,
          category,
          ...data,
          screenshot_b64: shot ? shot.b64 : "",
          screenshot_mime: shot ? shot.mime : "",
        });
      } catch (err) {
        console.error(JSON.stringify({ message: "report_inbox_save_error", error: err instanceof Error ? err.message : String(err) }));
      }
    }

    const shotFileName = shot ? `screenshot.${shot.ext}` : "";
    const discordPayload = buildDiscordEmbed(category, catMeta, data, reportId, shotFileName);
    let resp;
    if (shot) {
      const form = new FormData();
      form.append("payload_json", JSON.stringify(discordPayload));
      form.append("files[0]", new Blob([shot.bytes], { type: shot.mime }), shotFileName);
      resp = await fetch(env.DISCORD_WEBHOOK_URL, {
        method: "POST",
        body: form,
      });
    } else {
      resp = await fetch(env.DISCORD_WEBHOOK_URL, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(discordPayload),
      });
    }

    if (!resp.ok) {
      return jsonResponse({ ok: false, error: "upstream_error" }, 502, request);
    }

    return jsonResponse({ ok: true, id: reportId, status: "open" }, 200, request);
  },
};
