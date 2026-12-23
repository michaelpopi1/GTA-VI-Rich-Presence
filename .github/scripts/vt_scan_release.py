#!/usr/bin/env python3
"""Upload GitHub Release archives to VirusTotal (v3 Public API) and render
a Markdown Verification & VirusTotal Scans section for release notes.

Designed for GitHub Actions:
- Zero third-party dependencies (Python 3 stdlib only).
- Respects VirusTotal Public API limits (<= 4 req/min; uses upload_url if >32 MB).
- Soft-fails on network/API errors so VirusTotal downtime never blocks a release.
"""

from __future__ import annotations

import hashlib
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.request
import uuid

VT_API_BASE = "https://www.virustotal.com/api/v3"
DIRECT_UPLOAD_MAX_BYTES = 32 * 1024 * 1024  # 32 MB
USER_AGENT = "GTA-VI-Rich-Presence-Release-CI/1.0"

ARCHIVE_SPECS = [
    (
        "gta6-discord-rpc-windows-x64.zip",
        "Windows",
        "official Python Software Foundation–signed Python 3.12.10 + plain-text scripts",
    ),
    (
        "gta6-discord-rpc-linux.tar.gz",
        "Linux / SteamOS",
        "100% plain-text Python, shell & Luau",
    ),
    (
        "gta6-discord-rpc-ps5-beta.zip",
        "PS5 Beta",
        "100% plain-text Leonida SDK Lua & JSON; no `.grant` file included",
    ),
]


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def vt_request(
    method: str,
    url: str,
    api_key: str,
    data: bytes | None = None,
    content_type: str | None = None,
    timeout: int = 120,
) -> dict | None:
    headers = {
        "x-apikey": api_key,
        "Accept": "application/json",
        "User-Agent": USER_AGENT,
    }
    if content_type:
        headers["Content-Type"] = content_type
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        body = ""
        try:
            body = e.read().decode("utf-8", errors="replace")[:300]
        except Exception:
            pass
        print(f"[VT] HTTP {e.code} for {method} {url}: {body}", file=sys.stderr)
        return None
    except Exception as e:
        print(f"[VT] Request failed for {method} {url}: {e}", file=sys.stderr)
        return None


def upload_archive(path: pathlib.Path, api_key: str) -> str | None:
    size = path.stat().st_size
    upload_url = f"{VT_API_BASE}/files"
    if size > DIRECT_UPLOAD_MAX_BYTES:
        resp = vt_request("GET", f"{VT_API_BASE}/files/upload_url", api_key)
        if not resp or not resp.get("data"):
            print(f"[VT] Could not get large-file upload URL for {path.name}", file=sys.stderr)
            return None
        upload_url = resp["data"]

    boundary = f"----GTA6RPCBoundary{uuid.uuid4().hex}"
    file_bytes = path.read_bytes()
    body = b"".join(
        [
            f"--{boundary}\r\n".encode("ascii"),
            (
                f'Content-Disposition: form-data; name="file"; filename="{path.name}"\r\n'
                "Content-Type: application/octet-stream\r\n\r\n"
            ).encode("utf-8"),
            file_bytes,
            f"\r\n--{boundary}--\r\n".encode("ascii"),
        ]
    )

    resp = vt_request(
        "POST",
        upload_url,
        api_key,
        data=body,
        content_type=f"multipart/form-data; boundary={boundary}",
        timeout=180,
    )
    if not resp:
        return None
    analysis_id = resp.get("data", {}).get("id")
    if analysis_id:
        print(f"[VT] Uploaded {path.name} ({size:,} bytes) -> analysis {analysis_id}")
    return analysis_id


def format_stats(stats: dict | None) -> str | None:
    if not isinstance(stats, dict):
        return None
    malicious = int(stats.get("malicious", 0) or 0)
    suspicious = int(stats.get("suspicious", 0) or 0)
    undetected = int(stats.get("undetected", 0) or 0)
    harmless = int(stats.get("harmless", 0) or 0)
    total = malicious + suspicious + undetected + harmless
    if total <= 0:
        return None
    flagged = malicious + suspicious
    if flagged == 0:
        return f"0/{total} detections"
    return f"{flagged}/{total} flagged"


def check_analysis(analysis_id: str, api_key: str) -> tuple[str, str | None]:
    resp = vt_request("GET", f"{VT_API_BASE}/analyses/{analysis_id}", api_key, timeout=30)
    if not resp:
        return ("error", None)
    attrs = resp.get("data", {}).get("attributes", {})
    status = str(attrs.get("status", "unknown"))
    summary = format_stats(attrs.get("stats"))
    return (status, summary)


