#!/usr/bin/env python3
"""Build the GitHub Pages-ready static site for the asset-engine ad.

The live web version reuses the exact deterministic film from ../src, but
serves optimized fonts/images, bridges seek() over postMessage, and wraps it
in a responsive player (player.js / player.css). A 720p MP4 is generated as a
mobile / WebGL-failure fallback.

Usage:
    .venv/bin/python tools/build_site.py          # full build -> ../site
    .venv/bin/python tools/build_site.py --quick  # rewrite page code only

Requires: Pillow, fonttools + brotli (in .venv), ffmpeg, plus the already
rendered out/asset-engine_ad_1080p.mp4 and build/audio/asset_engine_score.wav.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "src"
WEB = ROOT / "web_src"
SITE = ROOT / "site"
FFMPEG = "/opt/homebrew/bin/ffmpeg"

FONT_MAP = {
    "JetBrainsMono.ttf": "JetBrainsMono.woff2",
    "SpaceGrotesk.ttf": "SpaceGrotesk.woff2",
    "NotoSansSC.ttf": "NotoSansSC.woff2",
    "NotoSerifSC-VF.ttf": "NotoSerifSC-VF.woff2",
}

# Only the 18 library images actually referenced by index.html / main.js /
# library3d.js. Everything else stays out of the public site.
LIBRARY_FILES = [
    "caxton.jpg",
    "34_papal-bulla-of-pope-innocent-iv-findid-757135-jpg.jpg",
    "paris_doctors.jpg",
    "32_entrevue-de-saint-louis-roi-de-france-et-du-pape-innocen.jpg",
    "37_45-francesco-dandolo-supplica-clemente-v-di-levare-la-sc.jpg",
    "38_friedrich-hottenroth-excomunication-of-friedrich-ii-by-i.jpg",
    "36_francisco-rizi-auto-de-fe-jpg.jpg",
    "88_book-of-hours-decorated-initial-d-with-a-m-monogram-walt.jpg",
    "01_gothic-architecture-in-france-england-and-italy-1915-147.jpg",
    "04_an-introduction-to-the-study-of-gothic-architecture-1861.jpg",
    "30_bruni1-jpg.jpg",
    "55_barnimi-siegel-jpg.jpg",
    "seal_universitas.png",
    "book_hours.jpg",
    "lecture.jpg",
    "bulla.jpg",
    "decretum.jpg",
    "rose_window.jpg",
]
PNG_FILES = {"seal_universitas.png"}


def run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True)


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def subset_fonts() -> None:
    """Subset the four fonts to glyphs used by film + web player -> woff2."""
    parts: list[str] = []
    for p in [
        SRC / "index.html",
        SRC / "main.js",
        SRC / "library3d.js",
        SRC / "style.css",
        WEB / "index.html",
        WEB / "player.js",
        WEB / "player.css",
    ]:
        parts.append(p.read_text(encoding="utf-8"))
    chars = set("".join(parts))
    chars.update(chr(i) for i in range(0x20, 0x7F))
    chars.update("　，。！？：；、“”‘’（）《》【】〈〉—…·→←↑↓▸◂✓✔×✕−–‑±℃©®™•●○◆◇")
    text = "".join(sorted(chars))
    textfile = ROOT / "build" / "site_font_chars.txt"
    textfile.write_text(text, encoding="utf-8")
    print(f"[fonts] {len(chars)} unique chars")

    outdir = SITE / "assets" / "fonts"
    outdir.mkdir(parents=True, exist_ok=True)
    for srcname, outname in FONT_MAP.items():
        src = ROOT / "assets" / "fonts" / srcname
        out = outdir / outname
        run(
            [
                sys.executable,
                "-m",
                "fontTools.subset",
                str(src),
                f"--text-file={textfile}",
                "--flavor=woff2",
                f"--output-file={out}",
                "--layout-features=*",
                "--no-hinting",
                "--name-IDs=*",
                "--name-languages=*",
            ]
        )
        print(f"[fonts] {srcname} -> {outname} {out.stat().st_size / 1024:.0f} KB")


def optimize_images() -> None:
    """Resize/compress the 18 film images and the generated keyframe."""
    outdir = SITE / "assets" / "library"
    outdir.mkdir(parents=True, exist_ok=True)
    total = 0
    for name in LIBRARY_FILES:
        src = ROOT / "assets" / "library" / name
        dst = outdir / name
        im = Image.open(src)
        if name in PNG_FILES:
            im = im.convert("RGBA")
            max_edge = 700
            if max(im.size) > max_edge:
                r = max_edge / max(im.size)
                im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
            im = im.quantize(colors=256, method=Image.FASTOCTREE, dither=Image.FLOYDSTEINBERG)
            im.save(dst, "PNG", optimize=True)
        else:
            im = im.convert("RGB")
            max_edge = 1200
            if max(im.size) > max_edge:
                r = max_edge / max(im.size)
                im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
            im.save(dst, "JPEG", quality=82, optimize=True, progressive=True)
        total += dst.stat().st_size
        print(f"[img] {name:68s} -> {dst.stat().st_size / 1024:6.0f} KB")
    print(f"[img] library total {total / 1024 / 1024:.2f} MB")

    credits = ROOT / "assets" / "library" / "CREDITS.md"
    if credits.exists():
        shutil.copy2(credits, outdir / "CREDITS.md")

    # Keyframe composite: PNG 1600x900 -> WebP (referenced by ad.html only).
    kf = Image.open(ROOT / "output" / "gothic_keyframe.png").convert("RGB")
    kf_out = SITE / "output" / "gothic_keyframe.webp"
    kf_out.parent.mkdir(parents=True, exist_ok=True)
    kf.save(kf_out, "WEBP", quality=88, method=6)
    print(f"[img] gothic_keyframe.webp {kf_out.stat().st_size / 1024:.0f} KB")

    # Hero background + social poster.
    hero_src = WEB / "hero.jpg"
    hero_dst = SITE / "assets" / "hero.jpg"
    hero_dst.parent.mkdir(parents=True, exist_ok=True)
    hero = Image.open(hero_src).convert("RGB")
    hero.save(hero_dst, "JPEG", quality=86, optimize=True, progressive=True)
    print(f"[img] hero.jpg {hero_dst.stat().st_size / 1024:.0f} KB")

    poster = ROOT / "out" / "asset-engine_ad_poster.jpg"
    if poster.exists():
        shutil.copy2(poster, SITE / "assets" / "poster.jpg")


def encode_media() -> None:
    """Encode web audio (live mode) and a 720p MP4 fallback (video mode)."""
    audio = SITE / "assets" / "audio" / "asset_engine_score.m4a"
    audio.parent.mkdir(parents=True, exist_ok=True)
    run(
        [
            FFMPEG, "-y", "-loglevel", "error",
            "-i", str(ROOT / "build" / "audio" / "asset_engine_score.wav"),
            "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
            "-movflags", "+faststart", str(audio),
        ]
    )
    print(f"[media] audio m4a {audio.stat().st_size / 1024 / 1024:.2f} MB")

    video = SITE / "assets" / "asset-engine_ad_720p.mp4"
    run(
        [
            FFMPEG, "-y", "-loglevel", "error",
            "-i", str(ROOT / "out" / "asset-engine_ad_1080p.mp4"),
            "-vf", "scale=1280:720:flags=lanczos",
            "-c:v", "libx264", "-preset", "slow", "-crf", "25",
            "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.0",
            "-movflags", "+faststart",
            "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2",
            str(video),
        ]
    )
    print(f"[media] fallback mp4 {video.stat().st_size / 1024 / 1024:.2f} MB")


def build_ad_page() -> None:
    """Copy the deterministic film page and add the web embed bridge."""
    html = (SRC / "index.html").read_text(encoding="utf-8")
    html = html.replace("../assets/", "assets/")
    html = html.replace("../output/gothic_keyframe.png", "output/gothic_keyframe.webp")

    error_bridge = """<script>
