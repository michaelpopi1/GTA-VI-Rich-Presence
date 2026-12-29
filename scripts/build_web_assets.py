#!/usr/bin/env python3
"""Build fast same-origin WebP & crisp retina web assets in docs/assets/ from assets/.

Leaves assets/ untouched so Discord RPC URLs, gta6_rpc.py, and PortWatch keep exact originals.
"""

from __future__ import annotations

import pathlib
from PIL import Image, ImageFilter, ImageSequence

ROOT = pathlib.Path(__file__).resolve().parent.parent
SRC = ROOT / "assets"
DST = ROOT / "docs" / "assets"


def ensure_dir(p: pathlib.Path) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)


def save_webp(src: pathlib.Path, dst: pathlib.Path, max_size: tuple[int, int] | None = None, quality: int = 84, sharpen: bool = False) -> tuple[int, int]:
    ensure_dir(dst)
    with Image.open(src) as im:
        im = im.convert("RGBA") if im.mode in ("RGBA", "LA", "P") else im.convert("RGB")
        if max_size:
            im.thumbnail(max_size, Image.Resampling.LANCZOS)
        if sharpen:
            im = im.filter(ImageFilter.UnsharpMask(radius=0.7, percent=65, threshold=2))
        im.save(dst, "WEBP", quality=quality, method=6)
    return src.stat().st_size, dst.stat().st_size


def save_animated_webp(src: pathlib.Path, dst: pathlib.Path, size: tuple[int, int] = (96, 96), quality: int = 82) -> tuple[int, int]:
    ensure_dir(dst)
    with Image.open(src) as im:
        frames = []
        durations = []
        for frame in ImageSequence.Iterator(im):
            f = frame.convert("RGBA").resize(size, Image.Resampling.LANCZOS)
            frames.append(f)
            durations.append(int(frame.info.get("duration", 60) or 60))
        frames[0].save(
            dst,
            "WEBP",
            save_all=True,
            append_images=frames[1:],
            duration=durations,
            loop=0,
            quality=quality,
            method=4,
        )
    return src.stat().st_size, dst.stat().st_size


def build_crisp_navbar_logos() -> tuple[int, int]:
    src = SRC / "logo-navbar-rpc.png"
    total_out = 0
    with Image.open(src) as orig:
        rgba = orig.convert("RGBA")
        # 2x (154x68) and 3x (231x102) crisp Lanczos downsamples for 77x34 CSS navbar slot
        for w, h in ((154, 68), (231, 102)):
            resized = rgba.resize((w, h), Image.Resampling.LANCZOS)
            resized = resized.filter(ImageFilter.UnsharpMask(radius=0.6, percent=55, threshold=2))
            wp = DST / f"logo-navbar-rpc-{w}.webp"
            ensure_dir(wp)
            resized.save(wp, "WEBP", quality=92, method=6)
            total_out += wp.stat().st_size
            # Also save a crisp 2x PNG fallback
            if w == 154:
                pp = DST / "logo-navbar-rpc-154.png"
                resized.save(pp, "PNG", optimize=True)
                total_out += pp.stat().st_size
    return src.stat().st_size, total_out


def main() -> int:
    total_before = 0
    total_after = 0

    b, a = build_crisp_navbar_logos()
    total_before += b
    total_after += a
    print(f"navbar logo: {b/1024:.1f} KB -> {a/1024:.1f} KB (2x+3x WebP + 2x PNG)")

    # Hero & gallery (keep 1280x720 crisp, WebP q85)
    wide_files = [
        "portwatch/banner.png",
        "portwatch/gallery-1-showcase.png",
        "portwatch/gallery-2-states.png",
        "portwatch/gallery-3-phone-themes.png",
        "portwatch/gallery-4-portraits.png",
        "portwatch/gallery-5-phone-features.png",
        "releases/v2.0.0.png",
        "releases/v1.3.0.png",
        "releases/v1.2.1.png",
        "releases/v1.2.0.png",
        "releases/ps5-v0.1.0.png",
    ]
    for rel in wide_files:
        s = SRC / rel
        if s.is_file():
            d = (DST / rel).with_suffix(".webp")
            b, a = save_webp(s, d, max_size=(1280, 720), quality=84)
            total_before += b
            total_after += a

    # Phone themes (full previews + 80x80 2x swatches)
    for p in sorted((SRC / "phone-themes").glob("*.png")):
        d = (DST / "phone-themes" / p.name).with_suffix(".webp")
        if p.name.startswith("swatch-"):
            b, a = save_webp(p, d, max_size=(80, 80), quality=86, sharpen=True)
        else:
            b, a = save_webp(p, d, max_size=(618, 1080), quality=84)
        total_before += b
        total_after += a

    # Preview sprite atlas (keep exact 640x800 pixel geometry for CSS/canvas atlas slicing!)
    atlas = SRC / "discord_rpc_preview_v4.png"
    if atlas.is_file():
        b, a = save_webp(atlas, DST / "discord_rpc_preview_v4.webp", max_size=None, quality=88)
        total_before += b
        total_after += a

    # Discord RPC default icon (favicon / small badge)
    ico = SRC / "discord_rpc_logo.png"
    if ico.is_file():
        b, a = save_webp(ico, DST / "discord_rpc_logo.webp", max_size=(128, 128), quality=88)
        total_before += b
        total_after += a

    # Runner logos (displayed at ~32-44px -> crisp 96x96 WebP!)
    for p in sorted((SRC / "runners").glob("*.png")):
        d = (DST / "runners" / p.name).with_suffix(".webp")
        b, a = save_webp(p, d, max_size=(96, 96), quality=84, sharpen=True)
        total_before += b
        total_after += a

    vodka_gif = SRC / "runner_vodka.gif"
    if vodka_gif.is_file():
        b, a = save_animated_webp(vodka_gif, DST / "runner_vodka.webp", size=(96, 96), quality=82)
        total_before += b
        total_after += a

    pct = (1.0 - (total_after / max(1, total_before))) * 100.0
    print(f"TOTAL WEB ASSETS: {total_before/1024/1024:.2f} MB -> {total_after/1024/1024:.2f} MB ({pct:.1f}% smaller!)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