def check_file_report(sha256: str, api_key: str) -> str | None:
    resp = vt_request("GET", f"{VT_API_BASE}/files/{sha256}", api_key, timeout=30)
    if not resp:
        return None
    attrs = resp.get("data", {}).get("attributes", {})
    return format_stats(attrs.get("last_analysis_stats"))


def render_markdown(
    entries: list[dict[str, str | None]],
    repo: str,
    vt_uploaded: bool,
) -> str:
    lines = ["### Verification & VirusTotal Scans"]
    for item in entries:
        label = item["label"]
        filename = item["filename"]
        sha = item["sha256"]
        note = item["note"]
        score = item.get("score")
        vt_url = f"https://www.virustotal.com/gui/file/{sha}"

        if score:
            detail = f"{score} — {note}"
        elif vt_uploaded:
            detail = f"scan queued, click for live report — {note}"
        else:
            detail = note

        lines.append(
            f"- **{label} (`{filename}`):** [VirusTotal Report]({vt_url}) *({detail})*"
        )

    verify_file = entries[0]["filename"]
    lines.append(
        "- **Checksums & Build Provenance:** All archives are built publicly in GitHub Actions "
        "from this commit, verified by `SHA256SUMS.txt` and GitHub Build Provenance Attestation "
        f"(`gh attestation verify {verify_file} --repo {repo}`)."
    )
    if any(item["filename"] == "gta6-discord-rpc-windows-x64.zip" for item in entries):
        lines.append(
            "- **Prefer no bundled Python?** Download the **Source code (zip)** below, "
            "inspect `gta6_rpc.py`, and run `python gta6_rpc.py` directly."
        )
    else:
        lines.append(
            "- **Inspecting the Lua source?** View [`ps5/leonida-rpc/main.lua`](https://github.com/"
            f"{repo}/blob/main/ps5/leonida-rpc/main.lua) — no `.grant` file is ever bundled."
        )
    return "\n".join(lines) + "\n"


def main() -> int:
    release_dir = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "release-files")
    out_path = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else "vt_section.md")
    repo = os.environ.get("GITHUB_REPOSITORY", "michaelpopi1/GTA-VI-Rich-Presence")
    api_key = os.environ.get("VIRUSTOTAL_API_KEY", "").strip()
    check_only = "--check-only" in sys.argv[3:]

    entries: list[dict[str, str | None]] = []
    for filename, label, note in ARCHIVE_SPECS:
        path = release_dir / filename
        if not path.is_file():
            continue
        entries.append(
            {
                "filename": filename,
                "label": label,
                "note": note,
                "path": str(path),
                "sha256": sha256_file(path),
                "analysis_id": None,
                "score": None,
            }
        )

    if not entries:
        print("[VT] No release archives found; skipping.", file=sys.stderr)
        out_path.write_text("", encoding="utf-8")
        return 0

    vt_uploaded = False
    if api_key and not check_only:
        # Step 1: Upload all archives (3 requests -> safely under VT's 4 req/min limit).
        for idx, item in enumerate(entries):
            if idx > 0:
                time.sleep(2)
            analysis_id = upload_archive(pathlib.Path(item["path"]), api_key)
            if analysis_id:
                item["analysis_id"] = analysis_id
                vt_uploaded = True

        # Step 2: Poll analysis results while staying strictly <= 3 req/min.
        pending = [item for item in entries if item["analysis_id"]]
        for attempt in range(2):
            if not pending:
                break
            wait_secs = 65
            print(f"[VT] Waiting {wait_secs}s for VirusTotal engines (pass {attempt + 1}/2)...")
            time.sleep(wait_secs)
            still_pending = []
            for idx, item in enumerate(pending):
                if idx > 0:
                    time.sleep(3)
                status, score = check_analysis(str(item["analysis_id"]), api_key)
                print(f"[VT] {item['filename']}: status={status} score={score}")
                if status == "completed" and score:
                    item["score"] = score
                else:
                    still_pending.append(item)
            pending = still_pending

        # Final fallback: check /files/{sha256} for any archive still missing a score.
        unscored = [item for item in entries if not item["score"]]
        if unscored:
            time.sleep(65)
            for idx, item in enumerate(unscored):
                if idx > 0:
                    time.sleep(3)
                score = check_file_report(str(item["sha256"]), api_key)
                if score:
                    print(f"[VT] {item['filename']} file report: {score}")
                    item["score"] = score
    elif api_key and check_only:
        for idx, item in enumerate(entries):
            if idx > 0:
                time.sleep(2)
            item["score"] = check_file_report(str(item["sha256"]), api_key)
    else:
        print("[VT] VIRUSTOTAL_API_KEY not set; generating checksum/VT links without uploading.")

    md = render_markdown(entries, repo=repo, vt_uploaded=vt_uploaded)
    out_path.write_text(md, encoding="utf-8")
    print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