(function () {
  function send(msg) {
    if (window.parent && window.parent !== window) {
      window.parent.postMessage({ type: 'film-error', message: String(msg || 'unknown error') }, '*');
    }
  }
  window.addEventListener('error', function (e) {
    send(e.message || (e.error && e.error.message) || 'script error');
  });
  window.addEventListener('unhandledrejection', function (e) {
    send((e.reason && e.reason.message) || e.reason || 'unhandled rejection');
  });
})();
</script>
"""
    marker = '<script type="importmap">'
    if marker not in html:
        raise RuntimeError("importmap marker missing in src/index.html")
    html = html.replace(marker, error_bridge + marker, 1)
    write_text(SITE / "ad.html", html)

    css = (SRC / "style.css").read_text(encoding="utf-8")
    for srcname, outname in FONT_MAP.items():
        css = css.replace(
            f"url('../assets/fonts/{srcname}') format('truetype')",
            f"url('assets/fonts/{outname}') format('woff2')",
        )
    css = css.replace("font-display: block;", "font-display: swap;")
    if "../assets/" in css:
        raise RuntimeError("unresolved ../assets/ in style.css")
    write_text(SITE / "style.css", css)

    js = (SRC / "library3d.js").read_text(encoding="utf-8")
    js = js.replace("../assets/library/", "assets/library/")
    if "../assets/" in js:
        raise RuntimeError("unresolved ../assets/ in library3d.js")
    write_text(SITE / "library3d.js", js)

    js = (SRC / "main.js").read_text(encoding="utf-8")
    js = js.replace("../assets/library/", "assets/library/")
    if "../assets/" in js:
        raise RuntimeError("unresolved ../assets/ in main.js")
    bridge = """

