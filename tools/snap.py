#!/usr/bin/env python3
"""Grab still frames at specific times for visual QA."""
import argparse, base64, os, sys, time
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
URL = 'file://' + os.path.join(ROOT, 'src', 'index.html')
OUTDIR = os.path.join(ROOT, 'build', 'snaps')


def open_page(p):
    browser = p.chromium.launch(
        channel='chrome', headless=True,
        args=['--allow-file-access-from-files', '--force-color-profile=srgb',
              '--use-gl=angle', '--enable-webgl', '--ignore-gpu-blocklist',
              '--disable-features=CalculateNativeWinOcclusion', '--hide-scrollbars'])
    ctx = browser.new_context(viewport={'width': 1920, 'height': 1080}, device_scale_factor=1)
    page = ctx.new_page()
    logs = []
    page.on('console', lambda m: logs.append(f'[{m.type}] {m.text}'))
    page.on('pageerror', lambda e: logs.append(f'[pageerror] {e}'))
    page.goto(URL, wait_until='load')
    try:
        page.wait_for_function('window.FILM_READY === true', timeout=45000)
    except Exception:
        print('LOAD LOGS:\n' + '\n'.join(logs))
        raise
    return browser, ctx, page, logs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('times', nargs='*', type=float)
    ap.add_argument('--sheet', default='')
    ap.add_argument('--cols', type=int, default=4)
    ap.add_argument('--full', action='store_true', help='full-resolution pngs instead of jpg')
    args = ap.parse_args()
    times = args.times or [2, 6, 10, 14, 18, 21, 25, 29, 32, 36, 39, 41.5, 44, 46.5, 48.5, 51, 53, 55, 58, 61, 63, 66, 68, 70, 73, 76, 79, 82, 85, 87, 89, 92, 94, 97, 99]
    os.makedirs(OUTDIR, exist_ok=True)
    with sync_playwright() as p:
        browser, ctx, page, logs = open_page(p)
        cdp = ctx.new_cdp_session(page)
        paths = []
        for t in times:
            page.evaluate('(t) => window.seek(t)', t)
            fmt = 'png' if args.full else 'jpeg'
            params = {'format': fmt}
            if fmt == 'jpeg':
                params['quality'] = 92
            data = cdp.send('Page.captureScreenshot', params)
            ext = 'png' if args.full else 'jpg'
            path = os.path.join(OUTDIR, f't{t:06.2f}.{ext}')
            open(path, 'wb').write(base64.b64decode(data['data']))
            paths.append((t, path))
        browser.close()
    if args.sheet:
        cols = args.cols
        tw, th = 480, 270
        rows = (len(paths) + cols - 1) // cols
        sh = Image.new('RGB', (cols * tw, rows * th), (12, 12, 16))
        d = ImageDraw.Draw(sh)
        for i, (t, path) in enumerate(paths):
            im = Image.open(path).convert('RGB').resize((tw, th), Image.LANCZOS)
            x, y = (i % cols) * tw, (i // cols) * th
            sh.paste(im, (x, y))
            d.rectangle([x, y, x + 66, y + 19], fill=(0, 0, 0))
            d.text((x + 5, y + 3), f'{t:.1f}s', fill=(255, 235, 180))
        out = args.sheet if os.path.isabs(args.sheet) else os.path.join(ROOT, args.sheet)
        sh.save(out, quality=88)
        print('sheet ->', out, sh.size)
    for t, path in paths:
        print(f'{t:6.2f}s -> {path}')


if __name__ == '__main__':
    main()
