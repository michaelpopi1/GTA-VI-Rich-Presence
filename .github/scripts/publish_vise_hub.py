#!/usr/bin/env python3
"""Build a clean pure-VISE mod package archive (no .exe/.cmd/.bat/.ps1/.vbs files)
and publish it to VISE Mod Hub (https://vise.website).

Designed for GitHub Actions:
- Zero third-party dependencies (Python 3 stdlib only).
- Reads `VISE_TOKEN` strictly from environment (never hardcoded or logged).
- Skips cleanly if `VISE_TOKEN` is unset so forks and unconfigured repos never fail.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import re
import sys
import urllib.error
import urllib.request
import uuid
import zipfile

VISE_HUB_API_BASE = "https://vise.website/api/v1/mods"
DEFAULT_MOD_SLUG = "gta-vi-rich-presence-rpc"
ZIP_FILENAME = "gta-vi-rich-presence-rpc.zip"
USER_AGENT = "GTA-VI-Rich-Presence-Release-CI/1.0"
GITHUB_LATEST_URL = "https://github.com/michaelpopi1/GTA-VI-Rich-Presence/releases/latest"

FORBIDDEN_EXTS = (".exe", ".bat", ".cmd", ".ps1", ".vbs", ".asi", ".dll")

PACKAGE_FILES: tuple[tuple[str, str], ...] = (
    ("scripts/discord_rpc.luau", "scripts/discord_rpc.luau"),
    ("scripts/lib/discord_rpc_data.luau", "scripts/lib/discord_rpc_data.luau"),
    ("scripts/lib/discord_rpc_web_prefs.luau", "scripts/lib/discord_rpc_web_prefs.luau"),
    ("assets/discord_rpc_logo.png", "assets/discord_rpc_logo.png"),
    ("assets/discord_rpc_logo_clean.png", "assets/discord_rpc_logo_clean.png"),
    ("assets/discord_rpc_bg_rain.png", "assets/discord_rpc_bg_rain.png"),
    ("assets/discord_rpc_bg_rain_blur.png", "assets/discord_rpc_bg_rain_blur.png"),
    ("assets/discord_rpc_preview.png", "assets/discord_rpc_preview.png"),
    ("assets/discord_rpc_sfx/nav.wav", "assets/discord_rpc_sfx/nav.wav"),
    ("assets/discord_rpc_sfx/select.wav", "assets/discord_rpc_sfx/select.wav"),
    ("assets/discord_rpc_sfx/toggle_off.wav", "assets/discord_rpc_sfx/toggle_off.wav"),
    ("assets/discord_rpc_sfx/back.wav", "assets/discord_rpc_sfx/back.wav"),
    ("LICENSE", "LICENSE"),
)


def normalize_version(raw: str) -> str:
    ver = raw.strip()
    if ver.lower().startswith("v"):
        ver = ver[1:]
    if not re.fullmatch(r"\d+\.\d+\.\d+(?:-[A-Za-z0-9.]+)?", ver):
        raise ValueError(f"Invalid semantic version: {raw!r}")
    return ver


def build_vise_package_zip(repo_root: pathlib.Path, out_zip: pathlib.Path, version: str) -> list[str]:
    """Create a pure-VISE package zip compliant with vise.website upload checks."""
    ver = normalize_version(version)
    manifest_src = repo_root / "vise.mod.json"
    manifest = json.loads(manifest_src.read_text(encoding="utf-8"))
    manifest["version"] = ver
    manifest_bytes = (json.dumps(manifest, indent=2) + "\n").encode("utf-8")

    out_zip.parent.mkdir(parents=True, exist_ok=True)
    written: list[str] = []
    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        zf.writestr("vise.mod.json", manifest_bytes)
        written.append("vise.mod.json")
        for src_rel, dst_rel in PACKAGE_FILES:
            if dst_rel.lower().endswith(FORBIDDEN_EXTS):
                raise ValueError(f"Forbidden file type for VISE Hub: {dst_rel}")
            if ".." in pathlib.PurePosixPath(dst_rel).parts or dst_rel.startswith("/"):
                raise ValueError(f"Unsafe zip entry path: {dst_rel}")
            src = repo_root / src_rel
            if not src.is_file() or src.is_symlink():
                raise FileNotFoundError(f"Missing required VISE package file: {src}")
            zf.write(src, arcname=dst_rel)
            written.append(dst_rel)
    return written


def extract_vise_changelog(changelog_path: pathlib.Path, version: str, max_chars: int = 6000) -> str:
    """Extract a clean plain-text release summary for VISE Mod Hub from CHANGELOG.md."""
    ver = normalize_version(version)
    body = ""
    if changelog_path.is_file():
        text = changelog_path.read_text(encoding="utf-8")
        m = re.search(rf"^##\s+v?{re.escape(ver)}\b.*?\n(.*?)(?=^##\s+|\Z)", text, re.M | re.S)
        if m:
            body = m.group(1).strip().rstrip("-").strip()
            # Strip markdown formatting cleanly so VISE Hub renders crisp readable notes
            body = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", body)
            body = re.sub(r"^###\s+(.+)$", lambda mm: mm.group(1).upper(), body, flags=re.M)
            body = body.replace("**", "").replace("`", "")
            body = re.sub(r"\*([^*\n]+)\*", r"\1", body)

    header = (
        f"VISE Luau package for GTA VI Rich Presence v{ver} "
        f"(pair with the companion Discord bridge from {GITHUB_LATEST_URL})."
    )
    full = f"{header}\n\n{body}".strip() if body else header
    if len(full) > max_chars:
        full = full[: max_chars - 3].rstrip() + "..."
    return full


def _encode_multipart(fields: list[tuple[str, str]], file_field: str, filename: str, file_bytes: bytes) -> tuple[bytes, str]:
    boundary = f"----ViseHubBoundary{uuid.uuid4().hex}"
    chunks: list[bytes] = []
    for key, val in fields:
        chunks.append(f"--{boundary}\r\n".encode("ascii"))
        chunks.append(f'Content-Disposition: form-data; name="{key}"\r\n\r\n'.encode("utf-8"))
        chunks.append(val.encode("utf-8"))
        chunks.append(b"\r\n")
    chunks.append(f"--{boundary}\r\n".encode("ascii"))
    chunks.append(
        f'Content-Disposition: form-data; name="{file_field}"; filename="{filename}"\r\n'
        f"Content-Type: application/zip\r\n\r\n".encode("utf-8")
    )
    chunks.append(file_bytes)
    chunks.append(f"\r\n--{boundary}--\r\n".encode("ascii"))
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


def publish_to_vise_hub(
    zip_path: pathlib.Path,
    version: str,
    changelog: str,
    token: str,
    slug: str = DEFAULT_MOD_SLUG,
    timeout: int = 120,
) -> tuple[int, str]:
    ver = normalize_version(version)
    url = f"{VISE_HUB_API_BASE}/{slug}/versions"
    file_bytes = zip_path.read_bytes()
    payload, content_type = _encode_multipart(
        [("version", ver), ("changelog", changelog)],
        file_field="file",
        filename=ZIP_FILENAME,
        file_bytes=file_bytes,
    )
    req = urllib.request.Request(
        url,
        data=payload,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": content_type,
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as exc:
        body = ""
        try:
            body = exc.read().decode("utf-8", errors="replace")
        except Exception:
            pass
        return exc.code, body
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        return 0, str(exc)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build and publish GTA VI Rich Presence package to VISE Mod Hub.")
    parser.add_argument("--version", required=True, help="Release version or tag (e.g. v2.0.0 or 2.0.0)")
    parser.add_argument("--repo-root", default=".", help="Repository root directory")
    parser.add_argument("--out-zip", default=ZIP_FILENAME, help="Output zip path")
    parser.add_argument("--slug", default=DEFAULT_MOD_SLUG, help="VISE Mod Hub slug")
    parser.add_argument("--build-only", action="store_true", help="Only build and verify the zip; do not upload")
    args = parser.parse_args()

    repo_root = pathlib.Path(args.repo_root).resolve()
    out_zip = pathlib.Path(args.out_zip).resolve()
    ver = normalize_version(args.version)

    entries = build_vise_package_zip(repo_root, out_zip, ver)
    sha = hashlib.sha256(out_zip.read_bytes()).hexdigest()
    print(f"[VISE Hub] Built {out_zip.name} ({out_zip.stat().st_size} bytes, {len(entries)} files, sha256={sha[:12]}...)")
    for e in entries:
        print(f"  - {e}")

    changelog = extract_vise_changelog(repo_root / "CHANGELOG.md", ver)
    if args.build_only:
        print(f"[VISE Hub] --build-only set; changelog length={len(changelog)} chars.")
        return 0

    token = os.environ.get("VISE_TOKEN", "").strip()
    if not token:
        print("[VISE Hub] VISE_TOKEN is not set; skipping automatic publish to vise.website.")
        return 0

    status, body = publish_to_vise_hub(out_zip, ver, changelog, token, slug=args.slug)
    if 200 <= status < 300:
        print(f"[VISE Hub] Published v{ver} to https://vise.website/mod/{args.slug} (HTTP {status}).")
        print(body[:500])
        return 0
    if status == 409:
        print(f"[VISE Hub] Version v{ver} already exists on https://vise.website/mod/{args.slug} (HTTP 409).")
        return 0
    print(f"[VISE Hub] Publish returned HTTP {status}: {body[:500]}", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