/* ---------- web embed bridge (site build) ---------- */
if (window.parent && window.parent !== window) {
  window.addEventListener('message', function (ev) {
    if (ev.source !== window.parent) return;
    var d = ev.data || {};
    if (d.type === 'film-seek' && typeof d.t === 'number') window.seek(d.t);
  });
  window.parent.postMessage({ type: 'film-ready' }, '*');
}
"""
    write_text(SITE / "main.js", js.rstrip() + bridge)

    vendor_src = SRC / "vendor"
    shutil.copytree(vendor_src, SITE / "vendor", dirs_exist_ok=True)


def copy_web_shell() -> None:
    """Copy the player shell into site/ and rewrite nothing (paths root-rel)."""
    for name in ["index.html", "player.css", "player.js", "favicon.svg"]:
        src = WEB / name
        if not src.exists():
            raise FileNotFoundError(src)
        shutil.copy2(src, SITE / name)
    shutil.copy2(WEB / "OFL.txt", SITE / "assets" / "fonts" / "OFL.txt")
    credits = ROOT / "CREDITS.md"
    if credits.exists():
        shutil.copy2(credits, SITE / "CREDITS.md")
    write_text(SITE / ".nojekyll", "")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="rewrite page code only; keep generated media/fonts/images")
    args = ap.parse_args()

    if args.quick:
        if not SITE.exists():
            raise SystemExit("site/ does not exist; run a full build first")
    else:
        if SITE.exists():
            shutil.rmtree(SITE)
        SITE.mkdir(parents=True)
        (SITE / "assets").mkdir()

    if not args.quick:
        subset_fonts()
        optimize_images()
        encode_media()

    build_ad_page()
    copy_web_shell()

    total = sum(p.stat().st_size for p in SITE.rglob("*") if p.is_file())
    print(f"[site] {SITE} ({total / 1024 / 1024:.2f} MB, {sum(1 for p in SITE.rglob('*') if p.is_file())} files)")


if __name__ == "__main__":
    main()
